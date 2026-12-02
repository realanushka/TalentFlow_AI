"""Match result shapes."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

Band = Literal["strong", "moderate", "limited", "insufficient"]


class MatchComponent(BaseModel):
    key: str
    label: str
    score: float | None  # 0-1; None = could not be measured
    weight: float
    detail: dict[str, Any]


class SkillEvidence(BaseModel):
    skill: str
    via: str | None  # "profile" | "resume_text"
    candidate_skill: str | None
    evidence: str | None


class MatchRead(BaseModel):
    id: uuid.UUID
    application_id: uuid.UUID
    score: int
    band: Band
    summary: str
    components: list[MatchComponent]
    matched_required: list[SkillEvidence]
    missing_required: list[str]
    matched_preferred: list[SkillEvidence]
    missing_preferred: list[str]
    experience: dict[str, Any]
    uncertain: list[str]
    disclaimer: str
    scoring_version: str
    model_version: str | None
    prompt_version: str | None
    created_at: datetime


class MatchStatus(BaseModel):
    """`pending`: no result yet (it is computed in the background after uploads/changes)."""

    status: Literal["ready", "pending"]
    match: MatchRead | None
