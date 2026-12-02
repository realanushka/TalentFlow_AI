"""Jobs: create/update, status lifecycle, archiving and skill requirements."""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import Conflict, NotFound
from app.core.tenancy import TenantContext
from app.models.enums import JobStatus
from app.models.job import Job, JobSkill
from app.repositories.jobs import JobRepository
from app.services.audit.service import record
from app.services.matching.skills import clean_skill, normalize_skill
from app.services.processing import refresh_job

# Changing any of these changes the job's embedding and/or every match score for it.
MATCH_FIELDS = {
    "title",
    "description",
    "department",
    "experience_min",
    "experience_max",
    "required_skills",
    "preferred_skills",
}

# draft → open → paused ⇄ open → closed; closed jobs can be re-opened.
ALLOWED_STATUS_CHANGES: dict[JobStatus, frozenset[JobStatus]] = {
    JobStatus.DRAFT: frozenset({JobStatus.OPEN, JobStatus.CLOSED}),
    JobStatus.OPEN: frozenset({JobStatus.PAUSED, JobStatus.CLOSED}),
    JobStatus.PAUSED: frozenset({JobStatus.OPEN, JobStatus.CLOSED}),
    JobStatus.CLOSED: frozenset({JobStatus.OPEN}),
}

JOB_FIELDS = (
    "title",
    "department",
    "location",
    "employment_type",
    "experience_min",
    "experience_max",
    "description",
)


async def get_job(session: AsyncSession, ctx: TenantContext, job_id: uuid.UUID) -> Job:
    job = await JobRepository(session, ctx).get(job_id)
    if job is None:
        raise NotFound("Job not found")
    return job


def _desired_skills(required: list[str], preferred: list[str]) -> dict[str, tuple[str, bool]]:
    """normalized -> (display, is_required). A skill listed in both counts as required."""
    desired: dict[str, tuple[str, bool]] = {}
    # Required first, and the first spelling typed wins ("Python" beats a later "python").
    for skills, is_required in ((required, True), (preferred, False)):
        for skill in skills:
            key = normalize_skill(skill)
            if key and key not in desired:
                desired[key] = (clean_skill(skill), is_required)
    return desired


def _sync_skills(ctx: TenantContext, job: Job, required: list[str], preferred: list[str]) -> None:
    """Update in place: keeps unchanged rows (avoids unique-constraint churn)."""
    desired = _desired_skills(required, preferred)
    by_key = {s.normalized_skill: s for s in job.skills}
    for key, existing in by_key.items():
        if key not in desired:
            job.skills.remove(existing)
    for key, (display, is_required) in desired.items():
        if key in by_key:
            by_key[key].skill, by_key[key].is_required = display, is_required
        else:
            job.skills.append(
                JobSkill(
                    organization_id=ctx.org_id,
                    skill=display,
                    normalized_skill=key,
                    is_required=is_required,
                )
            )


def _check_experience(job: Job) -> None:
    if (
        job.experience_min is not None
        and job.experience_max is not None
        and job.experience_min > job.experience_max
    ):
        raise Conflict(
            "Minimum experience can't be more than maximum", code="invalid_experience_range"
        )


async def create_job(session: AsyncSession, ctx: TenantContext, data: dict[str, Any]) -> Job:
    job = Job(
        organization_id=ctx.org_id,
        status=JobStatus.DRAFT,
        created_by=ctx.user_id,
        skills=[],
        **{f: data.get(f) for f in JOB_FIELDS if f in data},
    )
    if job.description is None:
        job.description = ""
    _check_experience(job)
    _sync_skills(ctx, job, data.get("required_skills") or [], data.get("preferred_skills") or [])
    session.add(job)
    await session.flush()
    await record(session, ctx, "job.created", "job", job.id)
    await refresh_job(session, ctx, job.id)
    return job


async def update_job(
    session: AsyncSession, ctx: TenantContext, job_id: uuid.UUID, changes: dict[str, Any]
) -> Job:
    job = await get_job(session, ctx, job_id)
    for field in JOB_FIELDS:
        if field in changes:
            setattr(job, field, changes[field])
    if job.description is None:  # description is NOT NULL; clearing it means empty text
        job.description = ""
    _check_experience(job)
    if "required_skills" in changes or "preferred_skills" in changes:
        current_required = [s.skill for s in job.skills if s.is_required]
        current_preferred = [s.skill for s in job.skills if not s.is_required]
        _sync_skills(
            ctx,
            job,
            changes["required_skills"]
            if changes.get("required_skills") is not None
            else current_required,
            changes["preferred_skills"]
            if changes.get("preferred_skills") is not None
            else current_preferred,
        )
    await session.flush()
    await record(session, ctx, "job.updated", "job", job.id, {"fields": ",".join(sorted(changes))})
    if MATCH_FIELDS & changes.keys():
        await refresh_job(session, ctx, job.id)
    return job


async def change_status(
    session: AsyncSession, ctx: TenantContext, job_id: uuid.UUID, status: JobStatus
) -> Job:
    job = await get_job(session, ctx, job_id)
    if job.archived_at is not None:
        raise Conflict("Restore this job before changing its status", code="job_archived")
    if status == job.status:
        return job
    if status not in ALLOWED_STATUS_CHANGES[job.status]:
        raise Conflict(
            f"A {job.status.value} job can't be moved to {status.value}", code="invalid_transition"
        )
    previous = job.status
    job.status = status
    await session.flush()
    await record(
        session,
        ctx,
        "job.status_changed",
        "job",
        job.id,
        {"from": previous.value, "to": status.value},
    )
    return job


async def set_archived(
    session: AsyncSession, ctx: TenantContext, job_id: uuid.UUID, archived: bool
) -> Job:
    job = await get_job(session, ctx, job_id)
    if archived and job.archived_at is None:
        job.archived_at = datetime.now(UTC)
        await record(session, ctx, "job.archived", "job", job.id)
    elif not archived and job.archived_at is not None:
        job.archived_at = None
        await record(session, ctx, "job.restored", "job", job.id)
    await session.flush()
    return job
