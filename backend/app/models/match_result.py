"""Match results: a versioned, explainable score per application (history is kept)."""

import uuid
from typing import Any

from sqlalchemy import Boolean, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, OrgOwned, Timestamps, UUIDPrimaryKey


class MatchResult(UUIDPrimaryKey, Timestamps, OrgOwned, Base):
    __tablename__ = "match_results"
    __table_args__ = (Index("ix_match_results_app_current", "application_id", "is_current"),)

    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("applications.id", ondelete="CASCADE"), nullable=False
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False)  # 0-100
    band: Mapped[str] = mapped_column(String(20), nullable=False)
    components_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    explanation_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    scoring_version: Mapped[str] = mapped_column(String(50), nullable=False)
    model_version: Mapped[str | None] = mapped_column(String(100))
    prompt_version: Mapped[str | None] = mapped_column(String(100))
    is_current: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
