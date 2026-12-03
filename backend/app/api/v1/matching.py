"""AI match results per application."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import DbSession, require_permission
from app.api.rate_limit import limit_ai
from app.core.permissions import Permission
from app.core.tenancy import TenantContext
from app.models.match_result import MatchResult
from app.schemas.matching import MatchRead, MatchStatus
from app.services.matching import service as matching_service
from app.services.usage import record_event

router = APIRouter(tags=["matching"])

CanRead = Annotated[TenantContext, Depends(require_permission(Permission.CANDIDATES_READ))]
CanWrite = Annotated[TenantContext, Depends(require_permission(Permission.CANDIDATES_WRITE))]


def match_read(m: MatchResult) -> MatchRead:
    e = m.explanation_json or {}
    return MatchRead(
        id=m.id,
        application_id=m.application_id,
        score=m.score,
        band=m.band,  # type: ignore[arg-type]
        summary=e.get("summary", ""),
        components=e.get("components", []),
        matched_required=e.get("matched_required", []),
        missing_required=e.get("missing_required", []),
        matched_preferred=e.get("matched_preferred", []),
        missing_preferred=e.get("missing_preferred", []),
        experience=e.get("experience", {}),
        uncertain=e.get("uncertain", []),
        disclaimer=e.get("disclaimer", ""),
        scoring_version=m.scoring_version,
        model_version=m.model_version,
        prompt_version=m.prompt_version,
        created_at=m.created_at,
    )


@router.get("/applications/{application_id}/match", response_model=MatchStatus)
async def get_match(application_id: uuid.UUID, db: DbSession, ctx: CanRead) -> MatchStatus:
    match = await matching_service.current_match(db, ctx, application_id)
    if match:  # beta funnel: someone looked at an explanation (no content recorded)
        await record_event(db, ctx, "match.viewed", application_id, {"band": match.band})
    return MatchStatus(
        status="ready" if match else "pending", match=match_read(match) if match else None
    )


@router.post(
    "/applications/{application_id}/match",
    response_model=MatchStatus,
    dependencies=[Depends(limit_ai)],
)
async def refresh_match(application_id: uuid.UUID, db: DbSession, ctx: CanWrite) -> MatchStatus:
    """Recompute now from the current profile and job (scoring is local and fast)."""
    match = await matching_service.compute_match(db, ctx, application_id)
    return MatchStatus(status="ready", match=match_read(match))
