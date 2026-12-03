"""Interview kit: AI-suggested questions (drafts) that recruiters edit and approve.

The prompt gets the job and the candidate's professional profile only: no name, email,
phone or location, so nothing personal can steer the questions.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.llm.factory import get_llm
from app.ai.llm.structured import structured_call
from app.ai.llm.usage import track_llm_usage
from app.ai.prompts.loader import load_prompt
from app.core.errors import NotFound
from app.core.tenancy import TenantContext
from app.models.enums import QuestionSource
from app.models.interview import InterviewKit, InterviewQuestion
from app.repositories.applications import ApplicationRepository, ApplicationRow
from app.repositories.candidates import CandidateRepository
from app.repositories.interviews import InterviewKitRepository, InterviewQuestionRepository
from app.repositories.matching import MatchRepository
from app.schemas.ai.interview_questions import InterviewQuestionSet
from app.services.ai_errors import ai_request
from app.services.audit.service import record
from app.services.candidates.profile import EffectiveProfile, effective_profile
from app.services.usage import record_ai_calls

PROMPT_NAME, PROMPT_VERSION = "interview_questions", "v1"


@dataclass
class Kit:
    kit: InterviewKit | None
    questions: list[InterviewQuestion]


async def _row(
    session: AsyncSession, ctx: TenantContext, application_id: uuid.UUID
) -> ApplicationRow:
    row = await ApplicationRepository(session, ctx).get_row(application_id)
    if row is None:
        raise NotFound("Application not found")
    return row


def profile_for_prompt(profile: EffectiveProfile) -> str:
    """Professional facts only: no name or contact details."""
    lines = []
    if profile.value("headline"):
        lines.append(f"Current title: {profile.value('headline')}")
    if profile.value("total_experience_years") is not None:
        lines.append(f"Experience: about {profile.value('total_experience_years')} years")
    skills = [s.name for s in profile.usable_skills()]
    lines.append("Skills: " + (", ".join(skills) if skills else "unknown"))
    for w in profile.work_history[:6]:
        if w.get("flagged"):
            continue
        role = " at ".join(p for p in (w.get("title"), w.get("employer")) if p)
        dates = " – ".join(d for d in (w.get("start"), w.get("end")) if d)
        lines.append(f"Role: {role}" + (f" ({dates})" if dates else ""))
    for p in profile.projects[:4]:
        if p.get("name") and not p.get("flagged"):
            lines.append(
                f"Project: {p['name']}" + (f" – {p['description']}" if p.get("description") else "")
            )
    for e in profile.education[:3]:
        if not e.get("flagged"):
            parts = [e.get("degree"), e.get("field_of_study"), e.get("institution")]
            text = ", ".join(p for p in parts if p)
            if text:
                lines.append(f"Education: {text}")
    return "\n".join(lines)


def _experience(job_min: int | None, job_max: int | None) -> str:
    if job_min is None and job_max is None:
        return "not specified"
    if job_min is not None and job_max is not None:
        return f"{job_min}–{job_max} years"
    return f"at least {job_min} years" if job_min is not None else f"up to {job_max} years"


async def generate(session: AsyncSession, ctx: TenantContext, application_id: uuid.UUID) -> Kit:
    row = await _row(session, ctx, application_id)
    job = row.job
    skills = await CandidateRepository(session, ctx).skills(row.candidate.id)
    profile = effective_profile(row.candidate, skills)
    match = await MatchRepository(session, ctx).current(application_id)
    match_summary: str = (match.explanation_json or {}).get("summary", "") if match else ""

    prompt = load_prompt(PROMPT_NAME, PROMPT_VERSION)
    with ai_request(), track_llm_usage() as calls:
        llm = get_llm()
        result = await structured_call(
            llm,
            system=prompt.system,
            prompt=prompt.render(
                job_title=job.title,
                required_skills=", ".join(s.skill for s in job.skills if s.is_required)
                or "none listed",
                preferred_skills=", ".join(s.skill for s in job.skills if not s.is_required)
                or "none listed",
                experience=_experience(job.experience_min, job.experience_max),
                job_description=job.description[:8000] or "(no description)",
                candidate_profile=profile_for_prompt(profile),
                match_summary=match_summary or "(no match computed yet)",
            ),
            schema=InterviewQuestionSet,
        )

    await record_ai_calls(session, ctx, "interview_questions", calls, application_id)
    kits = InterviewKitRepository(session, ctx)
    kit = await kits.for_application(application_id)
    if kit is None:
        kit = await kits.add(application_id=application_id)
    kit.candidate_summary = result.candidate_summary
    kit.prompt_version = prompt.id
    kit.model_version = llm.model_version
    kit.generated_by = ctx.user_id

    questions = InterviewQuestionRepository(session, ctx)
    await questions.delete_unapproved_ai(application_id)  # approved/edited ones are kept
    position = await questions.next_position(application_id)
    for group in result.competencies:
        for q in group.questions:
            await questions.add(
                application_id=application_id,
                competency=group.competency,
                question=q.question,
                follow_ups=list(q.follow_ups),
                rationale=q.rationale,
                source=QuestionSource.AI,
                edited=False,
                approved=False,
                position=position,
            )
            position += 1
    await session.flush()
    await record(
        session,
        ctx,
        "interview.questions_generated",
        "application",
        application_id,
        {"prompt": prompt.id},
    )
    return await get_kit(session, ctx, application_id)


async def get_kit(session: AsyncSession, ctx: TenantContext, application_id: uuid.UUID) -> Kit:
    await _row(session, ctx, application_id)
    return Kit(
        kit=await InterviewKitRepository(session, ctx).for_application(application_id),
        questions=await InterviewQuestionRepository(session, ctx).for_application(application_id),
    )


async def _question(
    session: AsyncSession, ctx: TenantContext, question_id: uuid.UUID
) -> InterviewQuestion:
    question = await InterviewQuestionRepository(session, ctx).get(question_id)
    if question is None:
        raise NotFound("Question not found")
    return question


async def add_question(
    session: AsyncSession, ctx: TenantContext, application_id: uuid.UUID, data: dict[str, Any]
) -> InterviewQuestion:
    await _row(session, ctx, application_id)
    repo = InterviewQuestionRepository(session, ctx)
    question = await repo.add(
        application_id=application_id,
        competency=data["competency"],
        question=data["question"],
        follow_ups=data.get("follow_ups") or [],
        rationale=None,
        source=QuestionSource.HUMAN,
        edited=False,
        approved=True,  # written by the recruiter: approved by definition
        approved_by=ctx.user_id,
        approved_at=datetime.now(UTC),
        position=await repo.next_position(application_id),
    )
    await record(session, ctx, "interview.question_added", "application", application_id)
    return question


async def update_question(
    session: AsyncSession, ctx: TenantContext, question_id: uuid.UUID, changes: dict[str, Any]
) -> InterviewQuestion:
    question = await _question(session, ctx, question_id)
    for field in ("competency", "question", "follow_ups"):
        if field in changes and changes[field] is not None:
            setattr(question, field, changes[field])
    if question.source == QuestionSource.AI:
        question.edited = True
    # An edited question needs a fresh approval.
    question.approved, question.approved_by, question.approved_at = False, None, None
    await session.flush()
    await record(session, ctx, "interview.question_edited", "application", question.application_id)
    return question


async def set_approved(
    session: AsyncSession, ctx: TenantContext, question_id: uuid.UUID, approved: bool
) -> InterviewQuestion:
    question = await _question(session, ctx, question_id)
    question.approved = approved
    question.approved_by = ctx.user_id if approved else None
    question.approved_at = datetime.now(UTC) if approved else None
    await session.flush()
    await record(
        session,
        ctx,
        "interview.question_approved" if approved else "interview.question_unapproved",
        "application",
        question.application_id,
    )
    return question


async def delete_question(
    session: AsyncSession, ctx: TenantContext, question_id: uuid.UUID
) -> None:
    question = await _question(session, ctx, question_id)
    await InterviewQuestionRepository(session, ctx).delete(question)
    await record(session, ctx, "interview.question_deleted", "application", question.application_id)
