"""Audit log access. Insert and read only: the table is append-only."""

from app.models.audit_log import AuditLog
from app.repositories.base import TenantScopedRepository


class AuditRepository(TenantScopedRepository[AuditLog]):
    model = AuditLog

    async def delete(self, obj: AuditLog) -> None:
        raise PermissionError("audit_logs is append-only")

    async def recent(self, limit: int = 50) -> list[AuditLog]:
        stmt = self.scoped().order_by(AuditLog.created_at.desc()).limit(limit)
        return list((await self.session.execute(stmt)).scalars().all())
