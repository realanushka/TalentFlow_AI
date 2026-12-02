"""ParsedResume: the exact structure the LLM must return for a resume.

Rules the schema enforces (the prompt asks for the same):
- missing information is null, never invented;
- every value carries a verbatim `evidence` snippet from the resume;
- no other fields are accepted (extra="forbid"), so protected characteristics such as
  age, gender or nationality can't sneak in under a new key.
"""

from typing import Annotated, Literal

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Confidence = Literal["high", "medium", "low"]
Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]
Snippet = Annotated[str, StringConstraints(strip_whitespace=True, max_length=600)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EvidencedStr(Strict):
    value: Short | None = None
    evidence: Snippet | None = Field(
        default=None, description="Exact text copied from the resume that shows this value"
    )
    confidence: Confidence = "low"

    @field_validator("value", "evidence")
    @classmethod
    def blank_to_none(cls, v: str | None) -> str | None:
        return v or None


class EvidencedEmail(EvidencedStr):
    @field_validator("value")
    @classmethod
    def valid_email(cls, v: str | None) -> str | None:
        if not v:
            return None
        try:
            return validate_email(v, check_deliverability=False).normalized.lower()
        except EmailNotValidError as exc:
            raise ValueError("value is not a valid email address") from exc


class SkillItem(Strict):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    evidence: Snippet | None = None
    confidence: Confidence = "low"


class WorkItem(Strict):
    title: Short | None = None
    employer: Short | None = None
    start: Annotated[str, StringConstraints(max_length=20)] | None = Field(
        default=None, description="YYYY-MM or YYYY as written; null if absent"
    )
    end: Annotated[str, StringConstraints(max_length=20)] | None = Field(
        default=None, description="YYYY-MM, YYYY or 'present'; null if absent"
    )
    evidence: Snippet | None = None


class EducationItem(Strict):
    institution: Short | None = None
    degree: Short | None = None
    field_of_study: Short | None = None
    end_year: Annotated[str, StringConstraints(max_length=20)] | None = None
    evidence: Snippet | None = None


class ProjectItem(Strict):
    name: Short | None = None
    description: Annotated[str, StringConstraints(max_length=1000)] | None = None
    evidence: Snippet | None = None


class ExperienceEstimate(Strict):
    value: float | None = Field(default=None, ge=0, le=60)
    low: float | None = Field(default=None, ge=0, le=60)
    high: float | None = Field(default=None, ge=0, le=60)
    reasoning: Annotated[str, StringConstraints(max_length=500)] | None = None


class ParsedResume(Strict):
    full_name: EvidencedStr = Field(default_factory=EvidencedStr)
    email: EvidencedEmail = Field(default_factory=EvidencedEmail)
    phone: EvidencedStr = Field(default_factory=EvidencedStr)
    location: EvidencedStr = Field(default_factory=EvidencedStr)
    headline: EvidencedStr = Field(
        default_factory=EvidencedStr, description="Current or most recent job title"
    )
    skills: list[SkillItem] = Field(default_factory=list, max_length=100)
    work_history: list[WorkItem] = Field(default_factory=list, max_length=30)
    education: list[EducationItem] = Field(default_factory=list, max_length=15)
    projects: list[ProjectItem] = Field(default_factory=list, max_length=20)
    certifications: list[EvidencedStr] = Field(default_factory=list, max_length=30)
    total_experience_years: ExperienceEstimate = Field(default_factory=ExperienceEstimate)
