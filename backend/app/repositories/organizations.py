"""Organizations, memberships and invitations."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import Role
from app.models.organization import Invitation, Membership, Organization
from app.models.user import User
from app.repositories.base import TenantScopedRepository


class MembershipLookup:
    """Lookups that run *before* a TenantContext exists (keyed by the signed-in user)."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_membership(self, org_id: uuid.UUID, user_id: uuid.UUID) -> Membership | None:
        stmt = select(Membership).where(
            Membership.organization_id == org_id, Membership.user_id == user_id
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def list_for_user(self, user_id: uuid.UUID) -> list[tuple[Membership, Organization]]:
        stmt = (
            select(Membership, Organization)
            .join(Organization, Organization.id == Membership.organization_id)
            .where(Membership.user_id == user_id)
            .order_by(Organization.name)
        )
        return [(m, o) for m, o in (await self.session.execute(stmt)).all()]

    async def find_invitation_by_token_hash(self, token_hash: str) -> Invitation | None:
        # RLS only returns invitations addressed to the signed-in user's email.
        stmt = select(Invitation).where(Invitation.token_hash == token_hash)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_organization(self, org_id: uuid.UUID) -> Organization | None:
        return await self.session.get(Organization, org_id)


class MembershipRepository(TenantScopedRepository[Membership]):
    model = Membership

    async def get_by_user(self, user_id: uuid.UUID) -> Membership | None:
        stmt = self.scoped().where(Membership.user_id == user_id)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def list_with_users(self) -> list[tuple[Membership, User]]:
        stmt = (
            select(Membership, User)
            .join(User, User.id == Membership.user_id)
            .where(Membership.organization_id == self.ctx.org_id)
            .order_by(Membership.created_at)
        )
        return [(m, u) for m, u in (await self.session.execute(stmt)).all()]

    async def count_owners(self) -> int:
        return await self.count(Membership.role == Role.OWNER)


class InvitationRepository(TenantScopedRepository[Invitation]):
    model = Invitation

    async def list_pending(self) -> list[Invitation]:
        return await self.list(
            Invitation.accepted_at.is_(None),
            Invitation.revoked_at.is_(None),
            order_by=Invitation.created_at.desc(),
        )

    async def get_pending_for_email(self, email: str) -> Invitation | None:
        stmt = self.scoped().where(
            Invitation.email == email,
            Invitation.accepted_at.is_(None),
            Invitation.revoked_at.is_(None),
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()


class OrganizationRepository:
    """The active organization only (id taken from the TenantContext)."""

    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def get_current(self) -> Organization | None:
        return await self.session.get(Organization, self.org_id)
