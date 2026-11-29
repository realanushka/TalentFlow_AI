"""Users are global (not organization-owned). The id equals the Supabase auth user id."""

import uuid

from sqlalchemy import String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Timestamps


class User(Timestamps, Base):
    __tablename__ = "users"

    # Same value as the `sub` claim in the Supabase JWT, so no default.
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(200))
