"""embed_job: (re)embed a job's description and criteria if they changed, then queue matches."""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings.factory import get_embeddings
from app.core.tenancy import TenantContext
from app.repositories.jobs import JobRepository
from app.repositories.matching import JobEmbeddingRepository
from app.services.matching.embedding_text import content_hash, job_text
from app.services.processing import queue_matches
from app.workers.tasks.base import TaskSpec, embed_or_raise


async def run(session: AsyncSession, ctx: TenantContext, payload: dict[str, Any]) -> None:
    job_id = uuid.UUID(payload["job_id"])
    job = await JobRepository(session, ctx).get(job_id)
    if job is None:
        return
    client = get_embeddings()
    if client is not None:
        text = job_text(job)
        digest = content_hash(text, client.model_version)
        repo = JobEmbeddingRepository(session, ctx)
        existing = await repo.for_owner(job_id)
        if existing is None or existing.content_hash != digest:  # unchanged → no API call
            [vector] = await embed_or_raise(client, [text])
            await repo.upsert(
                job_id, content_hash=digest, model_version=client.model_version, embedding=vector
            )
    await queue_matches(session, ctx, job_id=job_id)


TASK = TaskSpec(run=run)
