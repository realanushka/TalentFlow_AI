"""purge_retention: delete this organization's candidates older than its retention period.

"Older" = created before the cutoff AND not touched since: no profile edit and no
application stage change after the cutoff. Anyone still moving through a pipeline stays.
Queued for every organization with a retention period by enqueue_retention_purges()
(see migration 0006), which the worker calls every few hours.
"""

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tenancy import TenantContext
from app.models.application import Application
from app.models.candidate import Candidate
from app.models.organization import Organization
from app.services.audit.service import record
from app.services.candidates.deletion import delete_candidates
from app.storage.factory import get_storage
from app.workers.tasks.base import TaskSpec

BATCH = 200  # bounded work per run; the next run picks up the rest


async def run(session: AsyncSession, ctx: TenantContext, _payload: dict[str, Any]) -> None:
    org = await session.get(Organization, ctx.org_id)
    if org is None or org.retention_days is None:
        return
    cutoff = datetime.now(UTC) - timedelta(days=org.retention_days)
    recent_activity = exists().where(
        Application.organization_id == ctx.org_id,
        Application.candidate_id == Candidate.id,
        Application.stage_changed_at >= cutoff,
    )
    stmt = (
        select(Candidate)
        .where(
            Candidate.organization_id == ctx.org_id,
            Candidate.created_at < cutoff,
            Candidate.updated_at < cutoff,
            ~recent_activity,
        )
        .order_by(Candidate.created_at)
        .limit(BATCH)
    )
    candidates = list((await session.execute(stmt)).scalars())
    if not candidates:
        return
    deleted = await delete_candidates(session, ctx, get_storage(), candidates, reason="retention")
    await record(
        session,
        ctx,
        "retention.purged",
        "organization",
        ctx.org_id,
        {"deleted": deleted, "retention_days": org.retention_days},
    )


TASK = TaskSpec(run=run)
