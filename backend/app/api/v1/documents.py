import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile, status

from app.api.deps import DbSession, require_permission
from app.api.rate_limit import limit_uploads
from app.core.config import settings
from app.core.permissions import Permission
from app.core.tenancy import TenantContext
from app.schemas.candidate import DocumentStatusRead, DocumentUploadResponse, SignedUrlResponse
from app.services.documents import service as document_service
from app.services.documents.validation import FileTooLarge
from app.storage.base import StorageClient
from app.storage.factory import get_storage

router = APIRouter(prefix="/documents", tags=["documents"])

CanRead = Annotated[TenantContext, Depends(require_permission(Permission.CANDIDATES_READ))]
CanWrite = Annotated[TenantContext, Depends(require_permission(Permission.CANDIDATES_WRITE))]
Storage = Annotated[StorageClient, Depends(get_storage)]


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(limit_uploads)],
)
async def upload_resume(
    db: DbSession,
    ctx: CanWrite,
    storage: Storage,
    file: Annotated[UploadFile, File(description="Resume PDF")],
    job_id: Annotated[uuid.UUID | None, Form(description="Optional: apply to this job")] = None,
) -> DocumentUploadResponse:
    """Accepted for processing (202). Poll `GET /documents/{id}/status` for progress."""
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    data = await file.read(max_bytes + 1)  # never read more than the limit into memory
    if len(data) > max_bytes:
        raise FileTooLarge(f"Maximum size is {settings.MAX_UPLOAD_MB} MB")
    result = await document_service.upload_resume(
        db, ctx, storage, data=data, filename=file.filename, job_id=job_id
    )
    return DocumentUploadResponse(
        document_id=result.document.id,
        candidate_id=result.document.candidate_id,
        application_id=result.application_id,
        status=result.document.status,
        duplicate=result.duplicate,
    )


@router.get("/{document_id}/status", response_model=DocumentStatusRead)
async def document_status(
    document_id: uuid.UUID, db: DbSession, ctx: CanRead
) -> DocumentStatusRead:
    doc = await document_service.get_document(db, ctx, document_id)
    return DocumentStatusRead(
        id=doc.id,
        status=doc.status,
        error_code=doc.error_code,
        page_count=doc.page_count,
        updated_at=doc.updated_at,
    )


@router.get("/{document_id}/url", response_model=SignedUrlResponse)
async def document_url(
    document_id: uuid.UUID, db: DbSession, ctx: CanRead, storage: Storage
) -> SignedUrlResponse:
    """A short-lived link to view the PDF. Every request is recorded in the audit log."""
    url = await document_service.signed_url(db, ctx, storage, document_id)
    return SignedUrlResponse(url=url, expires_in=settings.SIGNED_URL_TTL_SECONDS)
