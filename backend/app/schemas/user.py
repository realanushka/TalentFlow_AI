"""Response for GET /me."""

import uuid

from pydantic import BaseModel

from app.models.enums import Role


class MembershipSummary(BaseModel):
    organization_id: uuid.UUID
    organization_name: str
    organization_slug: str
    role: Role


class MeResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str | None
    memberships: list[MembershipSummary]
