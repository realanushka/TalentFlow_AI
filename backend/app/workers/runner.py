"""The background worker: an asyncio loop inside the API process (free-tier friendly).

claim (any org) → set that org's RLS context → on_start (committed) → run
  ├─ success           → job done
  ├─ PermanentTaskError → job failed now, on_failure()
  └─ other exception    → retry with exponential backoff; after max attempts: failed, on_failure()
"""

import asyncio
import logging
import time
import uuid
from typing import Any

from sqlalchemy import text

from app.core.config import settings
from app.core.db import SessionLocal, set_rls_org
from app.core.tenancy import system_context
from app.models.enums import ProcessingStatus
from app.repositories.processing_jobs import ProcessingJobRepository, claim_next
from app.workers.tasks import TASKS
from app.workers.tasks.base import PermanentTaskError

logger = logging.getLogger("app.worker")


def retry_delay(attempts: int) -> float:
    """10s, 20s, 40s, ... (base from settings)."""
    return float(settings.WORKER_RETRY_BASE_SECONDS * 2 ** max(attempts - 1, 0))


async def _claim() -> dict[str, Any] | None:
    async with SessionLocal() as session, session.begin():
        return await claim_next(session)


async def _finish(job: dict[str, Any], *, error: str | None, permanent: bool = False) -> None:
    """Record the outcome in a fresh transaction (the task's own one may have rolled back)."""
    org_id: uuid.UUID = job["organization_id"]
    ctx = system_context(org_id)
    spec = TASKS.get(job["type"])
    async with SessionLocal() as session, session.begin():
        await set_rls_org(session, org_id)
        repo = ProcessingJobRepository(session, ctx)
        if error is None:
            await repo.mark_done(job["id"])
            return
        status = await repo.mark_retry_or_failed(
            job["id"], error, retry_delay(job["attempts"]), permanent
        )
        if status == ProcessingStatus.FAILED and spec and spec.on_failure:
            await spec.on_failure(session, ctx, job["payload"], error)


async def run_once() -> bool:
    """Process at most one job. Returns False when the queue is empty."""
    job = await _claim()
    if job is None:
        return False

    spec = TASKS.get(job["type"])
    log_extra = {"job_id": str(job["id"]), "job_type": job["type"], "attempt": job["attempts"]}
    if spec is None:
        logger.error("unknown_job_type", extra=log_extra)
        await _finish(job, error="unknown_job_type", permanent=True)
        return True

    ctx = system_context(job["organization_id"])
    try:
        if spec.on_start:
            async with SessionLocal() as session, session.begin():
                await set_rls_org(session, ctx.org_id)
                await spec.on_start(session, ctx, job["payload"])
        async with SessionLocal() as session, session.begin():
            await set_rls_org(session, ctx.org_id)
            await spec.run(session, ctx, job["payload"])
    except PermanentTaskError as exc:
        logger.warning("job_failed_permanently", extra={**log_extra, "code": exc.code})
        await _finish(job, error=exc.code, permanent=True)
    except Exception as exc:
        # Store only the exception type: messages can contain personal data.
        logger.exception("job_error", extra=log_extra)
        await _finish(job, error=type(exc).__name__)
    else:
        logger.info("job_done", extra=log_extra)
        await _finish(job, error=None)
    return True


async def schedule_retention_purges() -> int:
    """Queue one purge per organization that has a retention period (migration 0006)."""
    async with SessionLocal() as session, session.begin():
        queued = (await session.execute(text("SELECT enqueue_retention_purges()"))).scalar_one()
    if queued:
        logger.info("retention_purges_queued", extra={"count": queued})
    return int(queued)


class Worker:
    def __init__(self) -> None:
        self._task: asyncio.Task[None] | None = None
        self._stopping = asyncio.Event()
        self._next_retention_check = 0.0  # monotonic seconds; 0 = check on start

    async def _loop(self) -> None:
        logger.info("worker_started")
        while not self._stopping.is_set():
            if time.monotonic() >= self._next_retention_check:
                try:
                    await schedule_retention_purges()
                except Exception:
                    logger.exception("retention_schedule_error")
                self._next_retention_check = (
                    time.monotonic() + settings.RETENTION_CHECK_HOURS * 3600
                )
            try:
                processed = await run_once()
            except Exception:  # never let the loop die (e.g. database briefly unreachable)
                logger.exception("worker_loop_error")
                processed = False
            if not processed:
                try:
                    await asyncio.wait_for(
                        self._stopping.wait(), timeout=settings.WORKER_POLL_SECONDS
                    )
                except TimeoutError:
                    pass
        logger.info("worker_stopped")

    def start(self) -> None:
        if self._task is None:
            self._stopping.clear()
            self._task = asyncio.create_task(self._loop(), name="talentflow-worker")

    async def stop(self) -> None:
        if self._task is not None:
            self._stopping.set()
            await self._task
            self._task = None
