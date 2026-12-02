"""Interview kits: AI-suggested questions that recruiters edit and approve."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import DbSession, require_permission
from app.api.rate_limit import limit_ai
from app.core.permissions import Permission
from app.core.tenancy import TenantContext
from app.models.interview import InterviewQuestion
from app.schemas.interview import (
    CompetencyGroupRead,
    InterviewKitRead,
    QuestionApprove,
    QuestionCreate,
    QuestionRead,
    QuestionUpdate,
)
from app.services.interviews import service as interview_service

router = APIRouter(tags=["interviews"])

CanRead = Annotated[TenantContext, Depends(require_permission(Permission.CANDIDATES_READ))]
CanWrite = Annotated[TenantContext, Depends(require_permission(Permission.CANDIDATES_WRITE))]


def _question(q: InterviewQuestion) -> QuestionRead:
    return QuestionRead(
        id=q.id,
        competency=q.competency,
        question=q.question,
        follow_ups=list(q.follow_ups or []),
        rationale=q.rationale,
        source=q.source,
        edited=q.edited,
        approved=q.approved,
        approved_at=q.approved_at,
        position=q.position,
    )


def _kit(application_id: uuid.UUID, kit: interview_service.Kit) -> InterviewKitRead:
    groups: dict[str, list[QuestionRead]] = {}
    for q in kit.questions:  # ordered by position: groups keep the AI's order
        groups.setdefault(q.competency, []).append(_question(q))
    return InterviewKitRead(
        application_id=application_id,
        candidate_summary=kit.kit.candidate_summary if kit.kit else None,
        prompt_version=kit.kit.prompt_version if kit.kit else None,
        model_version=kit.kit.model_version if kit.kit else None,
        generated_at=kit.kit.updated_at if kit.kit else None,
        approved_count=sum(q.approved for q in kit.questions),
        total_count=len(kit.questions),
        groups=[CompetencyGroupRead(competency=c, questions=qs) for c, qs in groups.items()],
    )


@router.get("/applications/{application_id}/interview-questions", response_model=InterviewKitRead)
async def get_kit(application_id: uuid.UUID, db: DbSession, ctx: CanRead) -> InterviewKitRead:
    return _kit(application_id, await interview_service.get_kit(db, ctx, application_id))


@router.post(
    "/applications/{application_id}/interview-questions",
    response_model=InterviewKitRead,
    dependencies=[Depends(limit_ai)],
)
async def generate_questions(
    application_id: uuid.UUID, db: DbSession, ctx: CanWrite
) -> InterviewKitRead:
    """AI suggestions (drafts). Replaces earlier unapproved, unedited AI drafts only."""
    return _kit(application_id, await interview_service.generate(db, ctx, application_id))


@router.post(
    "/applications/{application_id}/interview-questions/custom",
    response_model=QuestionRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_question(
    application_id: uuid.UUID, body: QuestionCreate, db: DbSession, ctx: CanWrite
) -> QuestionRead:
    return _question(
        await interview_service.add_question(db, ctx, application_id, body.model_dump())
    )


@router.patch("/interview-questions/{question_id}", response_model=QuestionRead)
async def update_question(
    question_id: uuid.UUID, body: QuestionUpdate, db: DbSession, ctx: CanWrite
) -> QuestionRead:
    """Edits clear the approval: an edited question must be approved again."""
    changes = body.model_dump(exclude_unset=True)
    return _question(await interview_service.update_question(db, ctx, question_id, changes))


@router.post("/interview-questions/{question_id}/approve", response_model=QuestionRead)
async def approve_question(
    question_id: uuid.UUID, body: QuestionApprove, db: DbSession, ctx: CanWrite
) -> QuestionRead:
    return _question(await interview_service.set_approved(db, ctx, question_id, body.approved))


@router.delete("/interview-questions/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_question(question_id: uuid.UUID, db: DbSession, ctx: CanWrite) -> Response:
    await interview_service.delete_question(db, ctx, question_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
