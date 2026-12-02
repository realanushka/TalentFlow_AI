"""embed_candidate: (re)embed a candidate's profile if its text changed, then queue matches."""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings.factory import get_embeddings
from app.core.tenancy import TenantContext
from app.models.enums import DocumentStatus
from app.repositories.candidates import CandidateRepository
from app.repositories.documents import DocumentRepository
from app.repositories.matching import CandidateEmbeddingRepository
from app.services.candidates.profile import effective_profile
from app.services.matching.embedding_text import candidate_text, content_hash
from app.services.processing import queue_matches
from app.workers.tasks.base import TaskSpec, embed_or_raise


async def run(session: AsyncSession, ctx: TenantContext, payload: dict[str, Any]) -> None:
    candidate_id = uuid.UUID(payload["candidate_id"])
    candidate = await CandidateRepository(session, ctx).get(candidate_id)
    if candidate is None:
        return
    client = get_embeddings()
    if client is not None:
        profile = effective_profile(
            candidate, await CandidateRepository(session, ctx).skills(candidate_id)
        )
        documents = await DocumentRepository(session, ctx).for_candidate(candidate_id)
        resume = next(
            (
                d.extracted_text
                for d in documents
                if d.status == DocumentStatus.PARSED and d.extracted_text
            ),
            None,
        )
        text = candidate_text(profile, resume)
        if text.strip():
            digest = content_hash(text, client.model_version)
            repo = CandidateEmbeddingRepository(session, ctx)
            existing = await repo.for_owner(candidate_id)
            if existing is None or existing.content_hash != digest:  # unchanged → no API call
                [vector] = await embed_or_raise(client, [text])
                await repo.upsert(
                    candidate_id,
                    content_hash=digest,
                    model_version=client.model_version,
                    embedding=vector,
                )
    await queue_matches(session, ctx, candidate_id=candidate_id)


TASK = TaskSpec(run=run)
