"""Steps 37-38: embeddings and explainable, versioned match results."""

import uuid
from typing import Any

from httpx import AsyncClient

from app.ai.embeddings.fake import FakeEmbeddings
from app.ai.llm.fake import FakeLLM
from tests.conftest import ApiUser, owner_sql
from tests.factories import create_application, create_candidate, create_job, drain, upload


async def _match(client: AsyncClient, user: ApiUser, org: uuid.UUID, app_id: str) -> dict[str, Any]:
    r = await client.get(f"/api/v1/applications/{app_id}/match", headers=user.headers(org))
    assert r.status_code == 200, r.text
    return dict(r.json())


async def test_upload_to_job_produces_explained_match(
    client: AsyncClient,
    user_a: ApiUser,
    org_a: uuid.UUID,
    fake_llm: FakeLLM,
    fake_embeddings: FakeEmbeddings,
) -> None:
    job = await create_job(
        client,
        user_a,
        org_a,
        required_skills=["Python", "PostgreSQL", "Kubernetes"],
        preferred_skills=["Docker"],
        experience_min=2,
        experience_max=6,
        description="Backend engineer building REST APIs and data pipelines in Python.",
    )
    body = (await upload(client, user_a, org_a, job_id=job["id"])).json()
    await drain()
    status = await _match(client, user_a, org_a, body["application_id"])
    assert status["status"] == "ready"
    m = status["match"]
    assert [s["skill"] for s in m["matched_required"]] == ["Python", "PostgreSQL"]
    assert all(s["evidence"] for s in m["matched_required"])
    assert m["missing_required"] == ["Kubernetes"]
    assert [s["skill"] for s in m["matched_preferred"]] == ["Docker"]
    comps = {c["key"]: c for c in m["components"]}
    assert comps["required_skills"]["score"] == round(2 / 3, 3)
    assert comps["experience"]["score"] == 1.0  # 5 years in a 2-6 range
    assert comps["semantic"]["score"] is not None  # embeddings on
    assert m["band"] in {"strong", "moderate", "limited"}
    assert "2 of 3 required skills" in m["summary"]
    assert m["disclaimer"] and m["scoring_version"].startswith("v1")
    assert m["model_version"] == "fake:embed-v1" and m["prompt_version"] == "resume_parse/v2"
    # The board shows the score too.
    board = (await client.get("/api/v1/pipeline/board", headers=user_a.headers(org_a))).json()
    card = board["columns"][0]["cards"][0]
    assert card["match_score"] == m["score"]


async def test_match_without_ai_marks_uncertainty(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    job = await create_job(client, user_a, org_a)
    cand = await create_candidate(client, user_a, org_a, "Avery Example")
    app = await create_application(client, user_a, org_a, job["id"], cand["id"])
    await drain()
    m = (await _match(client, user_a, org_a, app["id"]))["match"]
    assert m["band"] == "limited" or m["band"] == "insufficient"
    assert any("Semantic similarity" in u for u in m["uncertain"])
    assert any("Years of experience" in u for u in m["uncertain"])
    assert m["model_version"] is None


async def test_unchanged_job_is_not_re_embedded(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_embeddings: FakeEmbeddings
) -> None:
    job = await create_job(client, user_a, org_a)
    await drain()
    assert fake_embeddings.calls == 1
    h = user_a.headers(org_a)
    # Saving the same description again: job re-queued, but the text hash is unchanged.
    await client.patch(
        f"/api/v1/jobs/{job['id']}", json={"description": job["description"]}, headers=h
    )
    await drain()
    assert fake_embeddings.calls == 1
    await client.patch(f"/api/v1/jobs/{job['id']}", json={"description": "New text."}, headers=h)
    await drain()
    assert fake_embeddings.calls == 2
    rows = await owner_sql("SELECT count(*) FROM job_embeddings")
    assert rows == [(1,)]


async def test_refresh_keeps_history_and_reacts_to_corrections(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_llm: FakeLLM
) -> None:
    job = await create_job(client, user_a, org_a, required_skills=["Go"], preferred_skills=[])
    body = (await upload(client, user_a, org_a, job_id=job["id"])).json()
    await drain()
    before = (await _match(client, user_a, org_a, body["application_id"]))["match"]
    assert before["missing_required"] == ["Go"]
    # The recruiter adds a skill the resume parser missed → match is recomputed.
    await client.patch(
        f"/api/v1/candidates/{body['candidate_id']}",
        json={"skills": ["Python", "Go"]},
        headers=user_a.headers(org_a),
    )
    await drain()
    after = (await _match(client, user_a, org_a, body["application_id"]))["match"]
    assert after["missing_required"] == [] and after["score"] > before["score"]
    r = await client.post(
        f"/api/v1/applications/{body['application_id']}/match", headers=user_a.headers(org_a)
    )
    assert r.status_code == 200
    rows = await owner_sql("SELECT count(*), sum(is_current::int) FROM match_results")
    assert rows[0][0] >= 3 and rows[0][1] == 1  # history kept, one current


async def test_match_pending_before_worker(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    job = await create_job(client, user_a, org_a)
    cand = await create_candidate(client, user_a, org_a)
    app = await create_application(client, user_a, org_a, job["id"], cand["id"])
    assert await _match(client, user_a, org_a, app["id"]) == {"status": "pending", "match": None}
