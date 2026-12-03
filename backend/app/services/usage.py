"""Usage events for the beta (Step 55): what happened, never who or what it contained.

Events: "match.viewed" (a recruiter opened a match explanation) and "ai.call" (one LLM
request: purpose, model, tokens, milliseconds, success). The rest of the funnel (job
created, resume parsed, stage moved) already lives in jobs, documents and stage_history.
"""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.llm.usage import LLMCall
from app.core.tenancy import TenantContext
from app.models.beta import UsageEvent
from app.services.audit.service import strip_pii


async def record_event(
    session: AsyncSession,
    ctx: TenantContext,
    event: str,
    entity_id: uuid.UUID | None = None,
    props: dict[str, Any] | None = None,
    metrics: dict[str, int | float] | None = None,
) -> None:
    """`props` goes through the audit log's PII filter (it drops keys such as "token" or
    "email"). `metrics` are plain numbers (token counts, milliseconds), which can't carry
    personal data, so they are stored as given."""
    clean = strip_pii(props)
    for key, value in (metrics or {}).items():
        if isinstance(value, bool) or not isinstance(value, int | float):
            raise TypeError(f"metric {key!r} must be a number")
        clean[key] = value
    session.add(
        UsageEvent(
            organization_id=ctx.org_id,
            user_id=ctx.user_id,
            event=event,
            entity_id=entity_id,
            props=clean,
        )
    )
    await session.flush()


async def record_ai_calls(
    session: AsyncSession,
    ctx: TenantContext,
    purpose: str,
    calls: list[LLMCall],
    entity_id: uuid.UUID | None = None,
) -> None:
    for call in calls:
        await record_event(
            session,
            ctx,
            "ai.call",
            entity_id,
            {"purpose": purpose, "model": call.model, "ok": call.ok},
            metrics={
                "input_tokens": call.input_tokens,
                "output_tokens": call.output_tokens,
                "ms": call.ms,
            },
        )
