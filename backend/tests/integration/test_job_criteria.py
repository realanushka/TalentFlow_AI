"""Step 35: AI job criteria suggestions; the recruiter confirms them."""

import uuid

from httpx import AsyncClient

from app.ai.llm.fake import FakeLLM
from tests.conftest import ApiUser, add_member, new_user
from tests.factories import create_job

DESCRIPTION = (
    "We need a backend engineer with 3+ years of Python and PostgreSQL experience. "
    "Nice to have: Docker and Kubernetes."
)


async def test_suggest_from_pasted_text(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_llm: FakeLLM
) -> None:
    r = await client.post(
        "/api/v1/jobs/criteria/extract",
        json={"title": "Backend Engineer", "description": DESCRIPTION},
        headers=user_a.headers(org_a),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert [s["name"] for s in body["required_skills"]] == ["Python", "PostgreSQL"]
    assert [s["name"] for s in body["preferred_skills"]] == ["Docker", "Kubernetes"]
    assert all(s["verified"] for s in body["required_skills"])
    assert body["experience_min"] == 3
    assert body["prompt_version"] == "job_criteria/v1"


async def test_suggest_for_saved_job_then_confirm(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_llm: FakeLLM
) -> None:
    job = await create_job(client, user_a, org_a, description=DESCRIPTION, required_skills=[])
    h = user_a.headers(org_a)
    r = await client.post(f"/api/v1/jobs/{job['id']}/criteria/extract", headers=h)
    assert r.status_code == 200
    # Nothing saved yet:
    assert (await client.get(f"/api/v1/jobs/{job['id']}", headers=h)).json()[
        "required_skills"
    ] == []
    # The recruiter edits the suggestions and saves them.
    r = await client.patch(
        f"/api/v1/jobs/{job['id']}",
        json={"required_skills": ["Python", "PostgreSQL", "FastAPI"], "experience_min": 3},
        headers=h,
    )
    assert r.json()["required_skills"] == ["FastAPI", "PostgreSQL", "Python"]


async def test_unverified_suggestion_is_marked(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_llm: FakeLLM
) -> None:
    fake_llm.queue = [
        {"required_skills": [{"name": "Rust", "evidence": "Rust expert"}], "preferred_skills": []}
    ]
    r = await client.post(
        "/api/v1/jobs/criteria/extract",
        json={"title": "Backend Engineer", "description": DESCRIPTION},
        headers=user_a.headers(org_a),
    )
    assert r.json()["required_skills"] == [
        {"name": "Rust", "evidence": "Rust expert", "verified": False}
    ]


async def test_errors_are_clear(client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID) -> None:
    h = user_a.headers(org_a)
    body = {"title": "Backend Engineer", "description": DESCRIPTION}
    r = await client.post("/api/v1/jobs/criteria/extract", json=body, headers=h)
    assert (r.status_code, r.json()["code"]) == (503, "ai_not_configured")
    job = await create_job(client, user_a, org_a, description="Short.")
    r = await client.post(f"/api/v1/jobs/{job['id']}/criteria/extract", headers=h)
    assert (r.status_code, r.json()["code"]) == (400, "description_too_short")


async def test_viewer_cannot_extract(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_llm: FakeLLM
) -> None:
    viewer = new_user("viewer")
    await add_member(client, user_a, org_a, viewer, "viewer")
    r = await client.post(
        "/api/v1/jobs/criteria/extract",
        json={"title": "Backend Engineer", "description": DESCRIPTION},
        headers=viewer.headers(org_a),
    )
    assert r.status_code == 403
    assert fake_llm.calls == []
