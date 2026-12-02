"""Audit log (admins and owners only)."""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import DbSession, require_permission
from app.core.errors import BadRequest
from app.core.permissions import Permission
from app.core.tenancy import TenantContext
from app.repositories.audit import AuditRepository
from app.schemas.audit import AuditLogPage, AuditLogRead

router = APIRouter(prefix="/audit-logs", tags=["audit"])

CanReadAudit = Annotated[TenantContext, Depends(require_permission(Permission.AUDIT_READ))]


def _parse_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    try:
        stamp, _, last_id = cursor.partition("_")
        return datetime.fromisoformat(stamp), uuid.UUID(last_id)
    except ValueError as exc:
        raise BadRequest("Invalid cursor", code="invalid_cursor") from exc


@router.get("", response_model=AuditLogPage)
async def list_audit_logs(
    db: DbSession,
    ctx: CanReadAudit,
    action: Annotated[
        str | None, Query(max_length=80, description="Action or prefix, e.g. 'candidate.'")
    ] = None,
    entity_type: Annotated[str | None, Query(max_length=40)] = None,
    entity_id: uuid.UUID | None = None,
    cursor: Annotated[
        str | None, Query(max_length=100, description="next_cursor of the previous page")
    ] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> AuditLogPage:
    rows = await AuditRepository(db, ctx).search(
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id else None,
        before=_parse_cursor(cursor) if cursor else None,
        limit=limit,
    )
    items = [
        AuditLogRead(
            id=a.id,
            action=a.action,
            entity_type=a.entity_type,
            entity_id=a.entity_id,
            actor_id=a.actor_id,
            actor_email=u.email if u else None,
            metadata=a.metadata_ or {},
            created_at=a.created_at,
        )
        for a, u in rows
    ]
    last = items[-1] if len(items) == limit else None
    return AuditLogPage(
        items=items,
        next_cursor=f"{last.created_at.isoformat()}_{last.id}" if last else None,
    )
