"""Candidate queries (tenant-scoped)."""

import uuid
from dataclasses import dataclass

from sqlalchemy import exists, func, or_, select

from app.models.application import Application
from app.models.candidate import Candidate, CandidateSkill
from app.models.document import Document
from app.models.enums import PipelineStage
from app.repositories.base import TenantScopedRepository
from app.repositories.jobs import like_pattern


@dataclass
class CandidateRow:
    candidate: Candidate
    latest_document: Document | None
    application_count: int


class CandidateRepository(TenantScopedRepository[Candidate]):
    model = Candidate

    async def find_by_email(self, email: str) -> Candidate | None:
        stmt = self.scoped().where(func.lower(Candidate.email) == email.lower())
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def search(
        self,
        *,
        q: str | None,
        job_id: uuid.UUID | None,
        stage: PipelineStage | None,
        limit: int,
        offset: int,
    ) -> list[CandidateRow]:
        org = self.ctx.org_id
        stmt = self.scoped()
        if q:
            pattern = like_pattern(q)
            has_skill = exists().where(
                CandidateSkill.candidate_id == Candidate.id,
                CandidateSkill.organization_id == org,
                CandidateSkill.normalized_skill.ilike(pattern, escape="\\"),
            )
            has_file = exists().where(
                Document.candidate_id == Candidate.id,
                Document.organization_id == org,
                Document.original_filename.ilike(pattern, escape="\\"),
            )
            stmt = stmt.where(
                or_(
                    Candidate.full_name.ilike(pattern, escape="\\"),
                    Candidate.email.ilike(pattern, escape="\\"),
                    has_skill,
                    has_file,
                )
            )
        if job_id or stage:
            conditions = [
                Application.candidate_id == Candidate.id,
                Application.organization_id == org,
            ]
            if job_id:
                conditions.append(Application.job_id == job_id)
            if stage:
                conditions.append(Application.stage == stage)
            stmt = stmt.where(exists().where(*conditions))
        stmt = stmt.order_by(Candidate.created_at.desc()).limit(limit).offset(offset)
        candidates = list((await self.session.execute(stmt)).scalars().all())
        return await self._with_extras(candidates)

    async def _with_extras(self, candidates: list[Candidate]) -> list[CandidateRow]:
        if not candidates:
            return []
        ids = [c.id for c in candidates]
        org = self.ctx.org_id
        docs = (
            await self.session.execute(
                select(Document)
                .where(Document.organization_id == org, Document.candidate_id.in_(ids))
                .order_by(Document.created_at.desc())
            )
        ).scalars()
        latest: dict[uuid.UUID, Document] = {}
        for doc in docs:
            latest.setdefault(doc.candidate_id, doc)
        counts = dict(
            (
                await self.session.execute(
                    select(Application.candidate_id, func.count(Application.id))
                    .where(Application.organization_id == org, Application.candidate_id.in_(ids))
                    .group_by(Application.candidate_id)
                )
            ).all()
        )
        return [CandidateRow(c, latest.get(c.id), int(counts.get(c.id, 0))) for c in candidates]

    async def skills(self, candidate_id: uuid.UUID) -> list[CandidateSkill]:
        stmt = (
            select(CandidateSkill)
            .where(
                CandidateSkill.organization_id == self.ctx.org_id,
                CandidateSkill.candidate_id == candidate_id,
            )
            .order_by(CandidateSkill.skill)
        )
        return list((await self.session.execute(stmt)).scalars().all())
