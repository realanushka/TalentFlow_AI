"""Vector embeddings for candidates and jobs (pgvector). One row per owner and chunk type."""

import uuid

from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, OrgOwned, Timestamps, UUIDPrimaryKey

# Must match settings.EMBEDDING_DIMENSIONS. Changing it needs a migration.
EMBEDDING_DIMENSIONS = 768


class _EmbeddingColumns:
    chunk_type: Mapped[str] = mapped_column(String(30), nullable=False, default="profile")
    # sha256 of the embedded text + model: unchanged text is never re-embedded.
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    model_version: Mapped[str] = mapped_column(String(100), nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIMENSIONS), nullable=False)


class CandidateEmbedding(UUIDPrimaryKey, Timestamps, OrgOwned, _EmbeddingColumns, Base):
    __tablename__ = "candidate_embeddings"
    __table_args__ = (UniqueConstraint("owner_id", "chunk_type"),)

    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False
    )


class JobEmbedding(UUIDPrimaryKey, Timestamps, OrgOwned, _EmbeddingColumns, Base):
    __tablename__ = "job_embeddings"
    __table_args__ = (UniqueConstraint("owner_id", "chunk_type"),)

    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
