"""Steps 31-34: upload → AI profile with evidence → recruiter corrections win."""

import uuid
from typing import Any

from httpx import AsyncClient

from app.ai.llm.base import LLMError
from app.ai.llm.fake import FakeLLM
from app.workers import runner
from tests.ai_fakes import fake_parse
from tests.conftest import ApiUser, owner_sql
from tests.factories import SAMPLE_RESUME, create_candidate, create_job, drain, make_pdf, upload


async def requeue_parse(org: uuid.UUID, document_id: str) -> None:
    """Queue the same document again (like a manual reprocess)."""
    await owner_sql(
        "INSERT INTO processing_jobs"
        " (id, organization_id, type, payload, status, attempts, max_attempts) VALUES"
        " (gen_random_uuid(), :org, 'parse_document', CAST(:p AS jsonb), 'queued', 0, 3)",
        {"org": str(org), "p": f'{{"document_id": "{document_id}"}}'},
    )


async def _candidate(
    client: AsyncClient, user: ApiUser, org: uuid.UUID, cid: str
) -> dict[str, Any]:
    r = await client.get(f"/api/v1/candidates/{cid}", headers=user.headers(org))
    assert r.status_code == 200, r.text
    return dict(r.json())


async def test_upload_produces_structured_profile(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_llm: FakeLLM
) -> None:
    body = (await upload(client, user_a, org_a)).json()
    await drain()
    c = await _candidate(client, user_a, org_a, body["candidate_id"])
    assert (c["full_name"], c["email"]) == ("Jordan Sample", "jordan.sample@example.com")
    assert c["display_name"] == "Jordan Sample"
    p = c["profile"]
    assert p["full_name"]["source"] == "extracted" and p["full_name"]["evidence"]
    assert p["headline"]["value"] == "Software Engineer"
    assert p["total_experience_years"]["value"] == 5
    assert sorted(c["skills"]) == ["Docker", "FastAPI", "PostgreSQL", "Python"]
    assert all(s["evidence"] and not s["flagged"] for s in p["skills"])
    info = p["extraction"]
    assert info["status"] == "parsed" and info["prompt_version"] == "resume_parse/v2"
    assert info["model_version"] == "fake:test-model" and info["flagged_count"] == 0
    assert len(fake_llm.calls) == 1


async def test_invented_value_is_flagged_and_not_used(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_llm: FakeLLM
) -> None:
    def with_invention(prompt: str, schema: Any) -> dict[str, Any]:
        out = fake_parse(prompt, schema)
        out["skills"].append(
            {"name": "Kubernetes", "evidence": "Ran Kubernetes", "confidence": "high"}
        )
        out["phone"] = {"value": "+1 555 0100", "evidence": "+1 555 0100", "confidence": "high"}
        return out

    fake_llm.queue = [with_invention(f"<resume>\n{SAMPLE_RESUME}</resume>", None)]
    body = (await upload(client, user_a, org_a)).json()
    await drain()
    c = await _candidate(client, user_a, org_a, body["candidate_id"])
    flagged = [s["name"] for s in c["profile"]["skills"] if s["flagged"]]
    assert flagged == ["Kubernetes"]
    assert "Kubernetes" not in c["skills"]  # not trusted for search or matching
    assert c["profile"]["phone"]["flagged"] is True
    assert c["phone"] is None  # an unverified value never reaches the contact column
    assert c["profile"]["extraction"]["flagged_count"] == 2


async def test_invalid_output_twice_fails_and_saves_nothing(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_llm: FakeLLM
) -> None:
    fake_llm.queue = ['{"full_name": "not an object"}', "not json at all"]
    body = (await upload(client, user_a, org_a)).json()
    await drain()
    r = await client.get(
        f"/api/v1/documents/{body['document_id']}/status", headers=user_a.headers(org_a)
    )
    assert (r.json()["status"], r.json()["error_code"]) == ("failed", "llm_invalid_output")
    c = await _candidate(client, user_a, org_a, body["candidate_id"])
    assert c["full_name"] is None and c["skills"] == []
    assert c["profile"]["extraction"]["status"] is None
    rows = await owner_sql("SELECT profile_json::text FROM candidates")
    assert rows == [("{}",)]  # invalid LLM output never reached the database


async def test_provider_outage_is_retried(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_llm: FakeLLM
) -> None:
    fake_llm.queue = [LLMError("status_503")]
    body = (await upload(client, user_a, org_a)).json()
    assert await runner.run_once()
    rows = await owner_sql(
        "SELECT status, last_error FROM processing_jobs WHERE type='parse_document'"
    )
    assert rows == [("queued", "LLMError")]
    await drain()  # second attempt: the fake answers normally
    c = await _candidate(client, user_a, org_a, body["candidate_id"])
    assert c["full_name"] == "Jordan Sample"


async def test_bad_api_key_fails_without_retries(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_llm: FakeLLM
) -> None:
    fake_llm.queue = [LLMError("status_401", retryable=False)]
    body = (await upload(client, user_a, org_a)).json()
    await drain()
    r = await client.get(
        f"/api/v1/documents/{body['document_id']}/status", headers=user_a.headers(org_a)
    )
    assert r.json()["error_code"] == "llm_config_error"
    rows = await owner_sql("SELECT attempts FROM processing_jobs WHERE type='parse_document'")
    assert rows == [(1,)]


async def test_parse_result_is_cached(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_llm: FakeLLM
) -> None:
    body = (await upload(client, user_a, org_a)).json()
    await drain()
    assert len(fake_llm.calls) == 1
    # Re-run the same document (e.g. a manual reprocess): same sha256 + prompt + model.
    await requeue_parse(org_a, body["document_id"])
    await drain()
    assert len(fake_llm.calls) == 1  # no second LLM call
    c = await _candidate(client, user_a, org_a, body["candidate_id"])
    rows = await owner_sql("SELECT extraction_meta->>'cache_hit' FROM candidates")
    assert rows == [("true",)]
    assert c["full_name"] == "Jordan Sample"


async def test_same_email_merges_into_existing_candidate(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_llm: FakeLLM
) -> None:
    existing = await create_candidate(
        client, user_a, org_a, "Jordan S.", email="jordan.sample@example.com"
    )
    job = await create_job(client, user_a, org_a)
    body = (await upload(client, user_a, org_a, job_id=job["id"])).json()
    await drain()
    r = await client.get(
        f"/api/v1/candidates/{body['candidate_id']}", headers=user_a.headers(org_a)
    )
    assert r.status_code == 404  # the placeholder was merged away
    c = await _candidate(client, user_a, org_a, existing["id"])
    assert [d["id"] for d in c["documents"]] == [body["document_id"]]
    assert [a["job_title"] for a in c["applications"]] == ["Backend Engineer"]
    assert c["full_name"] == "Jordan S."  # the recruiter-entered name is kept
    assert "Python" in c["skills"]


async def test_recruiter_corrections_win_and_persist(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_llm: FakeLLM
) -> None:
    body = (await upload(client, user_a, org_a)).json()
    await drain()
    url = f"/api/v1/candidates/{body['candidate_id']}"
    r = await client.patch(
        url,
        json={"headline": "Staff Engineer", "total_experience_years": 7, "skills": ["Go", "gRPC"]},
        headers=user_a.headers(org_a),
    )
    assert r.status_code == 200, r.text
    p = r.json()["profile"]
    assert (p["headline"]["value"], p["headline"]["source"]) == ("Staff Engineer", "recruiter")
    assert p["total_experience_years"]["value"] == 7
    assert r.json()["skills"] == ["Go", "gRPC"] and p["skills_source"] == "recruiter"

    # Re-parsing (new prompt/model) never overwrites a correction.
    await owner_sql("UPDATE documents SET ai_prompt_version = 'resume_parse/v0'")
    await requeue_parse(org_a, body["document_id"])
    await drain()
    assert len(fake_llm.calls) == 2
    c = await _candidate(client, user_a, org_a, body["candidate_id"])
    assert c["profile"]["headline"]["value"] == "Staff Engineer"
    assert c["skills"] == ["Go", "gRPC"]

    # Reset → the extracted value shows again.
    r = await client.patch(
        url, json={"reset": ["headline", "skills"]}, headers=user_a.headers(org_a)
    )
    p = r.json()["profile"]
    assert (p["headline"]["value"], p["headline"]["source"]) == ("Software Engineer", "extracted")
    assert "Python" in r.json()["skills"]
    # Audit: field names only.
    rows = await owner_sql("SELECT metadata::text FROM audit_logs WHERE action='candidate.updated'")
    assert all("Staff Engineer" not in m for (m,) in rows)


async def test_ai_off_still_extracts_text(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    body = (await upload(client, user_a, org_a, make_pdf("Riley Example\nSkills: Go"))).json()
    await drain()
    c = await _candidate(client, user_a, org_a, body["candidate_id"])
    assert c["documents"][0]["status"] == "parsed"
    assert c["profile"]["extraction"]["status"] == "ai_off"
    assert "Riley Example" in c["extracted_text"]


async def test_daily_processing_limit(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, monkeypatch: Any
) -> None:
    from app.core.config import settings

    monkeypatch.setattr(settings, "ORG_DAILY_PROCESSING_LIMIT", 1)
    assert (await upload(client, user_a, org_a, make_pdf("First Person resume"))).status_code == 202
    r = await upload(client, user_a, org_a, make_pdf("Second Person resume"))
    assert (r.status_code, r.json()["code"]) == (429, "daily_limit_reached")
