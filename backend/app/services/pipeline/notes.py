"""Recruiter notes on an application. Authors edit their own notes; admins can delete any."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import Forbidden, NotFound
from app.core.tenancy import TenantContext
from app.models.application import Note
from app.models.enums import Role
from app.models.user import User
from app.repositories.applications import NoteRepository
from app.services.audit.service import record
from app.services.pipeline.service import get_row


async def list_notes(
    session: AsyncSession, ctx: TenantContext, application_id: uuid.UUID
) -> list[tuple[Note, User | None]]:
    await get_row(session, ctx, application_id)
    return await NoteRepository(session, ctx).for_application(application_id)


async def add_note(
    session: AsyncSession, ctx: TenantContext, application_id: uuid.UUID, content: str
) -> Note:
    await get_row(session, ctx, application_id)
    return await NoteRepository(session, ctx).add(
        application_id=application_id, author_id=ctx.user_id, content=content
    )


async def _load(session: AsyncSession, ctx: TenantContext, note_id: uuid.UUID) -> Note:
    note = await NoteRepository(session, ctx).get(note_id)
    if note is None:
        raise NotFound("Note not found")
    return note


async def update_note(
    session: AsyncSession, ctx: TenantContext, note_id: uuid.UUID, content: str
) -> Note:
    note = await _load(session, ctx, note_id)
    if note.author_id != ctx.user_id:
        raise Forbidden("You can only edit your own notes", code="not_author")
    note.content = content
    await session.flush()
    return note


async def delete_note(session: AsyncSession, ctx: TenantContext, note_id: uuid.UUID) -> None:
    note = await _load(session, ctx, note_id)
    if note.author_id != ctx.user_id and ctx.role not in (Role.OWNER, Role.ADMIN):
        raise Forbidden("You can only delete your own notes", code="not_author")
    await NoteRepository(session, ctx).delete(note)
    await record(session, ctx, "note.deleted", "note", note.id)


def can_edit(ctx: TenantContext, note: Note) -> bool:
    return note.author_id == ctx.user_id
