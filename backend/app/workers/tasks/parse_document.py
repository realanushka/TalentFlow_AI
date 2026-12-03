"""parse_document: PDF → text → AI profile → candidate, then queue embeddings and matches.

1. download the PDF, extract and normalize its text (no AI)
2. AI extraction to a validated ParsedResume (cached by sha256 + prompt + model)
3. evidence check: values whose quote isn't in the text are flagged
4. save the profile on the candidate (recruiter corrections are never overwritten),
   merging into an existing candidate with the same email
5. queue embed_candidate (which then queues compute_match)

With no LLM configured, step 2-4 are skipped: the document still ends up "parsed" with
its text, and the profile says the AI step was skipped.
"""

import asyncio
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.extraction.evidence import verify_evidence
from app.ai.extraction.normalize import normalize_text
from app.ai.extraction.parse_resume import parse_resume, resume_prompt_id
from app.ai.extraction.pdf_text import NoTextLayer, UnreadablePdf, extract_text
from app.ai.llm.base import LLMError, LLMNotConfigured, LLMOutputInvalid
from app.ai.llm.factory import get_llm, llm_configured
from app.ai.llm.usage import track_llm_usage
from app.core.tenancy import TenantContext
from app.models.candidate import Candidate
from app.models.document import Document
from app.models.enums import DocumentStatus
from app.repositories.candidates import CandidateRepository
from app.repositories.documents import DocumentRepository
from app.schemas.ai.parsed_resume import ParsedResume
from app.services.candidates.dedupe import can_merge, merge_into
from app.services.candidates.profile import apply_extraction
from app.services.processing import refresh_candidate
from app.services.usage import record_ai_calls
from app.storage.factory import get_storage
from app.workers.tasks.base import PermanentTaskError, TaskSpec


async def _document(
    session: AsyncSession, ctx: TenantContext, payload: dict[str, Any]
) -> Document | None:
    return await DocumentRepository(session, ctx).get(uuid.UUID(payload["document_id"]))


async def on_start(session: AsyncSession, ctx: TenantContext, payload: dict[str, Any]) -> None:
    document = await _document(session, ctx, payload)
    if document is not None:
        document.status = DocumentStatus.PROCESSING
        document.error_code = None
        await session.flush()


async def _extract_text(document: Document) -> None:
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


async def _ai_parse(document: Document) -> tuple[ParsedResume, str, str, bool]:
    """Returns (parsed, prompt id, model version, cache_hit)."""
    try:
        llm = get_llm()
    except LLMNotConfigured as exc:
        raise PermanentTaskError(LLMNotConfigured.code) from exc
    prompt_id = resume_prompt_id()
    if (
        document.ai_result_json is not None
        and document.ai_prompt_version == prompt_id
        and document.ai_model_version == llm.model_version
    ):
        return (
            ParsedResume.model_validate(document.ai_result_json),
            prompt_id,
            llm.model_version,
            True,
        )
    try:
        parsed = await parse_resume(llm, document.extracted_text or "")
    except LLMOutputInvalid as exc:
        raise PermanentTaskError(LLMOutputInvalid.code) from exc
    except LLMError as exc:
        if not exc.retryable:
            raise PermanentTaskError(exc.code) from exc
        raise  # retried with backoff by the worker
    document.ai_result_json = parsed.model_dump(mode="json")
    document.ai_prompt_version = prompt_id
    document.ai_model_version = llm.model_version
    return parsed, prompt_id, llm.model_version, False


async def _resolve_candidate(
    session: AsyncSession, ctx: TenantContext, candidate: Candidate, email: str | None
) -> tuple[Candidate, bool]:
    """Returns (candidate to update, email_taken). Merges duplicates by email."""
    if not email:
        return candidate, False
    existing = await CandidateRepository(session, ctx).find_by_email(email)
    if existing is None or existing.id == candidate.id:
        return candidate, False
    if can_merge(candidate):
        await merge_into(session, ctx, candidate, existing)
        return existing, False
    return candidate, True


async def run(session: AsyncSession, ctx: TenantContext, payload: dict[str, Any]) -> None:
    document = await _document(session, ctx, payload)
    if document is None:
        return  # deleted while queued: nothing to do
    candidate = await CandidateRepository(session, ctx).get(document.candidate_id)
    if candidate is None:
        return

    await _extract_text(document)

    if llm_configured():
        with track_llm_usage() as calls:
            parsed, prompt_id, model_version, cache_hit = await _ai_parse(document)
        await record_ai_calls(session, ctx, "resume_parse", calls, document.id)
        profile, flagged = verify_evidence(parsed, document.extracted_text or "")
        email_item = profile["email"]
        email = None if email_item.get("flagged") else email_item.get("value")
        candidate, email_taken = await _resolve_candidate(session, ctx, candidate, email)
        meta = {
            "status": "parsed",
            "prompt_version": prompt_id,
            "model_version": model_version,
            "document_id": str(document.id),
            "flagged_count": flagged,
            "cache_hit": cache_hit,
            "email_conflict": email_taken,
            "parsed_at": datetime.now(UTC).isoformat(),
        }
        await apply_extraction(session, ctx, candidate, profile, meta, email_taken=email_taken)
    else:
        candidate.extraction_meta = {"status": "ai_off", "document_id": str(document.id)}

    document.status = DocumentStatus.PARSED
    document.error_code = None
    await session.flush()
    await refresh_candidate(session, ctx, candidate.id)


async def on_failure(
    session: AsyncSession, ctx: TenantContext, payload: dict[str, Any], code: str
) -> None:
    document = await _document(session, ctx, payload)
    if document is not None:
        document.status = DocumentStatus.FAILED
        document.error_code = code[:50]
        await session.flush()


TASK = TaskSpec(run=run, on_start=on_start, on_failure=on_failure)
