"""Import every model here so Alembic autogenerate can see it."""

from app.models.application import Application, Note, StageHistory
from app.models.audit_log import AuditLog
from app.models.base import Base
from app.models.beta import Feedback, UsageEvent
from app.models.candidate import Candidate, CandidateSkill
from app.models.document import Document
from app.models.embedding import CandidateEmbedding, JobEmbedding
from app.models.interview import InterviewKit, InterviewQuestion
from app.models.job import Job, JobSkill
from app.models.match_result import MatchResult
from app.models.notification import Notification
from app.models.organization import Invitation, Membership, Organization
from app.models.processing_job import ProcessingJob
from app.models.user import User

__all__ = [
    "Application",
    "AuditLog",
    "Base",
    "Candidate",
    "CandidateEmbedding",
    "CandidateSkill",
    "Document",
    "Feedback",
    "Invitation",
    "InterviewKit",
    "InterviewQuestion",
    "Job",
    "JobEmbedding",
    "JobSkill",
    "MatchResult",
    "Membership",
    "Note",
    "Notification",
    "Organization",
    "ProcessingJob",
    "StageHistory",
    "UsageEvent",
    "User",
]
