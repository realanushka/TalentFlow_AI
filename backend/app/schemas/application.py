"""Application, pipeline, note and notification shapes."""

import uuid
from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, StringConstraints

from app.models.enums import PipelineStage


class ApplicationCreate(BaseModel):
    job_id: uuid.UUID
    candidate_id: uuid.UUID


class ApplicationRead(BaseModel):
    id: uuid.UUID
    job_id: uuid.UUID
    job_title: str
    candidate_id: uuid.UUID
    candidate_name: str
    stage: PipelineStage
    stage_changed_at: datetime
    created_at: datetime
    match_score: int | None = None
    match_band: str | None = None


class StageChange(BaseModel):
    to_stage: PipelineStage
    # The stage you saw on screen. If it changed meanwhile, you get 409 instead of overwriting.
    expected_stage: PipelineStage
    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None


class StageHistoryItem(BaseModel):
    id: uuid.UUID
    from_stage: PipelineStage | None
    to_stage: PipelineStage
    actor_id: uuid.UUID | None
    actor_email: str | None
    reason: str | None
    created_at: datetime


class BoardCard(BaseModel):
    application_id: uuid.UUID
    candidate_id: uuid.UUID
    candidate_name: str
    job_id: uuid.UUID
    job_title: str
    stage: PipelineStage
    stage_changed_at: datetime
    match_score: int | None = None
    match_band: str | None = None


class BoardColumn(BaseModel):
    stage: PipelineStage
    count: int
    cards: list[BoardCard]


class Board(BaseModel):
    columns: list[BoardColumn]


NoteText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]


class NoteCreate(BaseModel):
    content: NoteText


class NoteRead(BaseModel):
    id: uuid.UUID
    application_id: uuid.UUID
    author_id: uuid.UUID | None
    author_email: str | None
    content: str
    created_at: datetime
    updated_at: datetime
    can_edit: bool


class NotificationRead(BaseModel):
    id: uuid.UUID
    type: str
    message: str
    payload: dict[str, Any]
    read_at: datetime | None
    created_at: datetime


class NotificationList(BaseModel):
    items: list[NotificationRead]
    unread_count: int
