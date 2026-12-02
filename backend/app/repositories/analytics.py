"""Aggregate queries for analytics, scoped to the caller's organization."""

import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tenancy import TenantContext
from app.models.application import Application, StageHistory
from app.models.enums import JobStatus, PipelineStage
from app.models.job import Job


class AnalyticsRepository:
    def __init__(self, session: AsyncSession, ctx: TenantContext) -> None:
        self.session = session
        self.org = ctx.org_id

    async def open_jobs(self) -> int:
        stmt = select(func.count(Job.id)).where(
            Job.organization_id == self.org, Job.status == JobStatus.OPEN, Job.archived_at.is_(None)
        )
        return int((await self.session.execute(stmt)).scalar_one())

    async def applications_by_stage(self) -> dict[PipelineStage, int]:
        stmt = (
            select(Application.stage, func.count(Application.id))
            .join(Job, (Job.id == Application.job_id) & (Job.organization_id == self.org))
            .where(Application.organization_id == self.org, Job.archived_at.is_(None))
            .group_by(Application.stage)
        )
        return {stage: int(n) for stage, n in (await self.session.execute(stmt)).all()}

    async def applications_per_job(self, limit: int = 10) -> list[tuple[uuid.UUID, str, int]]:
        count = func.count(Application.id)
        stmt = (
            select(Job.id, Job.title, count)
            .join(
                Application,
                (Application.job_id == Job.id) & (Application.organization_id == self.org),
                isouter=True,
            )
            .where(Job.organization_id == self.org, Job.archived_at.is_(None))
            .group_by(Job.id, Job.title)
            .order_by(count.desc(), Job.title)
            .limit(limit)
        )
        return [(i, t, int(n)) for i, t, n in (await self.session.execute(stmt)).all()]

    async def stage_events(self) -> list[tuple[uuid.UUID, PipelineStage, datetime]]:
        """Every stage change: (application, stage entered, when), oldest first."""
        stmt = (
            select(StageHistory.application_id, StageHistory.to_stage, StageHistory.created_at)
            .where(StageHistory.organization_id == self.org)
            .order_by(StageHistory.application_id, StageHistory.created_at, StageHistory.id)
        )
        return [(a, s, t) for a, s, t in (await self.session.execute(stmt)).all()]
