"""Applications, stage moves (pipeline), board and notes."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import DbSession, require_permission
from app.core.permissions import Permission
from app.core.tenancy import TenantContext
from app.models.application import Note
from app.models.enums import PipelineStage
from app.models.user import User
from app.repositories.applications import ApplicationRepository, ApplicationRow
from app.repositories.documents import DocumentRepository
from app.repositories.matching import MatchRepository
from app.schemas.application import (
    ApplicationCreate,
    ApplicationRead,
    Board,
    BoardCard,
    BoardColumn,
    NoteCreate,
    NoteRead,
    StageChange,
    StageHistoryItem,
)
from app.services.candidates.service import display_name
from app.services.pipeline import notes as note_service
from app.services.pipeline import service as pipeline_service

router = APIRouter(tags=["pipeline"])

CanRead = Annotated[TenantContext, Depends(require_permission(Permission.CANDIDATES_READ))]
CanMove = Annotated[TenantContext, Depends(require_permission(Permission.PIPELINE_WRITE))]
CanWriteNotes = Annotated[TenantContext, Depends(require_permission(Permission.CANDIDATES_WRITE))]


async def _read(db: DbSession, ctx: TenantContext, row: ApplicationRow) -> ApplicationRead:
    match = await MatchRepository(db, ctx).current(row.application.id)
    return ApplicationRead(
        match_score=match.score if match else None,
        match_band=match.band if match else None,
        id=row.application.id,
        job_id=row.job.id,
        job_title=row.job.title,
        candidate_id=row.candidate.id,
        candidate_name=await pipeline_service.candidate_label(db, ctx, row),
        stage=row.application.stage,
        stage_changed_at=row.application.stage_changed_at,
        created_at=row.application.created_at,
    )


def _note(ctx: TenantContext, note: Note, author: User | None) -> NoteRead:
    return NoteRead(
        id=note.id,
        application_id=note.application_id,
        author_id=note.author_id,
        author_email=author.email if author else None,
        content=note.content,
        created_at=note.created_at,
        updated_at=note.updated_at,
        can_edit=note_service.can_edit(ctx, note),
    )


# --- Applications ------------------------------------------------------------------
@router.post("/applications", response_model=ApplicationRead, status_code=status.HTTP_201_CREATED)
async def create_application(
    body: ApplicationCreate, db: DbSession, ctx: CanMove
) -> ApplicationRead:
    application = await pipeline_service.create_application(db, ctx, body.job_id, body.candidate_id)
    return await _read(db, ctx, await pipeline_service.get_row(db, ctx, application.id))


@router.get("/applications", response_model=list[ApplicationRead])
async def list_applications(
    db: DbSession,
    ctx: CanRead,
    job_id: uuid.UUID | None = None,
    candidate_id: uuid.UUID | None = None,
    stage: PipelineStage | None = None,
) -> list[ApplicationRead]:
    rows = await ApplicationRepository(db, ctx).search(
        job_id=job_id, candidate_id=candidate_id, stage=stage
    )
    latest = await DocumentRepository(db, ctx).latest_for_candidates([r.candidate.id for r in rows])
    matches = await MatchRepository(db, ctx).current_for_applications(
        [r.application.id for r in rows]
    )
    return [
        ApplicationRead(
            match_score=matches[r.application.id].score if r.application.id in matches else None,
            match_band=matches[r.application.id].band if r.application.id in matches else None,
            id=r.application.id,
            job_id=r.job.id,
            job_title=r.job.title,
            candidate_id=r.candidate.id,
            candidate_name=display_name(r.candidate, latest.get(r.candidate.id)),
            stage=r.application.stage,
            stage_changed_at=r.application.stage_changed_at,
            created_at=r.application.created_at,
        )
        for r in rows
    ]


@router.get("/applications/{application_id}", response_model=ApplicationRead)
async def get_application(
    application_id: uuid.UUID, db: DbSession, ctx: CanRead
) -> ApplicationRead:
    return await _read(db, ctx, await pipeline_service.get_row(db, ctx, application_id))


@router.patch("/applications/{application_id}/stage", response_model=ApplicationRead)
async def move_stage(
    application_id: uuid.UUID, body: StageChange, db: DbSession, ctx: CanMove
) -> ApplicationRead:
    """Move to another stage. `expected_stage` must match the current stage (else 409)."""
    row = await pipeline_service.move_stage(
        db,
        ctx,
        application_id,
        to_stage=body.to_stage,
        expected_stage=body.expected_stage,
        reason=body.reason,
    )
    return await _read(db, ctx, row)


@router.get("/applications/{application_id}/history", response_model=list[StageHistoryItem])
async def stage_history(
    application_id: uuid.UUID, db: DbSession, ctx: CanRead
) -> list[StageHistoryItem]:
    return [
        StageHistoryItem(
            id=h.id,
            from_stage=h.from_stage,
            to_stage=h.to_stage,
            actor_id=h.actor_id,
            actor_email=u.email if u else None,
            reason=h.reason,
            created_at=h.created_at,
        )
        for h, u in await pipeline_service.history(db, ctx, application_id)
    ]


@router.get("/pipeline/board", response_model=Board)
async def pipeline_board(db: DbSession, ctx: CanRead, job_id: uuid.UUID | None = None) -> Board:
    """Kanban data: one column per stage (optionally for a single job)."""
    columns = await pipeline_service.board(db, ctx, job_id)
    matches = await MatchRepository(db, ctx).current_for_applications(
        [c.row.application.id for cards in columns.values() for c in cards]
    )
    return Board(
        columns=[
            BoardColumn(
                stage=stage,
                count=len(cards),
                cards=[
                    BoardCard(
                        application_id=c.row.application.id,
                        candidate_id=c.row.candidate.id,
                        candidate_name=c.candidate_name,
                        job_id=c.row.job.id,
                        job_title=c.row.job.title,
                        stage=c.row.application.stage,
                        stage_changed_at=c.row.application.stage_changed_at,
                        match_score=m.score if (m := matches.get(c.row.application.id)) else None,
                        match_band=m.band if m else None,
                    )
                    for c in cards
                ],
            )
            for stage, cards in columns.items()
        ]
    )


# --- Notes -------------------------------------------------------------------------
@router.get("/applications/{application_id}/notes", response_model=list[NoteRead])
async def list_notes(application_id: uuid.UUID, db: DbSession, ctx: CanRead) -> list[NoteRead]:
    return [_note(ctx, n, u) for n, u in await note_service.list_notes(db, ctx, application_id)]


@router.post(
    "/applications/{application_id}/notes",
    response_model=NoteRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_note(
    application_id: uuid.UUID, body: NoteCreate, db: DbSession, ctx: CanWriteNotes
) -> NoteRead:
    note = await note_service.add_note(db, ctx, application_id, body.content)
    author = await db.get(User, ctx.user_id) if ctx.user_id else None
    return _note(ctx, note, author)


@router.patch("/notes/{note_id}", response_model=NoteRead)
async def update_note(
    note_id: uuid.UUID, body: NoteCreate, db: DbSession, ctx: CanWriteNotes
) -> NoteRead:
    note = await note_service.update_note(db, ctx, note_id, body.content)
    author = await db.get(User, ctx.user_id) if ctx.user_id else None
    return _note(ctx, note, author)


@router.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note(note_id: uuid.UUID, db: DbSession, ctx: CanWriteNotes) -> Response:
    await note_service.delete_note(db, ctx, note_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
