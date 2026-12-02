"""Week 4 (Steps 43-46): audit log, deletion, retention, rate limits, headers, privacy."""

import io
import json
import logging
import uuid
from typing import Any

import pytest
from httpx import AsyncClient

from app.ai.llm.fake import FakeLLM
from app.core.config import settings
from app.core.logging import JsonFormatter, scrub_sentry_event
from app.storage.base import StorageError
from app.storage.memory import InMemoryStorage
from app.workers import runner
from tests.conftest import ApiUser, add_member, new_user, owner_sql
from tests.factories import (
    create_application,
    create_candidate,
    create_job,
    drain,
    make_pdf,
    upload,
)

PII_RESUME = """Casey Private
Backend Engineer - casey.private@example.com - +44 7700 900123
Skills: Python, PostgreSQL
Experience: Software Engineer at Example Corp (2019 - 2024)
Lives at 12 Secret Lane. Unique phrase: zebra-quartz-omelette.
"""


# --- Step 44: deletion ---------------------------------------------------------------
async def _full_candidate(client: AsyncClient, user: ApiUser, org: uuid.UUID) -> dict[str, Any]:
    job = await create_job(client, user, org)
    body = (await upload(client, user, org, make_pdf(PII_RESUME), job_id=job["id"])).json()
    await drain()
    h = user.headers(org)
    app_id = body["application_id"]
    await client.post(f"/api/v1/applications/{app_id}/notes", json={"content": "n"}, headers=h)
    await client.post(
        f"/api/v1/applications/{app_id}/interview-questions/custom",
        json={"competency": "APIs", "question": "How do you design APIs?"},
        headers=h,
    )
    return dict(body)


async def test_delete_candidate_removes_rows_and_files(
    client: AsyncClient,
    user_a: ApiUser,
    org_a: uuid.UUID,
    storage: InMemoryStorage,
    fake_llm: FakeLLM,
) -> None:
    body = await _full_candidate(client, user_a, org_a)
    assert len(storage.objects) == 1
    r = await client.delete(
        f"/api/v1/candidates/{body['candidate_id']}", headers=user_a.headers(org_a)
    )
    assert r.status_code == 204, r.text
    assert storage.objects == {}  # the resume file is gone from the bucket
    for table in (
        "candidates",
        "documents",
        "candidate_skills",
        "applications",
        "stage_history",
        "notes",
        "match_results",
        "interview_questions",
    ):
        assert await owner_sql(f"SELECT count(*) FROM {table}") == [(0,)], table
    rows = await owner_sql(
        "SELECT metadata::text FROM audit_logs WHERE action = 'candidate.deleted'"
    )
    assert len(rows) == 1 and "casey" not in rows[0][0].lower()
    r = await client.get(
        f"/api/v1/candidates/{body['candidate_id']}", headers=user_a.headers(org_a)
    )
    assert r.status_code == 404


async def test_storage_failure_deletes_nothing(
    client: AsyncClient,
    user_a: ApiUser,
    org_a: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
    storage: InMemoryStorage,
) -> None:
    body = (await upload(client, user_a, org_a)).json()

    async def broken(_path: str) -> None:
        raise StorageError("down")

    monkeypatch.setattr(storage, "delete", broken)
    r = await client.delete(
        f"/api/v1/candidates/{body['candidate_id']}", headers=user_a.headers(org_a)
    )
    assert r.status_code == 502
    assert await owner_sql("SELECT count(*) FROM candidates") == [(1,)]


async def test_only_admins_can_delete(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    recruiter = new_user("rec")
    await add_member(client, user_a, org_a, recruiter, "recruiter")
    cand = await create_candidate(client, user_a, org_a)
    r = await client.delete(f"/api/v1/candidates/{cand['id']}", headers=recruiter.headers(org_a))
    assert r.status_code == 403


# --- Step 44: retention --------------------------------------------------------------
async def test_retention_setting_validation(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    h = user_a.headers(org_a)
    r = await client.patch("/api/v1/organizations/current", json={"retention_days": 10}, headers=h)
    assert r.status_code == 422  # minimum 30 days
    r = await client.patch("/api/v1/organizations/current", json={"retention_days": 180}, headers=h)
    assert (r.status_code, r.json()["retention_days"], r.json()["name"]) == (
        200,
        180,
        "Org A Recruiting",
    )
    r = await client.patch(
        "/api/v1/organizations/current", json={"retention_days": None}, headers=h
    )
    assert r.json()["retention_days"] is None
    rows = await owner_sql(
        "SELECT metadata::text FROM audit_logs WHERE action = 'organization.retention_changed'"
    )
    assert len(rows) == 2


async def test_retention_purge_deletes_only_old_inactive_candidates(
    client: AsyncClient,
    user_a: ApiUser,
    user_b: ApiUser,
    org_a: uuid.UUID,
    org_b: uuid.UUID,
    storage: InMemoryStorage,
) -> None:
    h = user_a.headers(org_a)
    await client.patch("/api/v1/organizations/current", json={"retention_days": 90}, headers=h)
    job = await create_job(client, user_a, org_a)
    old = (await upload(client, user_a, org_a, make_pdf("Old Person resume text"))).json()
    active = await create_candidate(client, user_a, org_a, "Still Active")
    app = await create_application(client, user_a, org_a, job["id"], active["id"])
    fresh = await create_candidate(client, user_a, org_a, "New Person")
    org_b_old = await create_candidate(client, user_b, org_b, "Org B Old")  # B has no retention
    await drain()
    await owner_sql(
        "UPDATE candidates SET created_at = now() - interval '200 days',"
        " updated_at = now() - interval '200 days' WHERE id = ANY(CAST(:ids AS uuid[]))",
        {"ids": [old["candidate_id"], active["id"], org_b_old["id"]]},
    )
    # "active" moved stage recently, so it stays.
    await owner_sql(
        "UPDATE applications SET stage_changed_at = now() - interval '5 days' WHERE id = :id",
        {"id": app["id"]},
    )

    assert await runner.schedule_retention_purges() == 1  # only Org A has a period
    assert await runner.schedule_retention_purges() == 0  # one already waiting
    await drain()

    remaining = {r[0] for r in await owner_sql("SELECT full_name FROM candidates")}
    assert remaining == {"Still Active", "New Person", "Org B Old"}
    assert storage.objects == {}  # the old candidate's resume file is deleted
    rows = await owner_sql(
        "SELECT metadata::text FROM audit_logs WHERE action = 'retention.purged'"
    )
    assert len(rows) == 1 and '"deleted": 1' in rows[0][0]
    assert fresh  # created just now: never a purge candidate


# --- Step 43: audit log --------------------------------------------------------------
async def test_audit_log_admin_only_and_complete(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    h = user_a.headers(org_a)
    recruiter = new_user("rec")
    await add_member(client, user_a, org_a, recruiter, "recruiter")
    await client.patch(
        f"/api/v1/organizations/members/{recruiter.id}", json={"role": "viewer"}, headers=h
    )
    job = await create_job(client, user_a, org_a)
    body = (await upload(client, user_a, org_a, job_id=job["id"])).json()
    await client.get(f"/api/v1/documents/{body['document_id']}/url", headers=h)
    await client.patch(
        f"/api/v1/applications/{body['application_id']}/stage",
        json={"to_stage": "screening", "expected_stage": "applied"},
        headers=h,
    )
    await client.delete(f"/api/v1/candidates/{body['candidate_id']}", headers=h)

    r = await client.get("/api/v1/audit-logs?limit=200", headers=h)
    assert r.status_code == 200
    actions = {i["action"] for i in r.json()["items"]}
    for expected in (
        "member.role_changed",
        "document.accessed",
        "application.stage_changed",
        "candidate.deleted",
        "invitation.created",
    ):
        assert expected in actions, expected
    assert all(
        i["actor_email"] == user_a.email
        for i in r.json()["items"]
        if i["action"] == "candidate.deleted"
    )

    only_candidates = (await client.get("/api/v1/audit-logs?action=candidate.", headers=h)).json()
    assert {i["action"] for i in only_candidates["items"]} <= {
        "candidate.deleted",
        "candidate.created",
        "candidate.updated",
        "candidate.merged",
    }
    # A viewer (the demoted recruiter) can't read the audit log.
    assert (
        await client.get("/api/v1/audit-logs", headers=recruiter.headers(org_a))
    ).status_code == 403


async def test_audit_log_pagination_has_no_gaps(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    h = user_a.headers(org_a)
    for i in range(4):
        await create_job(client, user_a, org_a, title=f"Job {i}")
    total = len((await client.get("/api/v1/audit-logs?limit=200", headers=h)).json()["items"])
    seen: list[str] = []
    url = "/api/v1/audit-logs?limit=2"
    while True:
        page = (await client.get(url, headers=h)).json()
        seen += [i["id"] for i in page["items"]]
        if not page["next_cursor"]:
            break
        url = "/api/v1/audit-logs"
        params = {"limit": "2", "cursor": page["next_cursor"]}
        page_url = client.build_request("GET", url, params=params).url
        url = str(page_url).replace("http://test", "")
    assert len(seen) == len(set(seen)) == total
    r = await client.get("/api/v1/audit-logs?cursor=garbage", headers=h)
    assert (r.status_code, r.json()["code"]) == (400, "invalid_cursor")


# --- Step 45: rate limits --------------------------------------------------------------
async def test_ai_rate_limit_returns_429_with_retry_after(
    client: AsyncClient,
    user_a: ApiUser,
    org_a: uuid.UUID,
    fake_llm: FakeLLM,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)
    monkeypatch.setattr(settings, "RATE_LIMIT_AI_PER_MINUTE", 2)
    body = {"title": "Backend Engineer", "description": "Python and PostgreSQL required. " * 3}
    h = user_a.headers(org_a)
    for _ in range(2):
        assert (
            await client.post("/api/v1/jobs/criteria/extract", json=body, headers=h)
        ).status_code == 200
    r = await client.post("/api/v1/jobs/criteria/extract", json=body, headers=h)
    assert (r.status_code, r.json()["code"]) == (429, "rate_limited")
    assert int(r.headers["Retry-After"]) >= 1
    assert "AI requests" in r.json()["detail"]
    assert len(fake_llm.calls) == 2  # the blocked call never reached the AI
    # Limits are per user: someone else is not affected.
    other = new_user("other")
    await add_member(client, user_a, org_a, other, "recruiter")
    r = await client.post("/api/v1/jobs/criteria/extract", json=body, headers=other.headers(org_a))
    assert r.status_code == 200


async def test_upload_and_invite_limits(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)
    monkeypatch.setattr(settings, "RATE_LIMIT_UPLOADS_PER_MINUTE", 1)
    monkeypatch.setattr(settings, "RATE_LIMIT_INVITES_PER_HOUR", 1)
    h = user_a.headers(org_a)
    assert (await upload(client, user_a, org_a, make_pdf("Person One resume"))).status_code == 202
    assert (await upload(client, user_a, org_a, make_pdf("Person Two resume"))).status_code == 429
    invite = {"email": "a@example.com", "role": "viewer"}
    assert (
        await client.post("/api/v1/organizations/invitations", json=invite, headers=h)
    ).status_code == 201
    invite["email"] = "b@example.com"
    assert (
        await client.post("/api/v1/organizations/invitations", json=invite, headers=h)
    ).status_code == 429


# --- Security headers ------------------------------------------------------------------
async def test_security_headers(client: AsyncClient) -> None:
    r = await client.get("/health")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["referrer-policy"] == "no-referrer"
    assert "strict-transport-security" not in r.headers  # only in production (HTTPS)


# --- Step 46: privacy of logs and error reports -------------------------------------------
async def test_logs_contain_no_personal_data(
    client: AsyncClient,
    user_a: ApiUser,
    org_a: uuid.UUID,
    fake_llm: FakeLLM,
) -> None:
    """Run the whole flow, including failures, and search every log line for PII."""
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.addHandler(handler)
    previous_level = root.level
    root.setLevel(logging.DEBUG)
    try:
        h = user_a.headers(org_a)
        job = await create_job(client, user_a, org_a)
        body = (await upload(client, user_a, org_a, make_pdf(PII_RESUME), job_id=job["id"])).json()
        await drain()
        cid = body["candidate_id"]
        await client.patch(
            f"/api/v1/candidates/{cid}", json={"phone": "+44 7700 900999"}, headers=h
        )
        await client.post(
            "/api/v1/candidates",
            json={"full_name": "Dup", "email": "casey.private@example.com"},
            headers=h,
        )  # 409: duplicate email
        await client.post(
            "/api/v1/organizations/invitations",
            json={"email": "not-an-email", "role": "viewer"},
            headers=h,
        )  # 422 with the bad value
        fake_llm.queue = ["garbage", "garbage"]  # invalid AI output twice → failed parse
        await upload(client, user_a, org_a, make_pdf(PII_RESUME + "\nsecond copy"))
        await drain()
        await client.delete(f"/api/v1/candidates/{cid}", headers=h)
    finally:
        root.removeHandler(handler)
        root.setLevel(previous_level)

    logs = stream.getvalue()
    assert logs, "expected some log output"
    for secret in (
        "casey.private@example.com",
        "7700 900123",
        "7700 900999",
        "Casey Private",
        "Secret Lane",
        "zebra-quartz-omelette",
        user_a.email,
        user_a.token,
    ):
        assert secret not in logs, f"found {secret!r} in logs"
    for line in logs.splitlines():
        json.loads(line)  # every line is structured JSON


def test_sentry_events_are_scrubbed() -> None:
    event: dict[str, Any] = {
        "message": "failed for casey.private@example.com",
        "logentry": {"message": "call +44 7700 900123", "params": ["secret"]},
        "exception": {"values": [{"type": "ValueError", "value": "bad email jo@example.com"}]},
        "breadcrumbs": {"values": [{"message": "user jo@example.com", "data": {"x": "y"}}]},
        "request": {
            "data": "resume text",
            "cookies": "sb=1",
            "query_string": "email=jo@example.com",
            "headers": {"Authorization": "Bearer abc", "X-Org-Id": "1"},
        },
        "user": {"email": "jo@example.com"},
    }
    out = json.dumps(scrub_sentry_event(event, {}))
    for secret in (
        "casey.private@example.com",
        "7700 900123",
        "jo@example.com",
        "resume text",
        "Bearer abc",
        '"secret"',
    ):
        assert secret not in out, secret
    assert "X-Org-Id" in out
