import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import CurrentUser, DbSession, Tenant, require_permission
from app.api.rate_limit import limit_invites
from app.core.permissions import Permission
from app.core.tenancy import TenantContext
from app.schemas.organization import (
    InvitationCreate,
    InvitationCreated,
    InvitationRead,
    MemberRead,
    OrganizationCreate,
    OrganizationRead,
    OrganizationUpdate,
    RoleUpdate,
)
from app.services.organizations import invitations as invitation_service
from app.services.organizations import service as org_service

router = APIRouter(prefix="/organizations", tags=["organizations"])

CanManageOrg = Annotated[TenantContext, Depends(require_permission(Permission.ORG_MANAGE))]
CanReadMembers = Annotated[TenantContext, Depends(require_permission(Permission.MEMBERS_READ))]
CanManageMembers = Annotated[TenantContext, Depends(require_permission(Permission.MEMBERS_MANAGE))]


@router.post("", response_model=OrganizationRead, status_code=status.HTTP_201_CREATED)
async def create_organization(
    body: OrganizationCreate, db: DbSession, user: CurrentUser
) -> OrganizationRead:
    """Create an organization. The caller becomes its owner."""
    org = await org_service.create_organization(db, user, body.name)
    return OrganizationRead.model_validate(org)


@router.get("/current", response_model=OrganizationRead)
async def get_current_organization(db: DbSession, ctx: Tenant) -> OrganizationRead:
    return OrganizationRead.model_validate(await org_service.get_current(db, ctx))


@router.patch("/current", response_model=OrganizationRead)
async def update_current_organization(
    body: OrganizationUpdate, db: DbSession, ctx: CanManageOrg
) -> OrganizationRead:
    changes = body.model_dump(exclude_unset=True)
    return OrganizationRead.model_validate(await org_service.update_settings(db, ctx, changes))


@router.get("/members", response_model=list[MemberRead])
async def list_members(db: DbSession, ctx: CanReadMembers) -> list[MemberRead]:
    return await org_service.list_members(db, ctx)


@router.patch("/members/{user_id}", response_model=MemberRead)
async def change_member_role(
    user_id: uuid.UUID, body: RoleUpdate, db: DbSession, ctx: CanManageMembers
) -> MemberRead:
    return await org_service.change_role(db, ctx, user_id, body.role)


@router.delete("/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(user_id: uuid.UUID, db: DbSession, ctx: CanManageMembers) -> Response:
    await org_service.remove_member(db, ctx, user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/invitations",
    response_model=InvitationCreated,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_invites)],
)
async def create_invitation(
    body: InvitationCreate, db: DbSession, ctx: CanManageMembers
) -> InvitationCreated:
    """Invite a teammate. `accept_url` is returned once; share it with the invitee."""
    invitation, token = await invitation_service.create_invitation(db, ctx, body.email, body.role)
    return InvitationCreated(
        **InvitationRead.model_validate(invitation).model_dump(),
        accept_url=invitation_service.accept_url(token),
    )


@router.get("/invitations", response_model=list[InvitationRead])
async def list_invitations(db: DbSession, ctx: CanManageMembers) -> list[InvitationRead]:
    return [
        InvitationRead.model_validate(i) for i in await invitation_service.list_pending(db, ctx)
    ]


@router.delete("/invitations/{invitation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_invitation(
    invitation_id: uuid.UUID, db: DbSession, ctx: CanManageMembers
) -> Response:
    await invitation_service.revoke(db, ctx, invitation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
