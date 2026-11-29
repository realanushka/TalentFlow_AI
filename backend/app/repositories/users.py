"""Users are global (not tenant-scoped): looked up by their Supabase id."""

import uuid

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, user_id: uuid.UUID) -> User | None:
        return await self.session.get(User, user_id)

    async def upsert(self, user_id: uuid.UUID, email: str) -> User:
        """Create the local user on first login; keep the email in sync with Supabase."""
        stmt = (
            insert(User)
            .values(id=user_id, email=email)
            .on_conflict_do_update(index_elements=[User.id], set_={"email": email})
            .returning(User)
        )
        user = (await self.session.execute(stmt)).scalar_one()
        return user

    async def get_many(self, user_ids: list[uuid.UUID]) -> dict[uuid.UUID, User]:
        if not user_ids:
            return {}
        rows = await self.session.execute(select(User).where(User.id.in_(user_ids)))
        return {u.id: u for u in rows.scalars()}
