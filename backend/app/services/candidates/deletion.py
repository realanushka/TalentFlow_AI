"""Hard-delete a candidate: files in storage first, then every database row.

Order matters for privacy. Files are deleted first: if storage fails, the request fails
and nothing is deleted (try again later). If the database step then failed, the rows
would remain pointing at missing files, which a second delete cleans up. The reverse
order could leave resume files in the bucket with no record pointing at them.

Database rows go by ON DELETE CASCADE: documents, skills, applications (and their stage
history, notes, match results, interview kits and questions) and embeddings.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tenancy import TenantContext
from app.models.candidate import Candidate
from app.repositories.candidates import CandidateRepository
from app.repositories.documents import DocumentRepository
from app.services.audit.service import record
from app.services.candidates.service import get_candidate
from app.storage.base import StorageClient


async def delete_candidate(
    session: AsyncSession,
    ctx: TenantContext,
    storage: StorageClient,
    candidate_id: uuid.UUID,
    *,
    reason: str = "manual",
) -> None:
    candidate = await get_candidate(session, ctx, candidate_id)
    await _delete(session, ctx, storage, candidate, reason)


async def _delete(
    session: AsyncSession,
    ctx: TenantContext,
    storage: StorageClient,
    candidate: Candidate,
    reason: str,
) -> None:
    documents = await DocumentRepository(session, ctx).for_candidate(candidate.id)
    for doc in documents:
        await storage.delete(doc.storage_path)  # raises StorageError → nothing deleted
    candidate_id = candidate.id
    await CandidateRepository(session, ctx).delete(candidate)
    # Ids and counts only: the candidate's details are gone and must not live on here.
    await record(
        session,
        ctx,
        "candidate.deleted",
        "candidate",
        candidate_id,
        {"reason": reason, "documents": len(documents)},
    )


async def delete_candidates(
    session: AsyncSession,
    ctx: TenantContext,
    storage: StorageClient,
    candidates: list[Candidate],
    *,
    reason: str,
) -> int:
    for candidate in candidates:
        await _delete(session, ctx, storage, candidate, reason)
    return len(candidates)
