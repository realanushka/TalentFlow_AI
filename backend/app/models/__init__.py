"""Import every model here so Alembic autogenerate can see it."""

from app.models.application import Application, Note, StageHistory
from app.models.audit_log import AuditLog
from app.models.base import Base
from app.models.candidate import Candidate, CandidateSkill
from app.models.document import Document
from app.models.job import Job, JobSkill
from app.models.notification import Notification
from app.models.organization import Invitation, Membership, Organization
from app.models.processing_job import ProcessingJob
from app.models.user import User

__all__ = [
    "Application",
    "AuditLog",
    "Base",
    "Candidate",
    "CandidateSkill",
    "Document",
    "Invitation",
    "Job",
    "JobSkill",
    "Membership",
    "Note",
    "Notification",
    "Organization",
    "ProcessingJob",
    "StageHistory",
    "User",
]
