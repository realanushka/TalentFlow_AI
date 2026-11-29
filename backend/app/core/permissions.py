"""Role -> permission map (architecture §6.3)."""

from enum import StrEnum

from app.models.enums import Role


class Permission(StrEnum):
    ORG_MANAGE = "org:manage"              # rename org, billing, delete org
    MEMBERS_READ = "members:read"
    MEMBERS_MANAGE = "members:manage"      # invite / remove members, change roles
    JOBS_READ = "jobs:read"
    JOBS_WRITE = "jobs:write"
    CANDIDATES_READ = "candidates:read"
    CANDIDATES_WRITE = "candidates:write"  # upload resumes, edit profiles
    CANDIDATES_DELETE = "candidates:delete"
    PIPELINE_WRITE = "pipeline:write"      # move stages, reject, withdraw
    ANALYTICS_READ = "analytics:read"
    AUDIT_READ = "audit:read"


_VIEWER = {
    Permission.MEMBERS_READ,
    Permission.JOBS_READ,
    Permission.CANDIDATES_READ,
    Permission.ANALYTICS_READ,
}
_RECRUITER = _VIEWER | {
    Permission.JOBS_WRITE,
    Permission.CANDIDATES_WRITE,
    Permission.PIPELINE_WRITE,
}
_ADMIN = _RECRUITER | {
    Permission.MEMBERS_MANAGE,
    Permission.CANDIDATES_DELETE,
    Permission.AUDIT_READ,
}
_OWNER = _ADMIN | {Permission.ORG_MANAGE}

ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.OWNER: frozenset(_OWNER),
    Role.ADMIN: frozenset(_ADMIN),
    Role.RECRUITER: frozenset(_RECRUITER),
    Role.VIEWER: frozenset(_VIEWER),
}


def has_permission(role: Role, permission: Permission) -> bool:
    return permission in ROLE_PERMISSIONS[role]
