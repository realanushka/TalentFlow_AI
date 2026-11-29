"""Invitee-side endpoints. Only need a signed-in user, not an organization."""

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.organization import InvitationPreview, OrganizationRead
from app.services.organizations import invitations as invitation_service

router = APIRouter(prefix="/invitations", tags=["invitations"])


@router.get("/{token}", response_model=InvitationPreview)
async def preview_invitation(token: str, db: DbSession, user: CurrentUser) -> InvitationPreview:
    """Show which organization and role an invitation is for, before accepting."""
    invitation, org = await invitation_service.preview(db, user, token)
    return InvitationPreview(
        organization_name=org.name, role=invitation.role, expires_at=invitation.expires_at
    )


@router.post("/{token}/accept", response_model=OrganizationRead)
async def accept_invitation(token: str, db: DbSession, user: CurrentUser) -> OrganizationRead:
    """Join the organization. The signed-in email must match the invited email."""
    org = await invitation_service.accept(db, user, token)
    return OrganizationRead.model_validate(org)
