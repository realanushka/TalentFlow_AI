"""Async SQLAlchemy engine, session factory, per-request DB dependency and RLS context."""

import uuid
from collections.abc import AsyncIterator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings

# Tests open a new event loop per test; pooled asyncpg connections can't cross loops.
_engine_kwargs: dict[str, object] = (
    {"poolclass": NullPool} if settings.ENVIRONMENT == "test" else {"pool_pre_ping": True}
)
engine = create_async_engine(settings.DATABASE_URL, **_engine_kwargs)

SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncIterator[AsyncSession]:
    """One transaction per request: commits on success, rolls back on error."""
    async with SessionLocal() as session, session.begin():
        yield session


async def set_rls_user(session: AsyncSession, user_id: uuid.UUID, email: str) -> None:
    """Tell PostgreSQL who is asking. Lasts until the end of the current transaction."""
    await session.execute(
        text(
            "SELECT set_config('app.user_id', :uid, true), "
            "set_config('app.user_email', :em, true)"
        ),
        {"uid": str(user_id), "em": email.lower()},
    )


async def set_rls_org(session: AsyncSession, org_id: uuid.UUID) -> None:
    """Select the active organization for RLS. Only call after the membership check
    (or when creating an organization / accepting a verified invitation)."""
    await session.execute(
        text("SELECT set_config('app.org_id', :oid, true)"), {"oid": str(org_id)}
    )
