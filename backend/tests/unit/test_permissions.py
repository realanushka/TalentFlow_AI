import pytest

from app.core.permissions import Permission, has_permission
from app.models.enums import Role


@pytest.mark.parametrize(
    ("role", "permission", "allowed"),
    [
        (Role.VIEWER, Permission.JOBS_READ, True),
        (Role.VIEWER, Permission.JOBS_WRITE, False),
        (Role.VIEWER, Permission.MEMBERS_MANAGE, False),
        (Role.RECRUITER, Permission.JOBS_WRITE, True),
        (Role.RECRUITER, Permission.PIPELINE_WRITE, True),
        (Role.RECRUITER, Permission.CANDIDATES_DELETE, False),
        (Role.RECRUITER, Permission.AUDIT_READ, False),
        (Role.ADMIN, Permission.MEMBERS_MANAGE, True),
        (Role.ADMIN, Permission.CANDIDATES_DELETE, True),
        (Role.ADMIN, Permission.ORG_MANAGE, False),
        (Role.OWNER, Permission.ORG_MANAGE, True),
    ],
)
def test_role_permission_matrix(role: Role, permission: Permission, allowed: bool) -> None:
    assert has_permission(role, permission) is allowed


def test_each_role_includes_the_one_below() -> None:
    order = [Role.VIEWER, Role.RECRUITER, Role.ADMIN, Role.OWNER]
    for lower, higher in zip(order, order[1:], strict=False):
        for permission in Permission:
            if has_permission(lower, permission):
                assert has_permission(higher, permission), (lower, higher, permission)
