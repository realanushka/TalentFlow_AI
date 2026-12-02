"""Audit log access. Insert and read only: the table is append-only."""

import uuid
from datetime import datetime

from sqlalchemy import select, tuple_

from app.models.audit_log import AuditLog
from app.models.user import User
from app.repositories.base import TenantScopedRepository


class AuditRepository(TenantScopedRepository[AuditLog]):
    model = AuditLog

    async def delete(self, obj: AuditLog) -> None:
        raise PermissionError("audit_logs is append-only")

    async def recent(self, limit: int = 50) -> list[AuditLog]:
        stmt = self.scoped().order_by(AuditLog.created_at.desc()).limit(limit)
        return list((await self.session.execute(stmt)).scalars().all())

    async def search(
        self,
        *,
        action: str | None,
        entity_type: str | None,
        entity_id: str | None,
        before: tuple[datetime, uuid.UUID] | None,
        limit: int,
    ) -> list[tuple[AuditLog, User | None]]:
        """Newest first, with the actor's user row. Filter by action prefix, e.g. "candidate."."""
        stmt = (
            select(AuditLog, User)
            .outerjoin(User, User.id == AuditLog.actor_id)
            .where(self._org_filter())
        )
        if action:
            stmt = stmt.where(AuditLog.action.startswith(action, autoescape=True))
        if entity_type:
            stmt = stmt.where(AuditLog.entity_type == entity_type)
        if entity_id:
            stmt = stmt.where(AuditLog.entity_id == entity_id)
        if before:
            # (created_at, id) cursor: events of one request share a timestamp.
            stmt = stmt.where(tuple_(AuditLog.created_at, AuditLog.id) < tuple_(*before))
        stmt = stmt.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit)
        return [(a, u) for a, u in (await self.session.execute(stmt)).all()]
