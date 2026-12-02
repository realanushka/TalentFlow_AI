import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.api.deps import DbSession, Tenant
from app.core.errors import NotFound
from app.repositories.notifications import NotificationRepository
from app.schemas.application import NotificationList, NotificationRead

router = APIRouter(prefix="/notifications", tags=["notifications"])


def _uid(ctx: Tenant) -> uuid.UUID:
    assert ctx.user_id is not None  # API requests always have a signed-in user
    return ctx.user_id


@router.get("", response_model=NotificationList)
async def list_notifications(
    db: DbSession,
    ctx: Tenant,
    unread_only: bool = False,
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
) -> NotificationList:
    """Your notifications in the active organization, newest first."""
    repo = NotificationRepository(db, ctx)
    items = await repo.for_user(_uid(ctx), unread_only=unread_only, limit=limit)
    return NotificationList(
        items=[
            NotificationRead(
                id=n.id,
                type=n.type,
                message=n.message,
                payload=n.payload,
                read_at=n.read_at,
                created_at=n.created_at,
            )
            for n in items
        ],
        unread_count=await repo.unread_count(_uid(ctx)),
    )


@router.post("/{notification_id}/read", status_code=status.HTTP_204_NO_CONTENT)
async def mark_read(notification_id: uuid.UUID, db: DbSession, ctx: Tenant) -> Response:
    repo = NotificationRepository(db, ctx)
    notification = await repo.get(notification_id)
    if notification is None or notification.user_id != _uid(ctx):
        raise NotFound("Notification not found")
    await repo.mark_read(_uid(ctx), notification_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/read-all", status_code=status.HTTP_204_NO_CONTENT)
async def mark_all_read(db: DbSession, ctx: Tenant) -> Response:
    await NotificationRepository(db, ctx).mark_read(_uid(ctx))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
