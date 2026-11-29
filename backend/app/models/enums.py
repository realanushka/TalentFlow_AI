"""Shared enums. Stored as VARCHAR + CHECK constraint (easy to extend in migrations)."""

from enum import StrEnum


class Role(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    RECRUITER = "recruiter"
    VIEWER = "viewer"
