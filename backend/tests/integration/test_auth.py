"""Step 12: the backend only trusts valid Supabase tokens."""

import uuid

import pytest
from httpx import AsyncClient

from tests.conftest import OTHER_PRIVATE_KEY, ApiUser, make_token, owner_sql


async def test_me_without_token_is_401(client: AsyncClient) -> None:
    r = await client.get("/api/v1/me")
    assert r.status_code == 401
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["code"] == "missing_token"
    assert r.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    ("label", "token_kwargs"),
    [
        ("expired", {"expires_in": -10}),
        ("wrong audience", {"audience": "anon"}),
        ("wrong issuer", {"issuer": "https://evil.supabase.co/auth/v1"}),
        ("wrong key", {"key": OTHER_PRIVATE_KEY}),
    ],
)
async def test_me_rejects_bad_tokens(
    client: AsyncClient, label: str, token_kwargs: dict[str, object]
) -> None:
    token = make_token(uuid.uuid4(), "x@example.com", **token_kwargs)  # type: ignore[arg-type]
    r = await client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401, label
    assert r.json()["code"] in {"invalid_token", "token_expired"}


async def test_me_rejects_garbage(client: AsyncClient) -> None:
    r = await client.get("/api/v1/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert r.status_code == 401
    assert r.json()["code"] == "invalid_token"


async def test_me_creates_local_user_on_first_login(client: AsyncClient, user_a: ApiUser) -> None:
    r = await client.get("/api/v1/me", headers=user_a.headers())
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == str(user_a.id)
    assert body["email"] == user_a.email
    assert body["memberships"] == []
    rows = await owner_sql("SELECT email FROM users WHERE id = :id", {"id": user_a.id})
    assert rows == [(user_a.email,)]


async def test_email_change_in_supabase_is_synced(client: AsyncClient, user_a: ApiUser) -> None:
    await client.get("/api/v1/me", headers=user_a.headers())
    new_email = f"renamed-{user_a.email}"
    token = make_token(user_a.id, new_email.upper())
    r = await client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert r.json()["email"] == new_email  # stored lowercase
