"""Runs the metric queries and packages each value with its definition and sample size."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tenancy import TenantContext
from app.models.enums import PipelineStage
from app.repositories.analytics import AnalyticsRepository
from app.services.analytics import metrics as m
from app.services.pipeline.transitions import BOARD_ORDER

CLOSED = {PipelineStage.HIRED, PipelineStage.REJECTED, PipelineStage.WITHDRAWN}
SECONDS_PER_DAY = 86_400


@dataclass
class MetricValue:
    key: str
    label: str
    unit: str
    definition: str
    value: float | None
    sample_size: int | None
    insufficient_data: bool


def _metric(d: m.MetricDef, value: float | None, sample: int | None = None) -> MetricValue:
    insufficient = d.needs_sample and (sample or 0) < m.MIN_SAMPLE_SIZE
    return MetricValue(
        d.key,
        d.label,
        d.unit,
        d.definition,
        None if insufficient or value is None else round(value, 1),
        sample,
        insufficient,
    )


@dataclass
class StageTime:
    stage: PipelineStage
    avg_days: float | None
    sample_size: int
    insufficient_data: bool


@dataclass
class Overview:
    metrics: list[MetricValue]
    by_stage: list[tuple[PipelineStage, int]]
    per_job: list[tuple[str, str, int]]
    time_in_stage: list[StageTime]
    time_in_stage_definition: str
    min_sample_size: int


async def overview(session: AsyncSession, ctx: TenantContext) -> Overview:
    repo = AnalyticsRepository(session, ctx)
    by_stage = await repo.applications_by_stage()
    events = await repo.stage_events()

    # Walk each application's history once.
    reached_interview = reached_offer_after = 0
    hire_days: list[float] = []
    stays: dict[PipelineStage, list[float]] = defaultdict(list)
    by_app: dict[object, list[tuple[PipelineStage, datetime]]] = defaultdict(list)
    for app_id, stage, when in events:
        by_app[app_id].append((stage, when))
    for history in by_app.values():
        stages = [s for s, _ in history]
        if PipelineStage.INTERVIEW in stages:
            reached_interview += 1
            later = stages[stages.index(PipelineStage.INTERVIEW) + 1 :]
            if PipelineStage.OFFER in later or PipelineStage.HIRED in later:
                reached_offer_after += 1
        for (stage, start), (_, end) in zip(history, history[1:], strict=False):
            stays[stage].append((end - start).total_seconds() / SECONDS_PER_DAY)
        if PipelineStage.HIRED in stages:
            hired_at = history[stages.index(PipelineStage.HIRED)][1]
            hire_days.append((hired_at - history[0][1]).total_seconds() / SECONDS_PER_DAY)

    total = sum(by_stage.values())
    metric_values = [
        _metric(m.OPEN_JOBS, await repo.open_jobs()),
        _metric(m.APPLICANTS, total),
        _metric(m.ACTIVE, sum(n for s, n in by_stage.items() if s not in CLOSED)),
        _metric(m.HIRES, by_stage.get(PipelineStage.HIRED, 0)),
        _metric(
            m.INTERVIEW_TO_OFFER,
            100 * reached_offer_after / reached_interview if reached_interview else None,
            reached_interview,
        ),
        _metric(
            m.AVG_TIME_TO_HIRE,
            sum(hire_days) / len(hire_days) if hire_days else None,
            len(hire_days),
        ),
    ]
    time_in_stage = []
    for stage in BOARD_ORDER:
        if stage in CLOSED:
            continue
        values = stays.get(stage, [])
        enough = len(values) >= m.MIN_SAMPLE_SIZE
        time_in_stage.append(
            StageTime(
                stage,
                round(sum(values) / len(values), 1) if enough else None,
                len(values),
                not enough,
            )
        )
    return Overview(
        metrics=metric_values,
        by_stage=[(s, by_stage.get(s, 0)) for s in BOARD_ORDER],
        per_job=[(str(i), t, n) for i, t, n in await repo.applications_per_job()],
        time_in_stage=time_in_stage,
        time_in_stage_definition=m.TIME_IN_STAGE,
        min_sample_size=m.MIN_SAMPLE_SIZE,
    )
