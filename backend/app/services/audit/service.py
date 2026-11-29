"""`record()` writes one audit event. Used by every service for sensitive actions."""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tenancy import TenantContext
from app.models.audit_log import AuditLog
from app.repositories.audit import AuditRepository

# Metadata keys that could carry personal data are dropped, whatever their value.
_PII_KEY_PARTS = ("email", "phone", "name", "token", "password", "address", "resume", "text")


def strip_pii(metadata: dict[str, Any] | None) -> dict[str, Any]:
    clean: dict[str, Any] = {}
    for key, value in (metadata or {}).items():
        if any(part in key.lower() for part in _PII_KEY_PARTS):
            continue
        if isinstance(value, str | int | float | bool) or value is None:
            clean[key] = value
        else:
            clean[key] = str(value)
    return clean


async def record(
    session: AsyncSession,
    ctx: TenantContext,
    action: str,
    entity_type: str,
    entity_id: uuid.UUID | None = None,
    metadata: dict[str, Any] | None = None,
    ip: str | None = None,
) -> AuditLog:
    return await AuditRepository(session, ctx).add(
        actor_id=ctx.user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        metadata_=strip_pii(metadata),
        ip=ip,
    )
