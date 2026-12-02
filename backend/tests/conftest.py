"""Test setup.

- Uses a separate database (`talentflow_test`) so your dev data is never touched.
- The app connects as `talentflow_app` (RLS applies), exactly like production.
- Supabase is replaced by a locally generated ES256 key, so tests sign their own tokens.
"""

import asyncio
import os
import uuid
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

# --- Environment must be set before any `app` import --------------------------------
TEST_DB = "talentflow_test"
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL",
    f"postgresql+asyncpg://talentflow_app:talentflow_app@localhost:5432/{TEST_DB}",
)
os.environ["MIGRATIONS_DATABASE_URL"] = os.environ.get(
    "TEST_MIGRATIONS_DATABASE_URL",
    f"postgresql+asyncpg://talentflow:talentflow@localhost:5432/{TEST_DB}",
)
os.environ["SUPABASE_URL"] = "https://test-project.supabase.co"
os.environ["SUPABASE_JWKS_URL"] = "https://test-project.supabase.co/auth/v1/.well-known/jwks.json"
os.environ["FRONTEND_URL"] = "http://frontend.test"
os.environ["WORKER_ENABLED"] = "false"  # tests drive the worker with run_once()
os.environ["WORKER_RETRY_BASE_SECONDS"] = "0"
os.environ["RATE_LIMIT_ENABLED"] = "false"  # tests/integration/test_hardening.py turns it on
# Never call a real AI provider from tests, whatever backend/.env says.
for _key in ("LLM_PROVIDER", "LLM_API_KEY", "EMBEDDING_PROVIDER", "EMBEDDING_API_KEY"):
    os.environ[_key] = ""
# -------------------------------------------------------------------------------------

import asyncpg  # noqa: E402
import jwt  # noqa: E402
import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import ec  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from app.ai.embeddings.factory import set_embeddings  # noqa: E402
from app.ai.embeddings.fake import FakeEmbeddings  # noqa: E402
from app.ai.llm.factory import set_llm  # noqa: E402
from app.ai.llm.fake import FakeLLM  # noqa: E402
from app.core import security  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.main import app  # noqa: E402
from app.storage.factory import set_storage  # noqa: E402
from app.storage.memory import InMemoryStorage  # noqa: E402

BACKEND_DIR = Path(__file__).resolve().parents[1]
APP_ROLE_PASSWORD = make_url(os.environ["DATABASE_URL"]).password or "talentflow_app"


# --- Database ------------------------------------------------------------------------
async def _owner_connect(database: str) -> asyncpg.Connection:
    url = make_url(settings.migrations_database_url)
    return await asyncpg.connect(
        user=url.username,
        password=url.password,
        host=url.host,
        port=url.port,
        database=database,
    )


async def _create_test_database() -> None:
    conn = await _owner_connect("postgres")
    try:
        if not await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", TEST_DB):
            await conn.execute(f'CREATE DATABASE "{TEST_DB}"')
    finally:
        await conn.close()


async def _enable_app_role_login() -> None:
    # Roles are cluster-wide. The migration creates talentflow_app as NOLOGIN;
    # tests (like local dev) give it a password so the app can connect as it.
    conn = await _owner_connect(TEST_DB)
    try:
        await conn.execute(f"ALTER ROLE talentflow_app LOGIN PASSWORD '{APP_ROLE_PASSWORD}'")
    finally:
        await conn.close()


@pytest.fixture(scope="session", autouse=True)
def database() -> None:
    """Create the test database and run all migrations once per test session."""
    asyncio.run(_create_test_database())
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    command.upgrade(cfg, "head")
    asyncio.run(_enable_app_role_login())


async def owner_sql(sql: str, params: dict[str, Any] | None = None) -> list[Any]:
    """Run SQL as the table owner (superuser locally: bypasses RLS). For setup/inspection."""
    engine = create_async_engine(settings.migrations_database_url, poolclass=NullPool)
    try:
        async with engine.begin() as conn:
            result = await conn.execute(text(sql), params or {})
            return list(result.all()) if result.returns_rows else []
    finally:
        await engine.dispose()


@pytest.fixture(autouse=True)
async def clean_tables() -> AsyncIterator[None]:
    yield
    # CASCADE empties every table that references these (all organization-owned tables).
    await owner_sql("TRUNCATE users, organizations RESTART IDENTITY CASCADE")


@pytest.fixture(autouse=True)
def storage() -> Iterator[InMemoryStorage]:
    """Every test gets a fresh, empty in-memory file store instead of Supabase."""
    fake = InMemoryStorage()
    set_storage(fake)
    yield fake
    set_storage(None)


@pytest.fixture(autouse=True)
def fresh_rate_limits() -> Iterator[None]:
    from app.api import rate_limit

    rate_limit.reset()
    yield
    rate_limit.reset()


@pytest.fixture(autouse=True)
def no_ai() -> Iterator[None]:
    """By default AI is off (like a server without keys). Tests opt in with `fake_llm`."""
    set_llm(None)
    set_embeddings(None)
    yield
    set_llm(None)
    set_embeddings(None)


@pytest.fixture
def fake_llm() -> FakeLLM:
    from tests.ai_fakes import default_responders

    fake = FakeLLM()
    default_responders(fake)
    set_llm(fake)
    return fake


@pytest.fixture
def fake_embeddings() -> FakeEmbeddings:
    fake = FakeEmbeddings()
    set_embeddings(fake)
    return fake


# --- Auth (fake Supabase) ------------------------------------------------------------
_PRIVATE_KEY = ec.generate_private_key(ec.SECP256R1())
OTHER_PRIVATE_KEY = ec.generate_private_key(ec.SECP256R1())


@pytest.fixture(autouse=True)
def fake_jwks(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(security, "get_signing_key", lambda _token: _PRIVATE_KEY.public_key())


def make_token(
    user_id: uuid.UUID,
    email: str,
    *,
    expires_in: int = 3600,
    audience: str = "authenticated",
    issuer: str | None = None,
    key: Any = None,
) -> str:
    now = datetime.now(UTC)
    claims = {
        "sub": str(user_id),
        "email": email,
        "aud": audience,
        "iss": issuer or settings.supabase_issuer,
        "role": "authenticated",
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
    }
    return jwt.encode(claims, key or _PRIVATE_KEY, algorithm="ES256")


@dataclass
class ApiUser:
    id: uuid.UUID
    email: str
    token: str = field(repr=False)

    def headers(self, org_id: uuid.UUID | str | None = None) -> dict[str, str]:
        h = {"Authorization": f"Bearer {self.token}"}
        if org_id:
            h["X-Org-Id"] = str(org_id)
        return h


def new_user(label: str) -> ApiUser:
    uid = uuid.uuid4()
    email = f"{label}-{uid.hex[:8]}@example.com"
    return ApiUser(id=uid, email=email, token=make_token(uid, email))


# --- HTTP ----------------------------------------------------------------------------
@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def create_org(client: AsyncClient, user: ApiUser, name: str) -> uuid.UUID:
    r = await client.post("/api/v1/organizations", json={"name": name}, headers=user.headers())
    assert r.status_code == 201, r.text
    return uuid.UUID(r.json()["id"])


async def add_member(
    client: AsyncClient, owner: ApiUser, org_id: uuid.UUID, member: ApiUser, role: str
) -> None:
    """Invite `member` with `role` and accept the invitation as them."""
    r = await client.post(
        "/api/v1/organizations/invitations",
        json={"email": member.email, "role": role},
        headers=owner.headers(org_id),
    )
    assert r.status_code == 201, r.text
    token = r.json()["accept_url"].rsplit("/", 1)[1]
    r = await client.post(f"/api/v1/invitations/{token}/accept", headers=member.headers())
    assert r.status_code == 200, r.text


@pytest.fixture
def user_a() -> ApiUser:
    return new_user("alice")


@pytest.fixture
def user_b() -> ApiUser:
    return new_user("bob")


@pytest.fixture
async def org_a(client: AsyncClient, user_a: ApiUser) -> uuid.UUID:
    return await create_org(client, user_a, "Org A Recruiting")


@pytest.fixture
async def org_b(client: AsyncClient, user_b: ApiUser) -> uuid.UUID:
    return await create_org(client, user_b, "Org B Talent")
