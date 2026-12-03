"""Beta instrumentation: tester feedback and privacy-respecting usage events."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, OrgOwned, UUIDPrimaryKey
from app.models.enums import FeedbackCategory
from app.models.types import str_enum


class Feedback(UUIDPrimaryKey, OrgOwned, Base):
    """What a tester typed into the in-app feedback form."""

    __tablename__ = "feedback"
    __table_args__ = (Index("ix_feedback_org_created", "organization_id", "created_at"),)

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    category: Mapped[FeedbackCategory] = mapped_column(
        str_enum(FeedbackCategory, "feedback_category"), nullable=False
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    page: Mapped[str | None] = mapped_column(String(200))  # route template, e.g. /jobs/[jobId]
    rating: Mapped[int | None] = mapped_column(Integer)  # optional 1-5
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class UsageEvent(UUIDPrimaryKey, OrgOwned, Base):
    """One product event, for the beta funnel and AI cost/latency. Never personal data:
    `props` holds ids, counts, model names and timings only."""

    __tablename__ = "usage_events"
    __table_args__ = (
        Index("ix_usage_events_org_event_created", "organization_id", "event", "created_at"),
    )

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    event: Mapped[str] = mapped_column(String(50), nullable=False)  # e.g. "match.viewed"
    entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    props: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
