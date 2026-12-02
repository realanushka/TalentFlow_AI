"""In-app notifications. Later this can also fan out to email."""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tenancy import TenantContext
from app.models.notification import Notification
from app.repositories.organizations import MembershipRepository


async def notify_members(
    session: AsyncSession,
    ctx: TenantContext,
    notification_type: str,
    message: str,
    payload: dict[str, Any],
) -> int:
    """Notify every member of the active organization except the person who acted."""
    members = await MembershipRepository(session, ctx).list()
    recipients = [m.user_id for m in members if m.user_id != ctx.user_id]
    for user_id in recipients:
        session.add(
            Notification(
                organization_id=ctx.org_id,
                user_id=user_id,
                type=notification_type,
                message=message[:300],
                payload={k: str(v) for k, v in payload.items()},
            )
        )
    await session.flush()
    return len(recipients)
