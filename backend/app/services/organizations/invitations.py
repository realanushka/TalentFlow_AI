"""Invitations: secure single-use tokens (only the sha256 hash is stored), 7-day expiry."""

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import set_rls_org
from app.core.errors import Conflict, Forbidden, Gone, NotFound
from app.core.security import AuthUser
from app.core.tenancy import TenantContext
from app.models.enums import Role
from app.models.organization import Invitation, Organization
from app.repositories.organizations import (
    InvitationRepository,
    MembershipLookup,
    MembershipRepository,
)
from app.services.audit.service import record
from app.services.notifications.service import notify_members


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def accept_url(token: str) -> str:
    return f"{settings.FRONTEND_URL.rstrip('/')}/invite/{token}"


async def create_invitation(
    session: AsyncSession, ctx: TenantContext, email: str, role: Role
) -> tuple[Invitation, str]:
    """Returns the invitation and the raw token (shown once, never stored)."""
    if role == Role.OWNER and ctx.role != Role.OWNER:
        raise Forbidden("Only an owner can invite another owner", code="owner_required")

    members = await MembershipRepository(session, ctx).list_with_users()
    if any(u.email.lower() == email for _, u in members):
        raise Conflict("This person is already a member", code="already_member")

    repo = InvitationRepository(session, ctx)
    if await repo.get_pending_for_email(email):
        raise Conflict(
            "A pending invitation already exists for this email", code="invitation_pending"
        )

    token = secrets.token_urlsafe(32)
    invitation = await repo.add(
        email=email,
        role=role,
        token_hash=hash_token(token),
        expires_at=datetime.now(UTC) + timedelta(days=settings.INVITE_EXPIRY_DAYS),
        invited_by=ctx.user_id,
    )
    await record(session, ctx, "invitation.created", "invitation", invitation.id, {"role": role})
    return invitation, token


async def list_pending(session: AsyncSession, ctx: TenantContext) -> list[Invitation]:
    return await InvitationRepository(session, ctx).list_pending()


async def revoke(session: AsyncSession, ctx: TenantContext, invitation_id: uuid.UUID) -> None:
    invitation = await InvitationRepository(session, ctx).get(invitation_id)
    if invitation is None or invitation.accepted_at or invitation.revoked_at:
        raise NotFound("Invitation not found")
    invitation.revoked_at = datetime.now(UTC)
    await session.flush()
    await record(session, ctx, "invitation.revoked", "invitation", invitation.id)


async def _load_valid(session: AsyncSession, user: AuthUser, token: str) -> Invitation:
    # RLS already limits this to invitations addressed to the user's email;
    # the explicit check keeps the rule visible and works even without RLS.
    invitation = await MembershipLookup(session).find_invitation_by_token_hash(hash_token(token))
    if invitation is None or invitation.email.lower() != user.email or invitation.revoked_at:
        raise NotFound("Invitation not found", code="invitation_not_found")
    if invitation.accepted_at:
        raise Conflict("This invitation has already been used", code="invitation_used")
    if invitation.expires_at <= datetime.now(UTC):
        raise Gone("This invitation has expired", code="invitation_expired")
    return invitation


async def preview(
    session: AsyncSession, user: AuthUser, token: str
) -> tuple[Invitation, Organization]:
    invitation = await _load_valid(session, user, token)
    org = await MembershipLookup(session).get_organization(invitation.organization_id)
    if org is None:
        raise NotFound("Invitation not found", code="invitation_not_found")
    return invitation, org


async def accept(session: AsyncSession, user: AuthUser, token: str) -> Organization:
    invitation, org = await preview(session, user, token)

    if await MembershipLookup(session).get_membership(org.id, user.id):
        raise Conflict("You are already a member of this organization", code="already_member")

    # The invitation is verified, so it is safe to act inside its organization.
    await set_rls_org(session, org.id)
    ctx = TenantContext(user_id=user.id, org_id=org.id, role=invitation.role)
    await MembershipRepository(session, ctx).add(user_id=user.id, role=invitation.role)
    invitation.accepted_at = datetime.now(UTC)
    await session.flush()
    await record(
        session,
        ctx,
        "invitation.accepted",
        "invitation",
        invitation.id,
        {"role": invitation.role},
    )
    await notify_members(
        session,
        ctx,
        "member.joined",
        f"{user.email} joined as {invitation.role.value}",
        {"user_id": user.id},
    )
    return org
