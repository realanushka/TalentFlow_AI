"""Steps 27–28: applications, stage moves, history, notes, notifications."""

import uuid

from httpx import AsyncClient

from tests.conftest import ApiUser, add_member, owner_sql
from tests.factories import create_application, create_candidate, create_job


async def _setup(client: AsyncClient, user: ApiUser, org: uuid.UUID) -> dict[str, str]:
    job = await create_job(client, user, org)
    cand = await create_candidate(client, user, org, "Riley Example", email="riley@example.com")
    app = await create_application(client, user, org, job["id"], cand["id"])
    return {"job": job["id"], "candidate": cand["id"], "app": app["id"]}


async def _move(
    client: AsyncClient,
    user: ApiUser,
    org: uuid.UUID,
    app_id: str,
    to: str,
    expected: str,
    reason: str | None = None,
):
    return await client.patch(
        f"/api/v1/applications/{app_id}/stage",
        json={"to_stage": to, "expected_stage": expected, "reason": reason},
        headers=user.headers(org),
    )


async def test_move_through_every_stage(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    ids = await _setup(client, user_a, org_a)
    stages = ["applied", "screening", "shortlisted", "interview", "offer", "hired"]
    for prev, nxt in zip(stages, stages[1:], strict=False):
        r = await _move(client, user_a, org_a, ids["app"], nxt, prev)
        assert r.status_code == 200, r.text
        assert r.json()["stage"] == nxt

    history = (
        await client.get(
            f"/api/v1/applications/{ids['app']}/history", headers=user_a.headers(org_a)
        )
    ).json()
    assert [(h["from_stage"], h["to_stage"]) for h in history] == [(None, "applied")] + list(
        zip(stages, stages[1:], strict=False)
    )
    assert all(h["actor_email"] == user_a.email for h in history)  # who
    assert all(h["created_at"] for h in history)  # when

    # Hired is final.
    r = await _move(client, user_a, org_a, ids["app"], "rejected", "hired", "changed mind")
    assert (r.status_code, r.json()["code"]) == (409, "invalid_transition")

    audited = await owner_sql(
        "SELECT count(*) FROM audit_logs WHERE action = 'application.stage_changed'"
    )
    assert audited == [(5,)]


async def test_expected_stage_prevents_lost_updates(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    ids = await _setup(client, user_a, org_a)
    assert (
        await _move(client, user_a, org_a, ids["app"], "screening", "applied")
    ).status_code == 200
    # A second recruiter still sees "applied" on their screen:
    r = await _move(client, user_a, org_a, ids["app"], "shortlisted", "applied")
    assert (r.status_code, r.json()["code"]) == (409, "stage_conflict")


async def test_reject_requires_reason_and_can_reopen(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    ids = await _setup(client, user_a, org_a)
    r = await _move(client, user_a, org_a, ids["app"], "rejected", "applied")
    assert (r.status_code, r.json()["code"]) == (400, "reason_required")
    r = await _move(
        client, user_a, org_a, ids["app"], "rejected", "applied", "Not enough backend experience"
    )
    assert r.status_code == 200
    r = await _move(client, user_a, org_a, ids["app"], "screening", "rejected")
    assert r.status_code == 200  # re-opened

    history = (
        await client.get(
            f"/api/v1/applications/{ids['app']}/history", headers=user_a.headers(org_a)
        )
    ).json()
    assert history[1]["reason"] == "Not enough backend experience"
    # The free-text reason never goes into the audit log.
    metadata = await owner_sql("SELECT metadata::text FROM audit_logs")
    assert not any("backend experience" in m[0] for m in metadata)


async def test_duplicate_application_is_409(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    ids = await _setup(client, user_a, org_a)
    r = await client.post(
        "/api/v1/applications",
        json={"job_id": ids["job"], "candidate_id": ids["candidate"]},
        headers=user_a.headers(org_a),
    )
    assert (r.status_code, r.json()["code"]) == (409, "application_exists")


async def test_board_groups_by_stage(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    ids = await _setup(client, user_a, org_a)
    await _move(client, user_a, org_a, ids["app"], "interview", "applied")
    board = (await client.get("/api/v1/pipeline/board", headers=user_a.headers(org_a))).json()
    columns = {c["stage"]: c for c in board["columns"]}
    assert list(columns) == [
        "applied",
        "screening",
        "shortlisted",
        "interview",
        "offer",
        "hired",
        "rejected",
        "withdrawn",
    ]
    assert columns["interview"]["count"] == 1
    assert columns["interview"]["cards"][0]["candidate_name"] == "Riley Example"
    filtered = (
        await client.get(
            f"/api/v1/pipeline/board?job_id={uuid.uuid4()}", headers=user_a.headers(org_a)
        )
    ).json()
    assert sum(c["count"] for c in filtered["columns"]) == 0


async def test_notifications_go_to_other_members(
    client: AsyncClient, user_a: ApiUser, user_b: ApiUser, org_a: uuid.UUID
) -> None:
    await add_member(client, user_a, org_a, user_b, "recruiter")
    ids = await _setup(client, user_a, org_a)
    await _move(client, user_a, org_a, ids["app"], "screening", "applied")

    mine = (await client.get("/api/v1/notifications", headers=user_a.headers(org_a))).json()
    assert {n["type"] for n in mine["items"]} == {"member.joined"}  # not my own actions

    theirs = (await client.get("/api/v1/notifications", headers=user_b.headers(org_a))).json()
    types = [n["type"] for n in theirs["items"]]
    assert types == ["application.stage_changed", "application.created"]
    assert theirs["unread_count"] == 2
    assert "Riley Example moved to Screening" in theirs["items"][0]["message"]

    first = theirs["items"][0]["id"]
    r = await client.post(f"/api/v1/notifications/{first}/read", headers=user_b.headers(org_a))
    assert r.status_code == 204
    # Someone else's notification can't be marked.
    r = await client.post(f"/api/v1/notifications/{first}/read", headers=user_a.headers(org_a))
    assert r.status_code == 404
    await client.post("/api/v1/notifications/read-all", headers=user_b.headers(org_a))
    after = (await client.get("/api/v1/notifications", headers=user_b.headers(org_a))).json()
    assert after["unread_count"] == 0


async def test_notes_author_rules(
    client: AsyncClient, user_a: ApiUser, user_b: ApiUser, org_a: uuid.UUID
) -> None:
    await add_member(client, user_a, org_a, user_b, "recruiter")
    ids = await _setup(client, user_a, org_a)
    url = f"/api/v1/applications/{ids['app']}/notes"

    r = await client.post(
        url, json={"content": "Strong system design answers."}, headers=user_b.headers(org_a)
    )
    assert r.status_code == 201
    note = r.json()
    assert note["author_email"] == user_b.email and note["can_edit"] is True

    listed = (await client.get(url, headers=user_a.headers(org_a))).json()
    assert listed[0]["can_edit"] is False  # owner sees it but didn't write it

    r = await client.patch(
        f"/api/v1/notes/{note['id']}", json={"content": "x"}, headers=user_a.headers(org_a)
    )
    assert (r.status_code, r.json()["code"]) == (403, "not_author")
    r = await client.patch(
        f"/api/v1/notes/{note['id']}", json={"content": "Edited."}, headers=user_b.headers(org_a)
    )
    assert r.json()["content"] == "Edited."
    # Admins/owners may delete any note (moderation).
    r = await client.delete(f"/api/v1/notes/{note['id']}", headers=user_a.headers(org_a))
    assert r.status_code == 204


async def test_viewer_cannot_move_stages(
    client: AsyncClient, user_a: ApiUser, user_b: ApiUser, org_a: uuid.UUID
) -> None:
    await add_member(client, user_a, org_a, user_b, "viewer")
    ids = await _setup(client, user_a, org_a)
    r = await _move(client, user_b, org_a, ids["app"], "screening", "applied")
    assert r.status_code == 403
    assert (
        await client.get("/api/v1/pipeline/board", headers=user_b.headers(org_a))
    ).status_code == 200
