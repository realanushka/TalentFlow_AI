"""Merge a freshly uploaded candidate into an existing one with the same email.

An upload creates a placeholder candidate before the AI has read the name and email.
If the parsed email belongs to someone already in this organization, the new resume is
moved onto that person instead of leaving two records for one human.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tenancy import TenantContext
from app.models.application import Application
from app.models.candidate import Candidate
from app.models.document import Document
from app.services.audit.service import record


def can_merge(candidate: Candidate) -> bool:
    """Only untouched upload placeholders are merged; never anything a recruiter edited."""
    return not candidate.profile_verified_json and not candidate.email


async def merge_into(
    session: AsyncSession, ctx: TenantContext, source: Candidate, target: Candidate
) -> None:
    org = ctx.org_id
    documents = (
        await session.execute(
            select(Document).where(
                Document.organization_id == org, Document.candidate_id == source.id
            )
        )
    ).scalars()
    for doc in documents:
        doc.candidate_id = target.id

    target_jobs = set(
        (
            await session.execute(
                select(Application.job_id).where(
                    Application.organization_id == org, Application.candidate_id == target.id
                )
            )
        ).scalars()
    )
    applications = (
        await session.execute(
            select(Application).where(
                Application.organization_id == org, Application.candidate_id == source.id
            )
        )
    ).scalars()
    for app in applications:
        if app.job_id in target_jobs:
            await session.delete(app)  # already applied to this job: keep the original
        else:
            app.candidate_id = target.id
    await session.flush()
    await session.delete(source)
    await session.flush()
    await record(
        session, ctx, "candidate.merged", "candidate", target.id, {"merged_from": str(source.id)}
    )
