"""Resume upload flow: validate → dedupe → store → create rows → queue text extraction."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import NotFound, TooManyRequests
from app.core.tenancy import TenantContext
from app.models.document import Document
from app.models.enums import DocumentStatus
from app.repositories.applications import ApplicationRepository
from app.repositories.candidates import CandidateRepository
from app.repositories.documents import DocumentRepository
from app.repositories.jobs import JobRepository
from app.repositories.processing_jobs import ProcessingJobRepository
from app.services.audit.service import record
from app.services.documents.validation import validate_pdf
from app.services.pipeline.service import create_application
from app.services.processing import PARSE_DOCUMENT
from app.storage.base import StorageClient
from app.storage.paths import resume_path


@dataclass
class UploadResult:
    document: Document
    application_id: uuid.UUID | None
    duplicate: bool


async def upload_resume(
    session: AsyncSession,
    ctx: TenantContext,
    storage: StorageClient,
    *,
    data: bytes,
    filename: str | None,
    job_id: uuid.UUID | None,
) -> UploadResult:
    pdf = validate_pdf(data, filename)  # raises before anything is stored

    if job_id is not None:
        job = await JobRepository(session, ctx).get(job_id)
        if job is None or job.archived_at is not None:
            raise NotFound("Job not found")

    documents = DocumentRepository(session, ctx)
    existing = await documents.find_by_sha256(pdf.sha256)
    if existing is not None:
        # Same file already in this organization: reuse it, don't store or process again.
        application_id = await _ensure_application(session, ctx, job_id, existing.candidate_id)
        return UploadResult(existing, application_id, duplicate=True)

    # Cost control: each new file costs one AI parse. Duplicates above don't count.
    queue = ProcessingJobRepository(session, ctx)
    midnight = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    if await queue.count_since(PARSE_DOCUMENT, midnight) >= settings.ORG_DAILY_PROCESSING_LIMIT:
        raise TooManyRequests(
            "Your organization reached today's resume processing limit. Try again tomorrow.",
            code="daily_limit_reached",
        )

    # Name and email arrive with AI parsing (duplicates by email are merged then).
    candidate = await CandidateRepository(session, ctx).add(created_by=ctx.user_id)
    document_id = uuid.uuid4()
    path = resume_path(ctx.org_id, candidate.id, document_id)
    document = await documents.add(
        id=document_id,
        candidate_id=candidate.id,
        storage_path=path,
        original_filename=pdf.filename,
        mime_type="application/pdf",
        size_bytes=pdf.size_bytes,
        page_count=pdf.page_count,
        sha256=pdf.sha256,
        status=DocumentStatus.UPLOADED,
        uploaded_by=ctx.user_id,
    )
    # Rows first, file second: if storage fails, the transaction rolls back and nothing is left.
    await storage.upload(path, pdf.data, "application/pdf")
    await queue.enqueue(PARSE_DOCUMENT, {"document_id": str(document.id)})
    await record(
        session,
        ctx,
        "document.uploaded",
        "document",
        document.id,
        {"size_bytes": pdf.size_bytes, "pages": pdf.page_count},
    )
    application_id = await _ensure_application(session, ctx, job_id, candidate.id)
    return UploadResult(document, application_id, duplicate=False)


async def _ensure_application(
    session: AsyncSession, ctx: TenantContext, job_id: uuid.UUID | None, candidate_id: uuid.UUID
) -> uuid.UUID | None:
    if job_id is None:
        return None
    existing = await ApplicationRepository(session, ctx).find(job_id, candidate_id)
    if existing:
        return existing.id
    return (await create_application(session, ctx, job_id, candidate_id)).id


async def get_document(
    session: AsyncSession, ctx: TenantContext, document_id: uuid.UUID
) -> Document:
    document = await DocumentRepository(session, ctx).get(document_id)
    if document is None:
        raise NotFound("Document not found")
    return document


async def signed_url(
    session: AsyncSession, ctx: TenantContext, storage: StorageClient, document_id: uuid.UUID
) -> str:
    """Only after a tenant-scoped lookup succeeds do we ask storage for a short-lived URL."""
    document = await get_document(session, ctx, document_id)
    url = await storage.signed_url(document.storage_path, settings.SIGNED_URL_TTL_SECONDS)
    await record(session, ctx, "document.accessed", "document", document.id)
    return url
