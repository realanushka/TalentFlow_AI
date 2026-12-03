"""THE most important test suite: a user of Org A must never reach Org B's data.

Every organization-scoped endpoint must be listed in ENDPOINTS. When you add an
endpoint, add it here in the same pull request.
"""

import uuid
from dataclasses import dataclass
from typing import Any

import pytest
from httpx import AsyncClient

from tests.conftest import ApiUser, add_member, new_user
from tests.factories import (
    create_application,
    create_candidate,
    create_job,
    drain,
    make_pdf,
    upload,
)


@dataclass
class World:
    a: ApiUser
    b: ApiUser
    org_a: uuid.UUID
    org_b: uuid.UUID
    ids: dict[str, str]  # Org B's object ids, used as attack targets


@pytest.fixture
async def world(
    client: AsyncClient, user_a: ApiUser, user_b: ApiUser, org_a: uuid.UUID, org_b: uuid.UUID
) -> World:
    hb = user_b.headers(org_b)
    b_member = new_user("bmember")
    await add_member(client, user_b, org_b, b_member, "recruiter")
    invitation = await client.post(
        "/api/v1/organizations/invitations",
        json={"email": "pending@example.com", "role": "viewer"},
        headers=hb,
    )
    job = await create_job(client, user_b, org_b)
    candidate = await create_candidate(client, user_b, org_b, "Org B Candidate")
    application = await create_application(client, user_b, org_b, job["id"], candidate["id"])
    document = (await upload(client, user_b, org_b, make_pdf("Org B private resume text"))).json()
    await drain()
    note = await client.post(
        f"/api/v1/applications/{application['id']}/notes", json={"content": "private"}, headers=hb
    )
    # b_member acts, so user_b receives a notification.
    await client.patch(
        f"/api/v1/applications/{application['id']}/stage",
        json={"to_stage": "screening", "expected_stage": "applied"},
        headers=b_member.headers(org_b),
    )
    notification = (await client.get("/api/v1/notifications", headers=hb)).json()["items"][0]
    question = await client.post(
        f"/api/v1/applications/{application['id']}/interview-questions/custom",
        json={"competency": "API design", "question": "How do you version a public API?"},
        headers=hb,
    )
    assert question.status_code == 201, question.text
    ids = {
        "b_member": str(b_member.id),
        "b_invitation": invitation.json()["id"],
        "b_job": job["id"],
        "b_candidate": candidate["id"],
        "b_application": application["id"],
        "b_document": document["document_id"],
        "b_note": note.json()["id"],
        "b_notification": notification["id"],
        "b_question": question.json()["id"],
    }
    return World(user_a, user_b, org_a, org_b, ids)


# (method, path, json body). "{name}" placeholders are filled with Org B's ids.
ENDPOINTS: list[tuple[str, str, dict[str, Any] | None]] = [
    # organizations & team
    ("GET", "/api/v1/organizations/current", None),
    ("PATCH", "/api/v1/organizations/current", {"name": "Hacked"}),
    ("GET", "/api/v1/organizations/members", None),
    ("PATCH", "/api/v1/organizations/members/{b_member}", {"role": "viewer"}),
    ("DELETE", "/api/v1/organizations/members/{b_member}", None),
    ("POST", "/api/v1/organizations/invitations", {"email": "x@example.com", "role": "viewer"}),
    ("GET", "/api/v1/organizations/invitations", None),
    ("DELETE", "/api/v1/organizations/invitations/{b_invitation}", None),
    # jobs
    ("GET", "/api/v1/jobs", None),
    ("POST", "/api/v1/jobs", {"title": "Injected Job"}),
    ("GET", "/api/v1/jobs/{b_job}", None),
    ("PATCH", "/api/v1/jobs/{b_job}", {"title": "Hacked"}),
    ("PATCH", "/api/v1/jobs/{b_job}/status", {"status": "open"}),
    ("POST", "/api/v1/jobs/{b_job}/archive", None),
    ("POST", "/api/v1/jobs/{b_job}/restore", None),
    # candidates & documents
    ("GET", "/api/v1/candidates", None),
    ("POST", "/api/v1/candidates", {"full_name": "Injected"}),
    ("GET", "/api/v1/candidates/{b_candidate}", None),
    ("PATCH", "/api/v1/candidates/{b_candidate}", {"full_name": "Hacked"}),
    ("GET", "/api/v1/documents/{b_document}/status", None),
    ("GET", "/api/v1/documents/{b_document}/url", None),
    # applications, pipeline, notes
    ("POST", "/api/v1/applications", {"job_id": "{b_job}", "candidate_id": "{b_candidate}"}),
    ("GET", "/api/v1/applications", None),
    ("GET", "/api/v1/applications/{b_application}", None),
    (
        "PATCH",
        "/api/v1/applications/{b_application}/stage",
        {"to_stage": "offer", "expected_stage": "screening"},
    ),
    ("GET", "/api/v1/applications/{b_application}/history", None),
    ("GET", "/api/v1/pipeline/board", None),
    ("GET", "/api/v1/applications/{b_application}/notes", None),
    ("POST", "/api/v1/applications/{b_application}/notes", {"content": "injected"}),
    ("PATCH", "/api/v1/notes/{b_note}", {"content": "hacked"}),
    ("DELETE", "/api/v1/notes/{b_note}", None),
    # AI: job criteria, matching, interview kit, analytics
    (
        "POST",
        "/api/v1/jobs/criteria/extract",
        {"title": "Backend Engineer", "description": "Python and PostgreSQL required. " * 3},
    ),
    ("POST", "/api/v1/jobs/{b_job}/criteria/extract", None),
    ("GET", "/api/v1/applications/{b_application}/match", None),
    ("POST", "/api/v1/applications/{b_application}/match", None),
    ("GET", "/api/v1/applications/{b_application}/interview-questions", None),
    ("POST", "/api/v1/applications/{b_application}/interview-questions", None),
    (
        "POST",
        "/api/v1/applications/{b_application}/interview-questions/custom",
        {"competency": "Injected", "question": "Injected question?"},
    ),
    ("PATCH", "/api/v1/interview-questions/{b_question}", {"question": "Hacked question?"}),
    ("POST", "/api/v1/interview-questions/{b_question}/approve", {"approved": False}),
    ("DELETE", "/api/v1/interview-questions/{b_question}", None),
    ("GET", "/api/v1/analytics/overview", None),
    # Week 4: deletion, audit log, retention setting
    ("DELETE", "/api/v1/candidates/{b_candidate}", None),
    ("GET", "/api/v1/audit-logs", None),
    ("PATCH", "/api/v1/organizations/current", {"retention_days": 30}),
    # Week 5: feedback
    ("POST", "/api/v1/feedback", {"category": "bug", "message": "injected feedback"}),
    # notifications
    ("GET", "/api/v1/notifications", None),
    ("POST", "/api/v1/notifications/{b_notification}/read", None),
    ("POST", "/api/v1/notifications/read-all", None),
]


def _fill(value: Any, ids: dict[str, str]) -> Any:
    if isinstance(value, str):
        return value.format(**ids)
    if isinstance(value, dict):
        return {k: _fill(v, ids) for k, v in value.items()}
    return value


@pytest.mark.parametrize(("method", "path", "body"), ENDPOINTS)
async def test_selecting_other_org_is_404(
    client: AsyncClient, world: World, method: str, path: str, body: dict[str, Any] | None
) -> None:
    """User A sends X-Org-Id = Org B: must look exactly like a missing resource."""
    r = await client.request(
        method,
        _fill(path, world.ids),
        json=_fill(body, world.ids),
        headers=world.a.headers(world.org_b),
    )
    assert r.status_code == 404, f"{method} {path} -> {r.status_code} {r.text}"


# Endpoints that reference an Org B object (in the path or the body).
ID_ENDPOINTS = [e for e in ENDPOINTS if "{b_" in e[1] or "{b_" in str(e[2])]


@pytest.mark.parametrize(("method", "path", "body"), ID_ENDPOINTS)
async def test_other_org_ids_through_own_org_are_404(
    client: AsyncClient, world: World, method: str, path: str, body: dict[str, Any] | None
) -> None:
    """User A, acting in their own Org A, passes ids that belong to Org B."""
    r = await client.request(
        method,
        _fill(path, world.ids),
        json=_fill(body, world.ids),
        headers=world.a.headers(world.org_a),
    )
    assert r.status_code == 404, f"{method} {path} -> {r.status_code} {r.text}"


async def test_upload_cannot_target_other_org(client: AsyncClient, world: World) -> None:
    # Selecting Org B:
    r = await upload(client, world.a, world.org_b)
    assert r.status_code == 404
    # Own org, but applying to Org B's job:
    r = await upload(client, world.a, world.org_a, job_id=world.ids["b_job"])
    assert r.status_code == 404


async def test_same_file_in_two_orgs_is_not_shared(client: AsyncClient, world: World) -> None:
    """Hash dedupe is per organization: Org A uploading Org B's exact file gets its own copy."""
    r = await upload(client, world.a, world.org_a, make_pdf("Org B private resume text"))
    assert r.status_code == 202
    assert r.json()["duplicate"] is False
    assert r.json()["document_id"] != world.ids["b_document"]


async def test_org_b_is_unchanged_after_attacks(client: AsyncClient, world: World) -> None:
    hb = world.b.headers(world.org_b)
    unread_before = (await client.get("/api/v1/notifications", headers=hb)).json()["unread_count"]
    for method, path, body in ENDPOINTS:
        await client.request(
            method,
            _fill(path, world.ids),
            json=_fill(body, world.ids),
            headers=world.a.headers(world.org_b),
        )
    org = (await client.get("/api/v1/organizations/current", headers=hb)).json()
    assert (org["name"], org["retention_days"]) == ("Org B Talent", None)
    r = await client.get(f"/api/v1/candidates/{world.ids['b_candidate']}", headers=hb)
    assert r.status_code == 200  # not deleted
    job = (await client.get(f"/api/v1/jobs/{world.ids['b_job']}", headers=hb)).json()
    assert (job["title"], job["status"], job["archived_at"]) == ("Backend Engineer", "draft", None)
    app = (
        await client.get(f"/api/v1/applications/{world.ids['b_application']}", headers=hb)
    ).json()
    assert app["stage"] == "screening"
    notes = (
        await client.get(f"/api/v1/applications/{world.ids['b_application']}/notes", headers=hb)
    ).json()
    assert [n["content"] for n in notes] == ["private"]
    kit = (
        await client.get(
            f"/api/v1/applications/{world.ids['b_application']}/interview-questions", headers=hb
        )
    ).json()
    assert [(q["question"], q["approved"]) for g in kit["groups"] for q in g["questions"]] == [
        ("How do you version a public API?", True)
    ]
    unread_after = (await client.get("/api/v1/notifications", headers=hb)).json()["unread_count"]
    assert unread_after == unread_before > 0


async def test_me_lists_only_own_orgs(client: AsyncClient, world: World) -> None:
    me = (await client.get("/api/v1/me", headers=world.a.headers())).json()
    assert [m["organization_id"] for m in me["memberships"]] == [str(world.org_a)]
