"""Candidate and document request/response shapes."""

import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, EmailStr, Field, StringConstraints, field_validator

from app.models.enums import DocumentStatus, PipelineStage

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Phone = Annotated[str, StringConstraints(strip_whitespace=True, max_length=50)]


class CandidateCreate(BaseModel):
    full_name: Name
    email: EmailStr | None = None
    phone: Phone | None = None

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str | None) -> str | None:
        return v.lower() if v else None


ShortText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
SkillName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
CorrectableField = Literal[
    "full_name", "email", "phone", "location", "headline", "total_experience_years", "skills"
]


class CandidateUpdate(BaseModel):
    """Recruiter corrections. Only the fields you send change; they are stored as verified
    values that always win over AI-extracted ones. `reset` removes a correction so the
    extracted value is shown again."""

    full_name: Name | None = None
    email: EmailStr | None = None
    phone: Phone | None = None
    location: ShortText | None = None
    headline: ShortText | None = None
    total_experience_years: float | None = Field(default=None, ge=0, le=60)
    skills: list[SkillName] | None = Field(default=None, max_length=100)
    reset: list[CorrectableField] = Field(default_factory=list)

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str | None) -> str | None:
        return v.lower() if v else None


class DocumentSummary(BaseModel):
    id: uuid.UUID
    original_filename: str
    status: DocumentStatus
    error_code: str | None
    page_count: int | None
    size_bytes: int
    created_at: datetime


class CandidateListItem(BaseModel):
    id: uuid.UUID
    display_name: str
    full_name: str | None
    email: str | None
    created_at: datetime
    latest_document: DocumentSummary | None
    application_count: int


class CandidateApplication(BaseModel):
    application_id: uuid.UUID
    job_id: uuid.UUID
    job_title: str
    stage: PipelineStage
    stage_changed_at: datetime


class ProfileField(BaseModel):
    value: str | float | None
    source: Literal["extracted", "recruiter"] | None
    evidence: str | None
    confidence: str | None
    flagged: bool


class ProfileSkill(BaseModel):
    name: str
    source: str
    evidence: str | None
    confidence: str | None
    flagged: bool


class ExtractionInfo(BaseModel):
    status: str | None  # "parsed" | "ai_off" | None (not processed yet)
    prompt_version: str | None
    model_version: str | None
    flagged_count: int
    parsed_at: str | None
    email_conflict: bool


class CandidateProfile(BaseModel):
    full_name: ProfileField
    email: ProfileField
    phone: ProfileField
    location: ProfileField
    headline: ProfileField
    total_experience_years: ProfileField
    experience_reasoning: str | None
    skills: list[ProfileSkill]
    skills_source: str | None
    work_history: list[dict[str, Any]]
    education: list[dict[str, Any]]
    projects: list[dict[str, Any]]
    certifications: list[dict[str, Any]]
    extraction: ExtractionInfo


class CandidateRead(BaseModel):
    id: uuid.UUID
    display_name: str
    full_name: str | None
    email: str | None
    phone: str | None
    created_at: datetime
    updated_at: datetime
    skills: list[str]
    documents: list[DocumentSummary]
    applications: list[CandidateApplication]
    extracted_text: str | None
    profile: CandidateProfile


class DocumentUploadResponse(BaseModel):
    document_id: uuid.UUID
    candidate_id: uuid.UUID
    application_id: uuid.UUID | None
    status: DocumentStatus
    duplicate: bool


class DocumentStatusRead(BaseModel):
    id: uuid.UUID
    status: DocumentStatus
    error_code: str | None
    page_count: int | None
    updated_at: datetime


class SignedUrlResponse(BaseModel):
    url: str
    expires_in: int
