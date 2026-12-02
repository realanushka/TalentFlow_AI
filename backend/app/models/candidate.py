"""Candidates and their skills. Profile JSON is filled by AI parsing in Week 3."""

import uuid
from typing import Any

from sqlalchemy import ForeignKey, Index, String, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, OrgOwned, Timestamps, UUIDPrimaryKey
from app.models.enums import SkillSource
from app.models.types import str_enum


class Candidate(UUIDPrimaryKey, Timestamps, OrgOwned, Base):
    __tablename__ = "candidates"
    __table_args__ = (
        # One candidate per email per organization (case-insensitive).
        Index(
            "uq_candidates_org_email",
            "organization_id",
            func.lower(text("email")),
            unique=True,
            postgresql_where=text("email IS NOT NULL"),
        ),
    )

    full_name: Mapped[str | None] = mapped_column(String(200))
    email: Mapped[str | None] = mapped_column(String(320))
    phone: Mapped[str | None] = mapped_column(String(50))
    # AI-extracted profile (Week 3) and recruiter corrections (verified always wins).
    profile_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default="{}", default=dict
    )
    profile_verified_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default="{}", default=dict
    )
    extraction_meta: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default="{}", default=dict
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )


class CandidateSkill(UUIDPrimaryKey, Timestamps, OrgOwned, Base):
    __tablename__ = "candidate_skills"

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("candidates.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill: Mapped[str] = mapped_column(String(100), nullable=False)
    normalized_skill: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    source: Mapped[SkillSource] = mapped_column(
        str_enum(SkillSource, "skill_source"), nullable=False
    )
    evidence: Mapped[str | None] = mapped_column(Text)
