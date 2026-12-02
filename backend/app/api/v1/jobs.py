import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import DbSession, require_permission
from app.core.permissions import Permission
from app.core.tenancy import TenantContext
from app.models.enums import JobStatus
from app.models.job import Job
from app.repositories.jobs import JobRepository
from app.schemas.job import JobCreate, JobListItem, JobRead, JobStatusUpdate, JobUpdate
from app.services.jobs import service as job_service

router = APIRouter(prefix="/jobs", tags=["jobs"])

CanRead = Annotated[TenantContext, Depends(require_permission(Permission.JOBS_READ))]
CanWrite = Annotated[TenantContext, Depends(require_permission(Permission.JOBS_WRITE))]


def _list_item(job: Job, applicants: int) -> JobListItem:
    return JobListItem(
        id=job.id,
        title=job.title,
        department=job.department,
        location=job.location,
        employment_type=job.employment_type,
        status=job.status,
        archived_at=job.archived_at,
        applicant_count=applicants,
        created_at=job.created_at,
    )


def _skills(job: Job, *, required: bool) -> list[str]:
    """Alphabetical (case-insensitive), so the order is the same on every request."""
    return sorted((s.skill for s in job.skills if s.is_required == required), key=str.lower)


async def _read(db: DbSession, ctx: TenantContext, job: Job) -> JobRead:
    applicants = await JobRepository(db, ctx).applicant_count(job.id)
    return JobRead(
        **_list_item(job, applicants).model_dump(),
        experience_min=job.experience_min,
        experience_max=job.experience_max,
        description=job.description,
        required_skills=_skills(job, required=True),
        preferred_skills=_skills(job, required=False),
        updated_at=job.updated_at,
    )


@router.get("", response_model=list[JobListItem])
async def list_jobs(
    db: DbSession,
    ctx: CanRead,
    q: Annotated[
        str | None, Query(max_length=100, description="Search title, department, location")
    ] = None,
    status_filter: Annotated[JobStatus | None, Query(alias="status")] = None,
    include_archived: bool = False,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[JobListItem]:
    rows = await JobRepository(db, ctx).search(
        q=q, status=status_filter, include_archived=include_archived, limit=limit, offset=offset
    )
    return [_list_item(job, count) for job, count in rows]


@router.post("", response_model=JobRead, status_code=status.HTTP_201_CREATED)
async def create_job(body: JobCreate, db: DbSession, ctx: CanWrite) -> JobRead:
    job = await job_service.create_job(db, ctx, body.model_dump())
    return await _read(db, ctx, job)


@router.get("/{job_id}", response_model=JobRead)
async def get_job(job_id: uuid.UUID, db: DbSession, ctx: CanRead) -> JobRead:
    return await _read(db, ctx, await job_service.get_job(db, ctx, job_id))


@router.patch("/{job_id}", response_model=JobRead)
async def update_job(job_id: uuid.UUID, body: JobUpdate, db: DbSession, ctx: CanWrite) -> JobRead:
    job = await job_service.update_job(db, ctx, job_id, body.model_dump(exclude_unset=True))
    return await _read(db, ctx, job)


@router.patch("/{job_id}/status", response_model=JobRead)
async def change_job_status(
    job_id: uuid.UUID, body: JobStatusUpdate, db: DbSession, ctx: CanWrite
) -> JobRead:
    """draft → open → paused ⇄ open → closed (closed jobs can be re-opened)."""
    job = await job_service.change_status(db, ctx, job_id, body.status)
    return await _read(db, ctx, job)


@router.post("/{job_id}/archive", response_model=JobRead)
async def archive_job(job_id: uuid.UUID, db: DbSession, ctx: CanWrite) -> JobRead:
    return await _read(db, ctx, await job_service.set_archived(db, ctx, job_id, True))


@router.post("/{job_id}/restore", response_model=JobRead)
async def restore_job(job_id: uuid.UUID, db: DbSession, ctx: CanWrite) -> JobRead:
    return await _read(db, ctx, await job_service.set_archived(db, ctx, job_id, False))
