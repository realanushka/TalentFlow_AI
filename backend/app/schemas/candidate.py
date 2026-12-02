"""Candidate and document request/response shapes."""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, EmailStr, StringConstraints, field_validator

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


class CandidateUpdate(BaseModel):
    """Contact details. Week 3 adds corrections to AI-extracted fields."""

    full_name: Name | None = None
    email: EmailStr | None = None
    phone: Phone | None = None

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
