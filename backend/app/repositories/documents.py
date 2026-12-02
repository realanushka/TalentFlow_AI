"""Document queries (tenant-scoped)."""

import uuid

from app.models.document import Document
from app.repositories.base import TenantScopedRepository


class DocumentRepository(TenantScopedRepository[Document]):
    model = Document

    async def find_by_sha256(self, sha256: str) -> Document | None:
        stmt = self.scoped().where(Document.sha256 == sha256)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def for_candidate(self, candidate_id: uuid.UUID) -> list[Document]:
        return await self.list(
            Document.candidate_id == candidate_id, order_by=Document.created_at.desc()
        )

    async def latest_for_candidates(
        self, candidate_ids: list[uuid.UUID]
    ) -> dict[uuid.UUID, Document]:
        """One query for many candidates: newest document per candidate."""
        if not candidate_ids:
            return {}
        docs = await self.list(
            Document.candidate_id.in_(candidate_ids), order_by=Document.created_at.desc()
        )
        latest: dict[uuid.UUID, Document] = {}
        for doc in docs:
            latest.setdefault(doc.candidate_id, doc)
        return latest
