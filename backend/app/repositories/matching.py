"""Match results and embeddings (tenant-scoped)."""

import uuid
from typing import Any

from sqlalchemy import update

from app.models.embedding import CandidateEmbedding, JobEmbedding
from app.models.match_result import MatchResult
from app.repositories.base import TenantScopedRepository


class MatchRepository(TenantScopedRepository[MatchResult]):
    model = MatchResult

    async def current(self, application_id: uuid.UUID) -> MatchResult | None:
        stmt = (
            self.scoped()
            .where(MatchResult.application_id == application_id, MatchResult.is_current)
            .order_by(MatchResult.created_at.desc())
            .limit(1)
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def current_for_applications(
        self, application_ids: list[uuid.UUID]
    ) -> dict[uuid.UUID, MatchResult]:
        if not application_ids:
            return {}
        rows = await self.list(
            MatchResult.application_id.in_(application_ids),
            MatchResult.is_current,
        )
        return {r.application_id: r for r in rows}

    async def save(self, application_id: uuid.UUID, **values: Any) -> MatchResult:
        """New current result; earlier ones stay as history (is_current = false)."""
        await self.session.execute(
            update(MatchResult)
            .where(
                MatchResult.organization_id == self.ctx.org_id,
                MatchResult.application_id == application_id,
                MatchResult.is_current,
            )
            .values(is_current=False)
        )
        return await self.add(application_id=application_id, is_current=True, **values)


class _EmbeddingRepository[EmbeddingT: (CandidateEmbedding, JobEmbedding)](
    TenantScopedRepository[EmbeddingT]
):
    async def for_owner(
        self, owner_id: uuid.UUID, chunk_type: str = "profile"
    ) -> EmbeddingT | None:
        stmt = self.scoped().where(
            self.model.owner_id == owner_id, self.model.chunk_type == chunk_type
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def upsert(
        self,
        owner_id: uuid.UUID,
        *,
        content_hash: str,
        model_version: str,
        embedding: list[float],
        chunk_type: str = "profile",
    ) -> EmbeddingT:
        existing = await self.for_owner(owner_id, chunk_type)
        if existing is None:
            return await self.add(
                owner_id=owner_id,
                chunk_type=chunk_type,
                content_hash=content_hash,
                model_version=model_version,
                embedding=embedding,
            )
        existing.content_hash = content_hash
        existing.model_version = model_version
        existing.embedding = embedding
        await self.session.flush()
        return existing


class CandidateEmbeddingRepository(_EmbeddingRepository[CandidateEmbedding]):
    model = CandidateEmbedding


class JobEmbeddingRepository(_EmbeddingRepository[JobEmbedding]):
    model = JobEmbedding
