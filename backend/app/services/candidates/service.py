"""Candidate profiles."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import Conflict, NotFound
from app.core.tenancy import TenantContext
from app.models.candidate import Candidate, CandidateSkill
from app.models.document import Document
from app.models.enums import DocumentStatus
from app.repositories.applications import ApplicationRepository, ApplicationRow
from app.repositories.candidates import CandidateRepository
from app.repositories.documents import DocumentRepository
from app.services.audit.service import record
from app.services.candidates.profile import apply_corrections
from app.services.processing import refresh_candidate


def display_name(candidate: Candidate, latest_document: Document | None = None) -> str:
    """Name to show before AI parsing (Week 3) has filled in the real name."""
    if candidate.full_name:
        return candidate.full_name
    if latest_document:
        return latest_document.original_filename.removesuffix(".pdf").removesuffix(".PDF")
    return "Unnamed candidate"


@dataclass
class CandidateDetail:
    candidate: Candidate
    documents: list[Document]
    applications: list[ApplicationRow]
    skills: list[CandidateSkill]

    @property
    def extracted_text(self) -> str | None:
        for doc in self.documents:  # newest first
            if doc.status == DocumentStatus.PARSED and doc.extracted_text:
                return doc.extracted_text
        return None


async def get_candidate(
    session: AsyncSession, ctx: TenantContext, candidate_id: uuid.UUID
) -> Candidate:
    candidate = await CandidateRepository(session, ctx).get(candidate_id)
    if candidate is None:
        raise NotFound("Candidate not found")
    return candidate


async def get_detail(
    session: AsyncSession, ctx: TenantContext, candidate_id: uuid.UUID
) -> CandidateDetail:
    candidate = await get_candidate(session, ctx, candidate_id)
    return CandidateDetail(
        candidate=candidate,
        documents=await DocumentRepository(session, ctx).for_candidate(candidate_id),
        applications=await ApplicationRepository(session, ctx).search(candidate_id=candidate_id),
        skills=await CandidateRepository(session, ctx).skills(candidate_id),
    )


async def _ensure_email_free(
    repo: CandidateRepository, email: str | None, exclude_id: uuid.UUID | None = None
) -> None:
    if not email:
        return
    existing = await repo.find_by_email(email)
    if existing and existing.id != exclude_id:
        raise Conflict("A candidate with this email already exists", code="candidate_exists")


async def create_candidate(
    session: AsyncSession,
    ctx: TenantContext,
    *,
    full_name: str,
    email: str | None,
    phone: str | None,
) -> Candidate:
    repo = CandidateRepository(session, ctx)
    await _ensure_email_free(repo, email)
    # Typed by a recruiter, so these count as verified values (AI never overwrites them).
    stamp = {"updated_by": str(ctx.user_id) if ctx.user_id else None}
    verified = {
        name: {"value": value, **stamp}
        for name, value in (("full_name", full_name), ("email", email), ("phone", phone))
        if value
    }
    candidate = await repo.add(
        full_name=full_name,
        email=email,
        phone=phone,
        created_by=ctx.user_id,
        profile_verified_json=verified,
    )
    await record(session, ctx, "candidate.created", "candidate", candidate.id, {"source": "manual"})
    return candidate


async def update_candidate(
    session: AsyncSession,
    ctx: TenantContext,
    candidate_id: uuid.UUID,
    corrections: dict[str, Any],
    reset: Sequence[str] | None = None,
) -> Candidate:
    """Recruiter corrections. They go to profile_verified_json and always win over the
    AI-extracted values. `reset` drops a correction so the extracted value shows again."""
    repo = CandidateRepository(session, ctx)
    candidate = await get_candidate(session, ctx, candidate_id)
    if "email" in corrections:
        await _ensure_email_free(repo, corrections["email"], exclude_id=candidate.id)
    changed = await apply_corrections(session, ctx, candidate, corrections, list(reset or []))
    if "email" in (reset or []) and candidate.email:
        existing = await repo.find_by_email(candidate.email)
        if existing and existing.id != candidate.id:
            candidate.email = None  # extracted email belongs to someone else here
            await session.flush()
    if not changed:
        return candidate
    # Field names only, never the values (they are personal data).
    await record(
        session,
        ctx,
        "candidate.updated",
        "candidate",
        candidate.id,
        {"fields": ",".join(sorted(set(changed)))},
    )
    await refresh_candidate(session, ctx, candidate.id)  # re-embed and re-score
    return candidate
