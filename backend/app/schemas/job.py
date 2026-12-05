"""Job request/response shapes."""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator, model_validator

from app.models.enums import EmploymentType, JobStatus

SkillName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
OptionalText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]


class JobCreate(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)]
    department: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = (
        None
    )
    location: OptionalText | None = None
    employment_type: EmploymentType | None = None
    experience_min: int | None = Field(default=None, ge=0, le=60)
    experience_max: int | None = Field(default=None, ge=0, le=60)
    description: str = Field(default="", max_length=20_000)
    required_skills: list[SkillName] = Field(default_factory=list, max_length=50)
    preferred_skills: list[SkillName] = Field(default_factory=list, max_length=50)

    @field_validator("department", "location")
    @classmethod
    def empty_to_none(cls, v: str | None) -> str | None:
        return v or None

    @model_validator(mode="after")
    def check_range(self) -> "JobCreate":
        if (
            self.experience_min is not None
            and self.experience_max is not None
            and self.experience_min > self.experience_max
        ):
            raise ValueError("minimum experience can't be more than maximum experience")
        return self


class JobUpdate(BaseModel):
    """Only the fields you send are changed."""

    title: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)]
        | None
    ) = None
    department: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = (
        None
    )
    location: OptionalText | None = None
    employment_type: EmploymentType | None = None
    experience_min: int | None = Field(default=None, ge=0, le=60)
    experience_max: int | None = Field(default=None, ge=0, le=60)
    description: str | None = Field(default=None, max_length=20_000)
    required_skills: list[SkillName] | None = Field(default=None, max_length=50)
    preferred_skills: list[SkillName] | None = Field(default=None, max_length=50)

    @field_validator("title")
    @classmethod
    def title_not_null(cls, v: str | None) -> str | None:
        if v is None:
            raise ValueError("title can't be empty")
        return v


class JobStatusUpdate(BaseModel):
    status: JobStatus


class JobListItem(BaseModel):
    id: uuid.UUID
    title: str
    department: str | None
    location: str | None
    employment_type: EmploymentType | None
    status: JobStatus
    archived_at: datetime | None
    applicant_count: int
    created_at: datetime


class JobRead(JobListItem):
    experience_min: int | None
    experience_max: int | None
    description: str
    required_skills: list[str]
    preferred_skills: list[str]
    updated_at: datetime


class CriteriaExtractRequest(BaseModel):
    """For a job that isn't saved yet (new-job form): send the text directly."""

    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)]
    description: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=30, max_length=20_000)
    ]


class SuggestedSkillOut(BaseModel):
    name: str
    evidence: str | None
    verified: bool


class CriteriaSuggestionRead(BaseModel):
    """AI suggestions only. Nothing is saved until the recruiter saves the job."""

    required_skills: list[SuggestedSkillOut]
    preferred_skills: list[SuggestedSkillOut]
    experience_min: int | None
    experience_max: int | None
    domain: str | None
    prompt_version: str
    model_version: str
