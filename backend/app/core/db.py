"""Async SQLAlchemy engine, session factory and the per-request DB dependency."""

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

engine = create_async_engine(settings.DATABASE_URL, pool_pre_ping=True)

SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncIterator[AsyncSession]:
    """One transaction per request: commits on success, rolls back on error.

    Step 14 adds `SET LOCAL app.org_id / app.user_id` here for Row Level Security.
    """
    async with SessionLocal() as session, session.begin():
        yield session
