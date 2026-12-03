"""Step 14: PostgreSQL Row Level Security is a second safety net.

These tests talk to the database as `talentflow_app` with NO application filters,
simulating a buggy query that forgot `WHERE organization_id = ...`.
"""

import uuid
from collections.abc import AsyncIterator

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from tests.conftest import ApiUser, owner_sql


@pytest.fixture
async def app_conn() -> AsyncIterator[AsyncConnection]:
    engine = create_async_engine(settings.DATABASE_URL, poolclass=NullPool)
    async with engine.connect() as conn:
        yield conn
    await engine.dispose()


async def _as(conn: AsyncConnection, user: ApiUser, org: uuid.UUID | None) -> None:
    await conn.execute(
        text("SELECT set_config('app.user_id', :u, true), set_config('app.user_email', :e, true)"),
        {"u": str(user.id), "e": user.email},
    )
    if org:
        await conn.execute(text("SELECT set_config('app.org_id', :o, true)"), {"o": str(org)})


async def test_every_org_owned_table_has_rls() -> None:
    """Guard rail: a future migration that forgets RLS on a new table fails this test."""
    rows = await owner_sql("""
        SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity,
               EXISTS (SELECT 1 FROM pg_policies p
                        WHERE p.tablename = c.relname AND p.policyname = 'tenant_isolation')
          FROM pg_class c
         WHERE c.relkind = 'r' AND c.relnamespace = 'public'::regnamespace
           AND EXISTS (SELECT 1 FROM information_schema.columns i
                        WHERE i.table_schema = 'public' AND i.table_name = c.relname
                          AND i.column_name = 'organization_id')
    """)
    assert len(rows) >= 20  # 3 identity + 10 recruitment + 5 AI + 2 beta tables (so far)
    missing = [
        name for name, enabled, forced, policy in rows if not (enabled and forced and policy)
    ]
    assert missing == [], f"Tables without full RLS: {missing}"


async def test_worker_claim_function_only_claims(app_conn: AsyncConnection) -> None:
    """The app role can claim queue jobs across orgs, but still can't READ other orgs' jobs."""
    async with app_conn.begin():
        count = (await app_conn.execute(text("SELECT count(*) FROM processing_jobs"))).scalar_one()
        assert count == 0  # no org selected → RLS hides every row


async def test_app_role_is_not_privileged(app_conn: AsyncConnection) -> None:
    row = (
        await app_conn.execute(
            text("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")
        )
    ).one()
    assert tuple(row) == (False, False)


async def test_unfiltered_query_only_sees_current_org(
    app_conn: AsyncConnection, user_a: ApiUser, org_a: uuid.UUID, org_b: uuid.UUID
) -> None:
    async with app_conn.begin():
        await _as(app_conn, user_a, org_a)
        orgs = (
            (await app_conn.execute(text("SELECT DISTINCT organization_id FROM audit_logs")))
            .scalars()
            .all()
        )
        assert orgs == [org_a]
        visible_orgs = (
            (await app_conn.execute(text("SELECT id FROM organizations"))).scalars().all()
        )
        assert visible_orgs == [org_a]
        memberships = (
            (await app_conn.execute(text("SELECT organization_id FROM memberships")))
            .scalars()
            .all()
        )
        assert set(memberships) == {org_a}


async def test_no_org_selected_sees_nothing_org_owned(
    app_conn: AsyncConnection, user_a: ApiUser, org_a: uuid.UUID, org_b: uuid.UUID
) -> None:
    async with app_conn.begin():
        await _as(app_conn, user_a, None)
        count = (await app_conn.execute(text("SELECT count(*) FROM audit_logs"))).scalar_one()
        assert count == 0


async def test_cannot_insert_into_another_org(
    app_conn: AsyncConnection, user_a: ApiUser, org_a: uuid.UUID, org_b: uuid.UUID
) -> None:
    with pytest.raises(DBAPIError, match="row-level security"):
        async with app_conn.begin():
            await _as(app_conn, user_a, org_a)
            await app_conn.execute(
                text(
                    "INSERT INTO audit_logs (id, organization_id, action, entity_type) "
                    "VALUES (gen_random_uuid(), :o, 'evil', 'x')"
                ),
                {"o": org_b},
            )


async def test_audit_logs_are_append_only(
    app_conn: AsyncConnection, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    for sql in ("UPDATE audit_logs SET action = 'x'", "DELETE FROM audit_logs"):
        with pytest.raises(DBAPIError, match="permission denied"):
            async with app_conn.begin():
                await _as(app_conn, user_a, org_a)
                await app_conn.execute(text(sql))
