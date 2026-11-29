"""Steps 13 and 15: tenant context, roles, organizations, members and invitations."""

import hashlib
import uuid

from httpx import AsyncClient

from tests.conftest import ApiUser, add_member, new_user, owner_sql


async def _invite(client: AsyncClient, owner: ApiUser, org: uuid.UUID, email: str, role: str):
    return await client.post(
        "/api/v1/organizations/invitations",
        json={"email": email, "role": role},
        headers=owner.headers(org),
    )


# --- Organization creation & tenant context -----------------------------------------
async def test_creator_becomes_owner(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    me = (await client.get("/api/v1/me", headers=user_a.headers())).json()
    assert [(m["organization_id"], m["role"]) for m in me["memberships"]] == [(str(org_a), "owner")]

    r = await client.get("/api/v1/organizations/current", headers=user_a.headers(org_a))
    assert r.status_code == 200
    assert r.json()["name"] == "Org A Recruiting"
    assert r.json()["slug"].startswith("org-a-recruiting-")

    actions = await owner_sql(
        "SELECT action, actor_id FROM audit_logs WHERE organization_id = :o", {"o": org_a}
    )
    assert actions == [("organization.created", user_a.id)]


async def test_member_gets_200_nonmember_gets_404(
    client: AsyncClient, user_a: ApiUser, user_b: ApiUser, org_a: uuid.UUID
) -> None:
    assert (
        await client.get("/api/v1/organizations/current", headers=user_a.headers(org_a))
    ).status_code == 200
    r = await client.get("/api/v1/organizations/current", headers=user_b.headers(org_a))
    assert r.status_code == 404
    assert r.json()["code"] == "not_found"


async def test_unknown_org_is_404_and_missing_header_is_400(
    client: AsyncClient, user_a: ApiUser
) -> None:
    r = await client.get("/api/v1/organizations/current", headers=user_a.headers(uuid.uuid4()))
    assert r.status_code == 404
    r = await client.get("/api/v1/organizations/current", headers=user_a.headers())
    assert r.status_code == 400
    assert r.json()["code"] == "missing_org"


async def test_viewer_cannot_write(
    client: AsyncClient, user_a: ApiUser, user_b: ApiUser, org_a: uuid.UUID
) -> None:
    await add_member(client, user_a, org_a, user_b, "viewer")
    r = await client.patch(
        "/api/v1/organizations/current", json={"name": "Hijacked"}, headers=user_b.headers(org_a)
    )
    assert r.status_code == 403
    assert r.json()["code"] == "permission_denied"
    r = await _invite(client, user_b, org_a, "someone@example.com", "viewer")
    assert r.status_code == 403
    # ...but can read.
    r = await client.get("/api/v1/organizations/members", headers=user_b.headers(org_a))
    assert r.status_code == 200


async def test_owner_can_rename(client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID) -> None:
    r = await client.patch(
        "/api/v1/organizations/current",
        json={"name": "  New   Name "},
        headers=user_a.headers(org_a),
    )
    assert r.status_code == 200
    assert r.json()["name"] == "New Name"


async def test_validation_error_is_problem_json(client: AsyncClient, user_a: ApiUser) -> None:
    r = await client.post("/api/v1/organizations", json={"name": "x"}, headers=user_a.headers())
    assert r.status_code == 422
    body = r.json()
    assert body["code"] == "validation_error"
    assert body["errors"][0]["loc"] == ["body", "name"]


# --- Invitations -------------------------------------------------------------------
async def test_full_invitation_flow(
    client: AsyncClient, user_a: ApiUser, user_b: ApiUser, org_a: uuid.UUID
) -> None:
    r = await _invite(client, user_a, org_a, user_b.email.upper(), "recruiter")
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == user_b.email  # normalised to lowercase
    assert body["accept_url"].startswith("http://frontend.test/invite/")
    token = body["accept_url"].rsplit("/", 1)[1]

    # Only the hash is stored.
    rows = await owner_sql("SELECT token_hash FROM invitations WHERE id = :i", {"i": body["id"]})
    assert rows == [(hashlib.sha256(token.encode()).hexdigest(),)]

    # Pending list shows it.
    pending = (
        await client.get("/api/v1/organizations/invitations", headers=user_a.headers(org_a))
    ).json()
    assert [p["id"] for p in pending] == [body["id"]]

    # Invitee previews, then accepts.
    preview = await client.get(f"/api/v1/invitations/{token}", headers=user_b.headers())
    assert preview.status_code == 200
    assert preview.json()["organization_name"] == "Org A Recruiting"
    assert preview.json()["role"] == "recruiter"

    r = await client.post(f"/api/v1/invitations/{token}/accept", headers=user_b.headers())
    assert r.status_code == 200
    assert r.json()["id"] == str(org_a)

    members = (
        await client.get("/api/v1/organizations/members", headers=user_a.headers(org_a))
    ).json()
    assert {(m["email"], m["role"]) for m in members} == {
        (user_a.email, "owner"),
        (user_b.email, "recruiter"),
    }

    # Single use.
    r = await client.post(f"/api/v1/invitations/{token}/accept", headers=user_b.headers())
    assert r.status_code == 409
    assert r.json()["code"] == "invitation_used"

    actions = {row[0] for row in await owner_sql("SELECT action FROM audit_logs")}
    assert {"invitation.created", "invitation.accepted"} <= actions


async def test_invitation_for_someone_else_is_404(
    client: AsyncClient, user_a: ApiUser, user_b: ApiUser, org_a: uuid.UUID
) -> None:
    r = await _invite(client, user_a, org_a, "carol@example.com", "viewer")
    token = r.json()["accept_url"].rsplit("/", 1)[1]
    r = await client.post(f"/api/v1/invitations/{token}/accept", headers=user_b.headers())
    assert r.status_code == 404
    assert r.json()["code"] == "invitation_not_found"


async def test_expired_invitation_is_410(
    client: AsyncClient, user_a: ApiUser, user_b: ApiUser, org_a: uuid.UUID
) -> None:
    r = await _invite(client, user_a, org_a, user_b.email, "viewer")
    token = r.json()["accept_url"].rsplit("/", 1)[1]
    await owner_sql("UPDATE invitations SET expires_at = now() - interval '1 minute'")
    r = await client.post(f"/api/v1/invitations/{token}/accept", headers=user_b.headers())
    assert r.status_code == 410
    assert r.json()["code"] == "invitation_expired"


async def test_duplicate_and_member_invitations_are_409(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    assert (await _invite(client, user_a, org_a, "dup@example.com", "viewer")).status_code == 201
    r = await _invite(client, user_a, org_a, "dup@example.com", "viewer")
    assert (r.status_code, r.json()["code"]) == (409, "invitation_pending")
    r = await _invite(client, user_a, org_a, user_a.email, "viewer")
    assert (r.status_code, r.json()["code"]) == (409, "already_member")


async def test_revoked_invitation_cannot_be_used(
    client: AsyncClient, user_a: ApiUser, user_b: ApiUser, org_a: uuid.UUID
) -> None:
    r = await _invite(client, user_a, org_a, user_b.email, "viewer")
    inv_id, token = r.json()["id"], r.json()["accept_url"].rsplit("/", 1)[1]
    r = await client.delete(
        f"/api/v1/organizations/invitations/{inv_id}", headers=user_a.headers(org_a)
    )
    assert r.status_code == 204
    r = await client.post(f"/api/v1/invitations/{token}/accept", headers=user_b.headers())
    assert r.status_code == 404


# --- Roles & members ---------------------------------------------------------------
async def test_role_rules(
    client: AsyncClient, user_a: ApiUser, user_b: ApiUser, org_a: uuid.UUID
) -> None:
    await add_member(client, user_a, org_a, user_b, "admin")
    carol = new_user("carol")
    await add_member(client, user_a, org_a, carol, "recruiter")

    # An admin cannot create owners or touch the owner.
    r = await client.patch(
        f"/api/v1/organizations/members/{carol.id}",
        json={"role": "owner"},
        headers=user_b.headers(org_a),
    )
    assert (r.status_code, r.json()["code"]) == (403, "owner_required")
    r = await client.delete(
        f"/api/v1/organizations/members/{user_a.id}", headers=user_b.headers(org_a)
    )
    assert (r.status_code, r.json()["code"]) == (403, "owner_required")

    # An admin can change a recruiter's role.
    r = await client.patch(
        f"/api/v1/organizations/members/{carol.id}",
        json={"role": "viewer"},
        headers=user_b.headers(org_a),
    )
    assert r.status_code == 200
    assert r.json()["role"] == "viewer"

    # The last owner cannot be demoted or removed.
    r = await client.patch(
        f"/api/v1/organizations/members/{user_a.id}",
        json={"role": "admin"},
        headers=user_a.headers(org_a),
    )
    assert (r.status_code, r.json()["code"]) == (409, "last_owner")

    # Removing a member works, is audited, and revokes their access.
    r = await client.delete(
        f"/api/v1/organizations/members/{carol.id}", headers=user_a.headers(org_a)
    )
    assert r.status_code == 204
    r = await client.get("/api/v1/organizations/current", headers=carol.headers(org_a))
    assert r.status_code == 404

    actions = [
        row[0] for row in await owner_sql("SELECT action FROM audit_logs ORDER BY created_at")
    ]
    assert "member.role_changed" in actions and "member.removed" in actions


async def test_unknown_member_is_problem_404(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    r = await client.patch(
        f"/api/v1/organizations/members/{uuid.uuid4()}",
        json={"role": "viewer"},
        headers=user_a.headers(org_a),
    )
    assert r.status_code == 404
    body = r.json()
    assert {"type", "title", "status", "code"} <= body.keys()
    assert body["code"] == "not_found"
