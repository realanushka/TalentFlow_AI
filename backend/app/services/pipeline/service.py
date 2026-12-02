"""Applications and stage moves: history, audit and notifications on every change."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import BadRequest, Conflict, NotFound
from app.core.tenancy import TenantContext
from app.models.application import Application, StageHistory
from app.models.enums import PipelineStage
from app.models.user import User
from app.repositories.applications import (
    ApplicationRepository,
    ApplicationRow,
    StageHistoryRepository,
)
from app.repositories.candidates import CandidateRepository
from app.repositories.documents import DocumentRepository
from app.repositories.jobs import JobRepository
from app.services.audit.service import record
from app.services.candidates.service import display_name
from app.services.notifications.service import notify_members
from app.services.pipeline.transitions import BOARD_ORDER, check_transition, requires_reason
from app.services.processing import queue_match

STAGE_LABELS = {s: s.value.capitalize() for s in PipelineStage}


async def get_row(
    session: AsyncSession, ctx: TenantContext, application_id: uuid.UUID
) -> ApplicationRow:
    row = await ApplicationRepository(session, ctx).get_row(application_id)
    if row is None:
        raise NotFound("Application not found")
    return row


async def candidate_label(session: AsyncSession, ctx: TenantContext, row: ApplicationRow) -> str:
    docs = await DocumentRepository(session, ctx).for_candidate(row.candidate.id)
    return display_name(row.candidate, docs[0] if docs else None)


async def create_application(
    session: AsyncSession, ctx: TenantContext, job_id: uuid.UUID, candidate_id: uuid.UUID
) -> Application:
    job = await JobRepository(session, ctx).get(job_id)
    candidate = await CandidateRepository(session, ctx).get(candidate_id)
    if job is None or job.archived_at is not None:
        raise NotFound("Job not found")
    if candidate is None:
        raise NotFound("Candidate not found")

    repo = ApplicationRepository(session, ctx)
    if await repo.find(job_id, candidate_id):
        raise Conflict("This candidate has already applied to this job", code="application_exists")

    application = await repo.add(
        job_id=job_id,
        candidate_id=candidate_id,
        stage=PipelineStage.APPLIED,
        created_by=ctx.user_id,
    )
    await StageHistoryRepository(session, ctx).add(
        application_id=application.id,
        from_stage=None,
        to_stage=PipelineStage.APPLIED,
        actor_id=ctx.user_id,
    )
    await record(
        session, ctx, "application.created", "application", application.id, {"job_id": str(job_id)}
    )
    await queue_match(session, ctx, application.id)  # score it in the background

    row = await get_row(session, ctx, application.id)
    name = await candidate_label(session, ctx, row)
    await notify_members(
        session,
        ctx,
        "application.created",
        f"New application: {name} for {job.title}",
        {"application_id": application.id, "candidate_id": candidate_id, "job_id": job_id},
    )
    return application


async def move_stage(
    session: AsyncSession,
    ctx: TenantContext,
    application_id: uuid.UUID,
    *,
    to_stage: PipelineStage,
    expected_stage: PipelineStage,
    reason: str | None,
) -> ApplicationRow:
    row = await get_row(session, ctx, application_id)
    application = row.application
    # Optimistic lock: if someone else moved it since you loaded the page, don't overwrite.
    if application.stage != expected_stage:
        raise Conflict(
            f"This application was moved to {STAGE_LABELS[application.stage]} by someone else. "
            "Refresh and try again.",
            code="stage_conflict",
        )
    check_transition(application.stage, to_stage)
    reason = (reason or "").strip() or None
    if requires_reason(to_stage) and not reason:
        raise BadRequest(
            "Please give a reason for rejecting or withdrawing", code="reason_required"
        )

    from_stage = application.stage
    application.stage = to_stage
    application.stage_changed_at = datetime.now(UTC)
    await StageHistoryRepository(session, ctx).add(
        application_id=application.id,
        from_stage=from_stage,
        to_stage=to_stage,
        actor_id=ctx.user_id,
        reason=reason,
    )
    await session.flush()
    # The reason is free text (may mention people), so it stays out of the audit log.
    await record(
        session,
        ctx,
        "application.stage_changed",
        "application",
        application.id,
        {"from_stage": from_stage.value, "to_stage": to_stage.value},
    )
    name = await candidate_label(session, ctx, row)
    await notify_members(
        session,
        ctx,
        "application.stage_changed",
        f"{name} moved to {STAGE_LABELS[to_stage]} for {row.job.title}",
        {
            "application_id": application.id,
            "candidate_id": row.candidate.id,
            "job_id": row.job.id,
            "from_stage": from_stage.value,
            "to_stage": to_stage.value,
        },
    )
    return row


async def history(
    session: AsyncSession, ctx: TenantContext, application_id: uuid.UUID
) -> list[tuple[StageHistory, User | None]]:
    await get_row(session, ctx, application_id)
    return await ApplicationRepository(session, ctx).history(application_id)


@dataclass
class BoardCardData:
    row: ApplicationRow
    candidate_name: str


async def board(
    session: AsyncSession, ctx: TenantContext, job_id: uuid.UUID | None
) -> dict[PipelineStage, list[BoardCardData]]:
    rows = [
        r
        for r in await ApplicationRepository(session, ctx).search(job_id=job_id)
        if r.job.archived_at is None
    ]
    latest = await DocumentRepository(session, ctx).latest_for_candidates(
        list({r.candidate.id for r in rows})
    )
    columns: dict[PipelineStage, list[BoardCardData]] = {stage: [] for stage in BOARD_ORDER}
    for row in rows:
        name = display_name(row.candidate, latest.get(row.candidate.id))
        columns[row.application.stage].append(BoardCardData(row, name))
    return columns
