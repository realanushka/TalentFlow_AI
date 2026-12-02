"""parse_document, stage 1 (Week 2): download the PDF, extract and normalize its text.

Week 3 extends this task with AI parsing (ParsedResume) and evidence checks.
"""

import asyncio
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.extraction.normalize import normalize_text
from app.ai.extraction.pdf_text import NoTextLayer, UnreadablePdf, extract_text
from app.core.tenancy import TenantContext
from app.models.enums import DocumentStatus
from app.repositories.documents import DocumentRepository
from app.storage.factory import get_storage
from app.workers.tasks.base import PermanentTaskError, TaskSpec


async def _document(session: AsyncSession, ctx: TenantContext, payload: dict[str, Any]):  # type: ignore[no-untyped-def]
    return await DocumentRepository(session, ctx).get(uuid.UUID(payload["document_id"]))


async def on_start(session: AsyncSession, ctx: TenantContext, payload: dict[str, Any]) -> None:
    document = await _document(session, ctx, payload)
    if document is not None:
        document.status = DocumentStatus.PROCESSING
        document.error_code = None
        await session.flush()


async def run(session: AsyncSession, ctx: TenantContext, payload: dict[str, Any]) -> None:
    document = await _document(session, ctx, payload)
    if document is None:
        return  # deleted while queued: nothing to do

    data = await get_storage().download(document.storage_path)
    try:
        # CPU-bound parsing runs in a thread so the API stays responsive.
        result = await asyncio.to_thread(extract_text, data)
    except NoTextLayer as exc:
        raise PermanentTaskError(NoTextLayer.code) from exc
    except UnreadablePdf as exc:
        raise PermanentTaskError(UnreadablePdf.code) from exc

    document.extracted_text = normalize_text(result.text)
    document.page_count = result.page_count
    document.parser_version = result.method
    document.status = DocumentStatus.PARSED
    document.error_code = None
    await session.flush()


async def on_failure(
    session: AsyncSession, ctx: TenantContext, payload: dict[str, Any], code: str
) -> None:
    document = await _document(session, ctx, payload)
    if document is not None:
        document.status = DocumentStatus.FAILED
        document.error_code = code[:50]
        await session.flush()


TASK = TaskSpec(run=run, on_start=on_start, on_failure=on_failure)
