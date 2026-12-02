"""Analytics shapes. Every metric carries its definition and sample size."""

from pydantic import BaseModel

from app.models.enums import PipelineStage


class MetricRead(BaseModel):
    key: str
    label: str
    unit: str
    definition: str
    value: float | None  # None when insufficient_data
    sample_size: int | None
    insufficient_data: bool


class StageCount(BaseModel):
    stage: PipelineStage
    count: int


class JobCount(BaseModel):
    job_id: str
    title: str
    count: int


class StageTimeRead(BaseModel):
    stage: PipelineStage
    avg_days: float | None
    sample_size: int
    insufficient_data: bool


class AnalyticsOverview(BaseModel):
    metrics: list[MetricRead]
    by_stage: list[StageCount]
    per_job: list[JobCount]
    time_in_stage: list[StageTimeRead]
    time_in_stage_definition: str
    min_sample_size: int
