"""compute_match: score one application and save a new versioned match result."""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFound
from app.core.tenancy import TenantContext
from app.services.matching.service import compute_match
from app.workers.tasks.base import TaskSpec


async def run(session: AsyncSession, ctx: TenantContext, payload: dict[str, Any]) -> None:
    try:
        await compute_match(session, ctx, uuid.UUID(payload["application_id"]))
    except NotFound:
        return  # application deleted while queued


TASK = TaskSpec(run=run)
