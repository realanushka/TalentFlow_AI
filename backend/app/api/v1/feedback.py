"""Beta feedback from inside the app (any member of the organization)."""

from fastapi import APIRouter, Depends, status

from app.api.deps import DbSession, Tenant
from app.api.rate_limit import rate_limit
from app.models.beta import Feedback
from app.schemas.feedback import FeedbackCreate, FeedbackCreated

router = APIRouter(prefix="/feedback", tags=["feedback"])

limit_feedback = rate_limit("feedback", lambda: 20, 3600, what="feedback messages")


@router.post(
    "",
    response_model=FeedbackCreated,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_feedback)],
)
async def send_feedback(body: FeedbackCreate, db: DbSession, ctx: Tenant) -> FeedbackCreated:
    """Stored in the sender's organization; read by the product team with
    scripts/beta_report.py --feedback (never shown to other organizations)."""
    item = Feedback(
        organization_id=ctx.org_id,
        user_id=ctx.user_id,
        category=body.category,
        message=body.message,
        page=body.page,
        rating=body.rating,
    )
    db.add(item)
    await db.flush()
    return FeedbackCreated(id=item.id, created_at=item.created_at)
