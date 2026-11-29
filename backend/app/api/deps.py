"""Dependencies shared by every route: DB session, current user, tenant context, permissions."""

import uuid
from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db, set_rls_org, set_rls_user
from app.core.errors import BadRequest, Forbidden, NotFound, Unauthorized
from app.core.permissions import Permission, has_permission
from app.core.security import AuthUser, verify_token
from app.core.tenancy import TenantContext
from app.repositories.organizations import MembershipLookup
from app.repositories.users import UserRepository

DbSession = Annotated[AsyncSession, Depends(get_db)]

_bearer = HTTPBearer(auto_error=False, description="Supabase access token")


async def get_current_user(
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> AuthUser:
    if credentials is None:
        raise Unauthorized("Missing bearer token", code="missing_token")
    user = await verify_token(credentials.credentials)
    await set_rls_user(db, user.id, user.email)

    users = UserRepository(db)
    existing = await users.get(user.id)
    if existing is None or existing.email != user.email:
        await users.upsert(user.id, user.email)  # first login, or email changed in Supabase
    return user


CurrentUser = Annotated[AuthUser, Depends(get_current_user)]


async def get_tenant_context(
    db: DbSession,
    user: CurrentUser,
    x_org_id: Annotated[
        uuid.UUID | None,
        Header(alias="X-Org-Id", description="Active organization id"),
    ] = None,
) -> TenantContext:
    """X-Org-Id only *selects* an organization. Authority comes from the membership row."""
    if x_org_id is None:
        raise BadRequest("X-Org-Id header is required", code="missing_org")
    membership = await MembershipLookup(db).get_membership(x_org_id, user.id)
    if membership is None:
        # 404, not 403: never reveal whether another organization exists.
        raise NotFound()
    await set_rls_org(db, x_org_id)
    return TenantContext(user_id=user.id, org_id=x_org_id, role=membership.role)


Tenant = Annotated[TenantContext, Depends(get_tenant_context)]


def require_permission(
    permission: Permission,
) -> Callable[[TenantContext], Awaitable[TenantContext]]:
    async def checker(ctx: Tenant) -> TenantContext:
        if not has_permission(ctx.role, permission):
            raise Forbidden(code="permission_denied")
        return ctx

    return checker
