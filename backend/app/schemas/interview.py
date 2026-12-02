"""Interview kit shapes."""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.models.enums import QuestionSource

Competency = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
QuestionText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=3, max_length=1000)
]


class QuestionRead(BaseModel):
    id: uuid.UUID
    competency: str
    question: str
    follow_ups: list[str]
    rationale: str | None
    source: QuestionSource
    edited: bool
    approved: bool
    approved_at: datetime | None
    position: int


class CompetencyGroupRead(BaseModel):
    competency: str
    questions: list[QuestionRead]


class InterviewKitRead(BaseModel):
    application_id: uuid.UUID
    candidate_summary: str | None
    prompt_version: str | None
    model_version: str | None
    generated_at: datetime | None
    approved_count: int
    total_count: int
    groups: list[CompetencyGroupRead]


class QuestionCreate(BaseModel):
    competency: Competency
    question: QuestionText
    follow_ups: list[QuestionText] = Field(default_factory=list, max_length=3)


class QuestionUpdate(BaseModel):
    competency: Competency | None = None
    question: QuestionText | None = None
    follow_ups: list[QuestionText] | None = Field(default=None, max_length=3)


class QuestionApprove(BaseModel):
    approved: bool = True
