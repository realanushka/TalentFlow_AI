import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import DbSession, require_permission
from app.core.permissions import Permission
from app.core.tenancy import TenantContext
from app.models.document import Document
from app.models.enums import PipelineStage
from app.repositories.candidates import CandidateRepository
from app.schemas.candidate import (
    CandidateApplication,
    CandidateCreate,
    CandidateListItem,
    CandidateRead,
    CandidateUpdate,
    DocumentSummary,
)
from app.services.candidates import service as candidate_service
from app.services.candidates.service import display_name

router = APIRouter(prefix="/candidates", tags=["candidates"])

CanRead = Annotated[TenantContext, Depends(require_permission(Permission.CANDIDATES_READ))]
CanWrite = Annotated[TenantContext, Depends(require_permission(Permission.CANDIDATES_WRITE))]


def document_summary(doc: Document) -> DocumentSummary:
    return DocumentSummary(
        id=doc.id,
        original_filename=doc.original_filename,
        status=doc.status,
        error_code=doc.error_code,
        page_count=doc.page_count,
        size_bytes=doc.size_bytes,
        created_at=doc.created_at,
    )


async def _read(db: DbSession, ctx: TenantContext, candidate_id: uuid.UUID) -> CandidateRead:
    detail = await candidate_service.get_detail(db, ctx, candidate_id)
    c = detail.candidate
    return CandidateRead(
        id=c.id,
        display_name=display_name(c, detail.documents[0] if detail.documents else None),
        full_name=c.full_name,
        email=c.email,
        phone=c.phone,
        created_at=c.created_at,
        updated_at=c.updated_at,
        skills=[s.skill for s in detail.skills],
        documents=[document_summary(d) for d in detail.documents],
        applications=[
            CandidateApplication(
                application_id=r.application.id,
                job_id=r.job.id,
                job_title=r.job.title,
                stage=r.application.stage,
                stage_changed_at=r.application.stage_changed_at,
            )
            for r in detail.applications
        ],
        extracted_text=detail.extracted_text,
    )


@router.get("", response_model=list[CandidateListItem])
async def list_candidates(
    db: DbSession,
    ctx: CanRead,
    q: Annotated[
        str | None, Query(max_length=100, description="Name, email, skill or file name")
    ] = None,
    job_id: uuid.UUID | None = None,
    stage: PipelineStage | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[CandidateListItem]:
    rows = await CandidateRepository(db, ctx).search(
        q=q, job_id=job_id, stage=stage, limit=limit, offset=offset
    )
    return [
        CandidateListItem(
            id=r.candidate.id,
            display_name=display_name(r.candidate, r.latest_document),
            full_name=r.candidate.full_name,
            email=r.candidate.email,
            created_at=r.candidate.created_at,
            latest_document=document_summary(r.latest_document) if r.latest_document else None,
            application_count=r.application_count,
        )
        for r in rows
    ]


@router.post("", response_model=CandidateRead, status_code=status.HTTP_201_CREATED)
async def create_candidate(body: CandidateCreate, db: DbSession, ctx: CanWrite) -> CandidateRead:
    candidate = await candidate_service.create_candidate(
        db, ctx, full_name=body.full_name, email=body.email, phone=body.phone
    )
    return await _read(db, ctx, candidate.id)


@router.get("/{candidate_id}", response_model=CandidateRead)
async def get_candidate(candidate_id: uuid.UUID, db: DbSession, ctx: CanRead) -> CandidateRead:
    return await _read(db, ctx, candidate_id)


@router.patch("/{candidate_id}", response_model=CandidateRead)
async def update_candidate(
    candidate_id: uuid.UUID, body: CandidateUpdate, db: DbSession, ctx: CanWrite
) -> CandidateRead:
    changes = body.model_dump(exclude_unset=True)
    if changes:
        await candidate_service.update_candidate(db, ctx, candidate_id, changes)
    return await _read(db, ctx, candidate_id)
