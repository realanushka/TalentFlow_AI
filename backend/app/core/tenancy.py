"""TenantContext: who is acting, in which organization, with which role."""

import uuid
from dataclasses import dataclass

from app.models.enums import Role


@dataclass(frozen=True)
class TenantContext:
    user_id: uuid.UUID
    org_id: uuid.UUID
    role: Role
