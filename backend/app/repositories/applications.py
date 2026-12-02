"""Applications, stage history and notes (tenant-scoped)."""

import uuid
from dataclasses import dataclass

from sqlalchemy import Select, select

from app.models.application import Application, Note, StageHistory
from app.models.candidate import Candidate
from app.models.enums import PipelineStage
from app.models.job import Job
from app.models.user import User
from app.repositories.base import TenantScopedRepository


@dataclass
class ApplicationRow:
    application: Application
    candidate: Candidate
    job: Job


class ApplicationRepository(TenantScopedRepository[Application]):
    model = Application

    def _joined(self) -> Select[Application, Candidate, Job]:
        """Application + its candidate + its job, all three filtered by organization."""
        org = self.ctx.org_id
        return (
            select(Application, Candidate, Job)
            .join(
                Candidate,
                (Candidate.id == Application.candidate_id) & (Candidate.organization_id == org),
            )
            .join(Job, (Job.id == Application.job_id) & (Job.organization_id == org))
            .where(Application.organization_id == org)
        )

    async def find(self, job_id: uuid.UUID, candidate_id: uuid.UUID) -> Application | None:
        stmt = self.scoped().where(
            Application.job_id == job_id, Application.candidate_id == candidate_id
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_row(self, application_id: uuid.UUID) -> ApplicationRow | None:
        row = (
            await self.session.execute(self._joined().where(Application.id == application_id))
        ).first()
        return ApplicationRow(*row) if row else None

    async def search(
        self,
        *,
        job_id: uuid.UUID | None = None,
        candidate_id: uuid.UUID | None = None,
        stage: PipelineStage | None = None,
        limit: int = 500,
    ) -> list[ApplicationRow]:
        stmt = self._joined()
        if job_id:
            stmt = stmt.where(Application.job_id == job_id)
        if candidate_id:
            stmt = stmt.where(Application.candidate_id == candidate_id)
        if stage:
            stmt = stmt.where(Application.stage == stage)
        stmt = stmt.order_by(Application.stage_changed_at.desc()).limit(limit)
        return [ApplicationRow(*row) for row in (await self.session.execute(stmt)).all()]

    async def history(self, application_id: uuid.UUID) -> list[tuple[StageHistory, User | None]]:
        stmt = (
            select(StageHistory, User)
            .outerjoin(User, User.id == StageHistory.actor_id)
            .where(
                StageHistory.organization_id == self.ctx.org_id,
                StageHistory.application_id == application_id,
            )
            .order_by(StageHistory.created_at, StageHistory.id)
        )
        return [(h, u) for h, u in (await self.session.execute(stmt)).all()]


class StageHistoryRepository(TenantScopedRepository[StageHistory]):
    model = StageHistory


class NoteRepository(TenantScopedRepository[Note]):
    model = Note

    async def for_application(self, application_id: uuid.UUID) -> list[tuple[Note, User | None]]:
        stmt = (
            select(Note, User)
            .outerjoin(User, User.id == Note.author_id)
            .where(Note.organization_id == self.ctx.org_id, Note.application_id == application_id)
            .order_by(Note.created_at)
        )
        return [(n, u) for n, u in (await self.session.execute(stmt)).all()]
