from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.core.errors import NotFound
from app.repositories.organizations import MembershipLookup
from app.repositories.users import UserRepository
from app.schemas.user import MembershipSummary, MeResponse

router = APIRouter(tags=["me"])


@router.get("/me", response_model=MeResponse)
async def get_me(db: DbSession, auth: CurrentUser) -> MeResponse:
    """The signed-in user and every organization they belong to (with their role)."""
    user = await UserRepository(db).get(auth.id)
    if user is None:
        raise NotFound()
    rows = await MembershipLookup(db).list_for_user(auth.id)
    return MeResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        memberships=[
            MembershipSummary(
                organization_id=o.id,
                organization_name=o.name,
                organization_slug=o.slug,
                role=m.role,
            )
            for m, o in rows
        ],
    )
