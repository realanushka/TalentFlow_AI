"""The background job queue (Postgres-backed; survives restarts and free-tier sleep)."""

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Index, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, OrgOwned, Timestamps, UUIDPrimaryKey
from app.models.enums import ProcessingStatus
from app.models.types import str_enum


class ProcessingJob(UUIDPrimaryKey, Timestamps, OrgOwned, Base):
    __tablename__ = "processing_jobs"
    __table_args__ = (Index("ix_processing_jobs_status_run_after", "status", "run_after"),)

    type: Mapped[str] = mapped_column(String(50), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default="{}", default=dict
    )
    status: Mapped[ProcessingStatus] = mapped_column(
        str_enum(ProcessingStatus, "processing_status"),
        nullable=False,
        default=ProcessingStatus.QUEUED,
    )
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    run_after: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Short error code/message only. Never resume text or personal data.
    last_error: Mapped[str | None] = mapped_column(String(1000))
