"""Week 5 (Steps 54-55): in-app feedback, usage events, AI usage tracking, beta report."""

import sys
import uuid
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from app.ai.llm.fake import FakeLLM
from app.core.config import settings
from tests.conftest import ApiUser, add_member, new_user, owner_sql
from tests.factories import create_job, drain, make_pdf, upload

SCRIPTS = Path(__file__).resolve().parents[3] / "scripts"
DESCRIPTION = "We need 3+ years of Python and PostgreSQL. Nice to have: Docker."


async def test_any_member_can_send_feedback(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    viewer = new_user("viewer")
    await add_member(client, user_a, org_a, viewer, "viewer")
    r = await client.post(
        "/api/v1/feedback",
        json={
            "category": "ux",
            "message": "The pipeline board is hard to read",
            "page": "/pipeline",
            "rating": 3,
        },
        headers=viewer.headers(org_a),
    )
    assert r.status_code == 201, r.text
    rows = await owner_sql("SELECT category, page, rating, user_id::text FROM feedback")
    assert rows == [("ux", "/pipeline", 3, str(viewer.id))]


@pytest.mark.parametrize(
    "body",
    [
        {"category": "rant", "message": "nope"},
        {"category": "bug", "message": "  "},
        {"category": "bug", "message": "x" * 2001},
        {"category": "bug", "message": "ok message", "rating": 6},
    ],
)
async def test_feedback_validation(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, body: dict[str, object]
) -> None:
    r = await client.post("/api/v1/feedback", json=body, headers=user_a.headers(org_a))
    assert r.status_code == 422


async def test_feedback_is_append_only_for_the_app(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    await client.post(
        "/api/v1/feedback",
        json={"category": "bug", "message": "Upload froze"},
        headers=user_a.headers(org_a),
    )
    engine = create_async_engine(settings.DATABASE_URL, poolclass=NullPool)  # talentflow_app
    try:
        for sql in ("UPDATE feedback SET message = 'x'", "DELETE FROM feedback"):
            async with engine.connect() as conn:
                await conn.execute(
                    text("SELECT set_config('app.org_id', :o, false)"), {"o": str(org_a)}
                )
                with pytest.raises(DBAPIError, match="permission denied"):
                    await conn.execute(text(sql))
    finally:
        await engine.dispose()


async def test_ai_calls_and_match_views_are_recorded_without_content(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_llm: FakeLLM
) -> None:
    h = user_a.headers(org_a)
    job = await create_job(client, user_a, org_a)
    body = (await upload(client, user_a, org_a, make_pdf(), job_id=job["id"])).json()
    await drain()
    await client.post(
        "/api/v1/jobs/criteria/extract",
        json={"title": "Backend Engineer", "description": DESCRIPTION},
        headers=h,
    )
    await client.get(f"/api/v1/applications/{body['application_id']}/match", headers=h)

    rows = await owner_sql(
        "SELECT event, props->>'purpose', (props->>'input_tokens')::int, (props->>'ok')::boolean,"
        " props::text FROM usage_events ORDER BY created_at"
    )
    purposes = [(r[0], r[1]) for r in rows]
    assert ("ai.call", "resume_parse") in purposes
    assert ("ai.call", "job_criteria") in purposes
    assert ("match.viewed", None) in purposes
    assert all(r[2] > 0 and r[3] for r in rows if r[0] == "ai.call")
    everything = " ".join(r[4] for r in rows)
    for secret in ("Jordan", "jordan.sample@example.com", "Python, FastAPI"):
        assert secret not in everything  # ids, counts and timings only


async def test_beta_report_builds(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_llm: FakeLLM
) -> None:
    sys.path.insert(0, str(SCRIPTS))
    import beta_report

    h = user_a.headers(org_a)
    job = await create_job(client, user_a, org_a)
    body = (await upload(client, user_a, org_a, make_pdf(), job_id=job["id"])).json()
    await drain()
    await client.get(f"/api/v1/applications/{body['application_id']}/match", headers=h)
    await client.patch(
        f"/api/v1/applications/{body['application_id']}/stage",
        json={"to_stage": "screening", "expected_stage": "applied"},
        headers=h,
    )
    await client.post(
        "/api/v1/feedback", json={"category": "feature", "message": "Bulk upload please"}, headers=h
    )

    report = await beta_report.build(30, False, 0.1, 0.4)
    assert dict(report["funnel"]) == {
        "Created a job": 1,
        "Uploaded a resume": 1,
        "Got a parsed resume": 1,
        "Viewed a match explanation": 1,
        "Moved a candidate's stage": 1,
    }
    assert report["parsed"] == 1 and report["cost_per_parsed_resume"] > 0
    saved = beta_report.render(report, anonymize=True)
    assert "Org 1" in saved and "Org A Recruiting" not in saved
    assert "Bulk upload" not in saved  # feedback text never goes into the saved report
    assert "Bulk upload please" in beta_report.render_feedback(report)
