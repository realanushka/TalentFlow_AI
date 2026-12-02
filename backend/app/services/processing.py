"""Queue follow-up AI work. Chain: parse_document → embed_candidate → compute_match.

Job edits:          embed_job → compute_match (every application to that job)
Profile edits:      embed_candidate → compute_match (every application of that candidate)
New application:    compute_match
Embedding tasks always run (they skip the API call when embeddings are off or the text
is unchanged), so match scores are always refreshed after a change.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tenancy import TenantContext
from app.models.application import Application
from app.repositories.processing_jobs import ProcessingJobRepository

PARSE_DOCUMENT = "parse_document"
EMBED_CANDIDATE = "embed_candidate"
EMBED_JOB = "embed_job"
COMPUTE_MATCH = "compute_match"
PURGE_RETENTION = "purge_retention"


async def refresh_candidate(
    session: AsyncSession, ctx: TenantContext, candidate_id: uuid.UUID
) -> None:
    await ProcessingJobRepository(session, ctx).enqueue_once(
        EMBED_CANDIDATE, {"candidate_id": str(candidate_id)}
    )


async def refresh_job(session: AsyncSession, ctx: TenantContext, job_id: uuid.UUID) -> None:
    await ProcessingJobRepository(session, ctx).enqueue_once(EMBED_JOB, {"job_id": str(job_id)})


async def queue_match(session: AsyncSession, ctx: TenantContext, application_id: uuid.UUID) -> bool:
    """True if a new job was queued (False: one is already waiting)."""
    job = await ProcessingJobRepository(session, ctx).enqueue_once(
        COMPUTE_MATCH, {"application_id": str(application_id)}
    )
    return job is not None


async def queue_matches(
    session: AsyncSession,
    ctx: TenantContext,
    *,
    candidate_id: uuid.UUID | None = None,
    job_id: uuid.UUID | None = None,
) -> int:
    stmt = select(Application.id).where(Application.organization_id == ctx.org_id)
    if candidate_id:
        stmt = stmt.where(Application.candidate_id == candidate_id)
    if job_id:
        stmt = stmt.where(Application.job_id == job_id)
    ids = list((await session.execute(stmt)).scalars())
    for application_id in ids:
        await queue_match(session, ctx, application_id)
    return len(ids)
