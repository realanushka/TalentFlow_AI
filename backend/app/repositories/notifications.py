"""Notifications for the signed-in user within the active organization."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select, update

from app.models.notification import Notification
from app.repositories.base import TenantScopedRepository


class NotificationRepository(TenantScopedRepository[Notification]):
    model = Notification

    async def for_user(
        self, user_id: uuid.UUID, *, unread_only: bool, limit: int
    ) -> list[Notification]:
        stmt = self.scoped().where(Notification.user_id == user_id)
        if unread_only:
            stmt = stmt.where(Notification.read_at.is_(None))
        stmt = stmt.order_by(Notification.created_at.desc()).limit(limit)
        return list((await self.session.execute(stmt)).scalars().all())

    async def unread_count(self, user_id: uuid.UUID) -> int:
        stmt = (
            select(func.count())
            .select_from(Notification)
            .where(
                self._org_filter(), Notification.user_id == user_id, Notification.read_at.is_(None)
            )
        )
        return int((await self.session.execute(stmt)).scalar_one())

    async def mark_read(self, user_id: uuid.UUID, notification_id: uuid.UUID | None = None) -> int:
        stmt = (
            update(Notification)
            .where(
                self._org_filter(), Notification.user_id == user_id, Notification.read_at.is_(None)
            )
            .values(read_at=datetime.now(UTC))
        )
        if notification_id:
            stmt = stmt.where(Notification.id == notification_id)
        result = await self.session.execute(stmt)
        return int(result.rowcount or 0)  # type: ignore[attr-defined]
