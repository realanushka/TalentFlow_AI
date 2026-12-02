"""Job queries (tenant-scoped)."""

import uuid

from sqlalchemy import func, or_, select

from app.models.application import Application
from app.models.enums import JobStatus
from app.models.job import Job
from app.repositories.base import TenantScopedRepository


def like_pattern(text: str) -> str:
    """Escape LIKE wildcards in user input, then wrap for a contains-search."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


class JobRepository(TenantScopedRepository[Job]):
    model = Job

    async def search(
        self,
        *,
        q: str | None,
        status: JobStatus | None,
        include_archived: bool,
        limit: int,
        offset: int,
    ) -> list[tuple[Job, int]]:
        """Jobs with their applicant counts, newest first."""
        applicants = (
            select(func.count(Application.id))
            .where(Application.job_id == Job.id, Application.organization_id == self.ctx.org_id)
            .correlate(Job)
            .scalar_subquery()
        )
        stmt = select(Job, applicants).where(self._org_filter())
        if q:
            pattern = like_pattern(q)
            stmt = stmt.where(
                or_(
                    Job.title.ilike(pattern, escape="\\"),
                    Job.department.ilike(pattern, escape="\\"),
                    Job.location.ilike(pattern, escape="\\"),
                )
            )
        if status:
            stmt = stmt.where(Job.status == status)
        if not include_archived:
            stmt = stmt.where(Job.archived_at.is_(None))
        stmt = stmt.order_by(Job.created_at.desc()).limit(limit).offset(offset)
        return [(job, int(count)) for job, count in (await self.session.execute(stmt)).all()]

    async def applicant_count(self, job_id: uuid.UUID) -> int:
        stmt = select(func.count(Application.id)).where(
            Application.job_id == job_id, Application.organization_id == self.ctx.org_id
        )
        return int((await self.session.execute(stmt)).scalar_one())
