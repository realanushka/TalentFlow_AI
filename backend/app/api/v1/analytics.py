"""Dashboard metrics."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import DbSession, require_permission
from app.core.permissions import Permission
from app.core.tenancy import TenantContext
from app.schemas.analytics import (
    AnalyticsOverview,
    JobCount,
    MetricRead,
    StageCount,
    StageTimeRead,
)
from app.services.analytics import service as analytics_service

router = APIRouter(prefix="/analytics", tags=["analytics"])

CanRead = Annotated[TenantContext, Depends(require_permission(Permission.ANALYTICS_READ))]


@router.get("/overview", response_model=AnalyticsOverview)
async def overview(db: DbSession, ctx: CanRead) -> AnalyticsOverview:
    o = await analytics_service.overview(db, ctx)
    return AnalyticsOverview(
        metrics=[MetricRead(**vars(v)) for v in o.metrics],
        by_stage=[StageCount(stage=s, count=n) for s, n in o.by_stage],
        per_job=[JobCount(job_id=i, title=t, count=n) for i, t, n in o.per_job],
        time_in_stage=[StageTimeRead(**vars(t)) for t in o.time_in_stage],
        time_in_stage_definition=o.time_in_stage_definition,
        min_sample_size=o.min_sample_size,
    )
