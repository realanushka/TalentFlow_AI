"""The background queue table."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import ProcessingStatus
from app.models.processing_job import ProcessingJob
from app.repositories.base import TenantScopedRepository


class ProcessingJobRepository(TenantScopedRepository[ProcessingJob]):
    model = ProcessingJob

    async def enqueue(
        self, job_type: str, payload: dict[str, Any], max_attempts: int = 3
    ) -> ProcessingJob:
        return await self.add(type=job_type, payload=payload, max_attempts=max_attempts)

    async def enqueue_once(self, job_type: str, payload: dict[str, Any]) -> ProcessingJob | None:
        """Enqueue unless an identical job is already waiting (avoids duplicate work when
        several changes happen in a row). Returns None when one was already queued."""
        stmt = self.scoped().where(
            ProcessingJob.type == job_type,
            ProcessingJob.status == ProcessingStatus.QUEUED,
            ProcessingJob.payload.contains(payload),
        )
        if (await self.session.execute(stmt.limit(1))).scalar_one_or_none() is not None:
            return None
        return await self.enqueue(job_type, payload)

    async def count_since(self, job_type: str, since: datetime) -> int:
        stmt = (
            select(func.count())
            .select_from(ProcessingJob)
            .where(
                self._org_filter(),
                ProcessingJob.type == job_type,
                ProcessingJob.created_at >= since,
            )
        )
        return int((await self.session.execute(stmt)).scalar_one())

    async def mark_done(self, job_id: uuid.UUID) -> None:
        job = await self.get(job_id)
        if job:
            job.status = ProcessingStatus.DONE
            job.locked_at = None
            job.last_error = None
            await self.session.flush()

    async def mark_retry_or_failed(
        self, job_id: uuid.UUID, error: str, delay_seconds: float, permanent: bool
    ) -> ProcessingStatus:
        job = await self.get(job_id)
        if job is None:
            return ProcessingStatus.FAILED
        job.last_error = error[:1000]
        job.locked_at = None
        if permanent or job.attempts >= job.max_attempts:
            job.status = ProcessingStatus.FAILED
        else:
            job.status = ProcessingStatus.QUEUED
            job.run_after = datetime.now(UTC) + timedelta(seconds=delay_seconds)
        await self.session.flush()
        return job.status


async def claim_next(session: AsyncSession) -> dict[str, Any] | None:
    """Atomically claim the next due job from ANY organization (see migration 0004).

    Returns plain values (not an ORM object): the claim happens outside any
    organization context, and the task runs later in its own transaction.
    """
    row = (await session.execute(text("SELECT * FROM claim_processing_job()"))).mappings().first()
    return dict(row) if row else None
