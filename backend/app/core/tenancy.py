"""TenantContext: who is acting, in which organization, with which role."""

import uuid
from dataclasses import dataclass

from app.models.enums import Role


@dataclass(frozen=True)
class TenantContext:
    # None when the background worker acts on its own (no signed-in user).
    user_id: uuid.UUID | None
    org_id: uuid.UUID
    role: Role


def system_context(org_id: uuid.UUID) -> TenantContext:
    """Context for background tasks. Repositories only use org_id; audit actor is None."""
    return TenantContext(user_id=None, org_id=org_id, role=Role.OWNER)
