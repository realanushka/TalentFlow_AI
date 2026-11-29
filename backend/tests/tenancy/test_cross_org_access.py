"""THE most important test suite: a user of Org A must never reach Org B's data.

Every organization-scoped endpoint must be listed here. When you add an endpoint,
add it to ENDPOINTS in the same pull request.
"""

import uuid
from dataclasses import dataclass
from typing import Any

import pytest
from httpx import AsyncClient

from tests.conftest import ApiUser, add_member, new_user


@dataclass
class World:
    a: ApiUser
    b: ApiUser
    org_a: uuid.UUID
    org_b: uuid.UUID
    b_member: ApiUser  # a member of Org B only
    b_invitation: str  # a pending invitation in Org B


@pytest.fixture
async def world(
    client: AsyncClient, user_a: ApiUser, user_b: ApiUser, org_a: uuid.UUID, org_b: uuid.UUID
) -> World:
    b_member = new_user("bmember")
    await add_member(client, user_b, org_b, b_member, "recruiter")
    r = await client.post(
        "/api/v1/organizations/invitations",
        json={"email": "pending@example.com", "role": "viewer"},
        headers=user_b.headers(org_b),
    )
    return World(user_a, user_b, org_a, org_b, b_member, r.json()["id"])


# (method, path template, json body). Placeholders are filled from World.
ENDPOINTS: list[tuple[str, str, dict[str, Any] | None]] = [
    ("GET", "/api/v1/organizations/current", None),
    ("PATCH", "/api/v1/organizations/current", {"name": "Hacked"}),
    ("GET", "/api/v1/organizations/members", None),
    ("PATCH", "/api/v1/organizations/members/{b_member}", {"role": "viewer"}),
    ("DELETE", "/api/v1/organizations/members/{b_member}", None),
    ("POST", "/api/v1/organizations/invitations", {"email": "x@example.com", "role": "viewer"}),
    ("GET", "/api/v1/organizations/invitations", None),
    ("DELETE", "/api/v1/organizations/invitations/{b_invitation}", None),
]


def _fill(path: str, w: World) -> str:
    return path.format(b_member=w.b_member.id, b_invitation=w.b_invitation)


@pytest.mark.parametrize(("method", "path", "body"), ENDPOINTS)
async def test_selecting_other_org_is_404(
    client: AsyncClient, world: World, method: str, path: str, body: dict[str, Any] | None
) -> None:
    """User A sends X-Org-Id = Org B: must look exactly like a missing resource."""
    r = await client.request(
        method, _fill(path, world), json=body, headers=world.a.headers(world.org_b)
    )
    assert r.status_code == 404, f"{method} {path} -> {r.status_code} {r.text}"


ID_ENDPOINTS = [e for e in ENDPOINTS if "{" in e[1]]


@pytest.mark.parametrize(("method", "path", "body"), ID_ENDPOINTS)
async def test_other_org_ids_through_own_org_are_404(
    client: AsyncClient, world: World, method: str, path: str, body: dict[str, Any] | None
) -> None:
    """User A, acting in their own Org A, passes ids that belong to Org B."""
    r = await client.request(
        method, _fill(path, world), json=body, headers=world.a.headers(world.org_a)
    )
    assert r.status_code == 404, f"{method} {path} -> {r.status_code} {r.text}"


async def test_org_b_is_unchanged_after_attacks(client: AsyncClient, world: World) -> None:
    for method, path, body in ENDPOINTS:
        await client.request(
            method, _fill(path, world), json=body, headers=world.a.headers(world.org_b)
        )
    org = (
        await client.get("/api/v1/organizations/current", headers=world.b.headers(world.org_b))
    ).json()
    assert org["name"] == "Org B Talent"
    members = (
        await client.get("/api/v1/organizations/members", headers=world.b.headers(world.org_b))
    ).json()
    assert {m["role"] for m in members if m["user_id"] == str(world.b_member.id)} == {"recruiter"}


async def test_me_lists_only_own_orgs(client: AsyncClient, world: World) -> None:
    me = (await client.get("/api/v1/me", headers=world.a.headers())).json()
    assert [m["organization_id"] for m in me["memberships"]] == [str(world.org_a)]
