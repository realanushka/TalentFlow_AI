"""Organization and membership rules."""

import re
import secrets
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import set_rls_org
from app.core.errors import Conflict, Forbidden, NotFound
from app.core.security import AuthUser
from app.core.tenancy import TenantContext
from app.models.enums import Role
from app.models.organization import Membership, Organization
from app.repositories.organizations import MembershipRepository, OrganizationRepository
from app.schemas.organization import MemberRead
from app.services.audit.service import record


def make_slug(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60] or "org"
    # Random suffix: RLS hides other tenants' slugs, so we can't check for collisions first.
    return f"{base}-{secrets.token_hex(3)}"


async def create_organization(session: AsyncSession, user: AuthUser, name: str) -> Organization:
    """Create an organization and make the caller its owner, in one transaction."""
    org_id = uuid.uuid4()
    await set_rls_org(session, org_id)  # RLS: the new org becomes the active org

    for _ in range(3):
        try:
            async with session.begin_nested():
                org = Organization(id=org_id, name=name, slug=make_slug(name))
                session.add(org)
                await session.flush()
            break
        except IntegrityError:
            continue  # slug collision (very unlikely): try another suffix
    else:
        raise Conflict("Could not create a unique organization slug", code="slug_conflict")

    ctx = TenantContext(user_id=user.id, org_id=org_id, role=Role.OWNER)
    await MembershipRepository(session, ctx).add(user_id=user.id, role=Role.OWNER)
    await record(session, ctx, "organization.created", "organization", org_id)
    return org


async def get_current(session: AsyncSession, ctx: TenantContext) -> Organization:
    org = await OrganizationRepository(session, ctx.org_id).get_current()
    if org is None:
        raise NotFound()
    return org


async def rename(session: AsyncSession, ctx: TenantContext, name: str) -> Organization:
    org = await get_current(session, ctx)
    org.name = name
    await session.flush()
    await record(session, ctx, "organization.renamed", "organization", org.id)
    return org


async def update_settings(
    session: AsyncSession, ctx: TenantContext, changes: dict[str, object]
) -> Organization:
    org = await get_current(session, ctx)
    if "name" in changes:
        org = await rename(session, ctx, str(changes["name"]))
    if "retention_days" in changes and changes["retention_days"] != org.retention_days:
        previous = org.retention_days
        org.retention_days = changes["retention_days"]  # type: ignore[assignment]
        await session.flush()
        await record(
            session,
            ctx,
            "organization.retention_changed",
            "organization",
            org.id,
            {"from_days": previous, "to_days": org.retention_days},
        )
    return org


async def list_members(session: AsyncSession, ctx: TenantContext) -> list[MemberRead]:
    rows = await MembershipRepository(session, ctx).list_with_users()
    return [
        MemberRead(
            user_id=u.id, email=u.email, full_name=u.full_name, role=m.role, joined_at=m.created_at
        )
        for m, u in rows
    ]


async def _load_target(repo: MembershipRepository, user_id: uuid.UUID) -> Membership:
    target = await repo.get_by_user(user_id)
    if target is None:
        raise NotFound("Member not found")
    return target


async def _guard_owner_rules(
    repo: MembershipRepository,
    ctx: TenantContext,
    target: Membership,
    new_role: Role | None,
) -> None:
    """new_role=None means the member is being removed."""
    touches_owner = target.role == Role.OWNER or new_role == Role.OWNER
    if touches_owner and ctx.role != Role.OWNER:
        raise Forbidden("Only an owner can change or remove owners", code="owner_required")
    losing_owner = target.role == Role.OWNER and new_role != Role.OWNER
    if losing_owner and await repo.count_owners() <= 1:
        raise Conflict("An organization must keep at least one owner", code="last_owner")


async def change_role(
    session: AsyncSession, ctx: TenantContext, user_id: uuid.UUID, role: Role
) -> MemberRead:
    repo = MembershipRepository(session, ctx)
    target = await _load_target(repo, user_id)
    if target.role != role:
        await _guard_owner_rules(repo, ctx, target, role)
        previous = target.role
        target.role = role
        await session.flush()
        await record(
            session,
            ctx,
            "member.role_changed",
            "membership",
            target.id,
            {"user_id": str(user_id), "from_role": previous.value, "to_role": role.value},
        )
    members = {m.user_id: m for m in await list_members(session, ctx)}
    return members[user_id]


async def remove_member(session: AsyncSession, ctx: TenantContext, user_id: uuid.UUID) -> None:
    repo = MembershipRepository(session, ctx)
    target = await _load_target(repo, user_id)
    await _guard_owner_rules(repo, ctx, target, None)
    await repo.delete(target)
    await record(
        session,
        ctx,
        "member.removed",
        "membership",
        target.id,
        {"user_id": str(user_id), "role": target.role.value},
    )
