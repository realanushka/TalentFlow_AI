"""Step 27: candidates (manual create, dedupe by email, search, edit)."""

import uuid

from httpx import AsyncClient

from app.workers import runner
from tests.conftest import ApiUser, owner_sql
from tests.factories import create_application, create_candidate, create_job, upload


async def test_create_and_dedupe_by_email(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    await create_candidate(client, user_a, org_a, "Casey Example", email="Casey@Example.com")
    r = await client.post(
        "/api/v1/candidates",
        json={"full_name": "Casey Again", "email": "casey@example.com"},
        headers=user_a.headers(org_a),
    )
    assert (r.status_code, r.json()["code"]) == (409, "candidate_exists")


async def test_same_email_allowed_in_another_org(
    client: AsyncClient, user_a: ApiUser, user_b: ApiUser, org_a: uuid.UUID, org_b: uuid.UUID
) -> None:
    await create_candidate(client, user_a, org_a, "Casey Example", email="casey@example.com")
    await create_candidate(client, user_b, org_b, "Casey Example", email="casey@example.com")


async def test_search(client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID) -> None:
    h = user_a.headers(org_a)
    job = await create_job(client, user_a, org_a)
    morgan = await create_candidate(
        client, user_a, org_a, "Morgan Example", email="morgan@example.com"
    )
    await create_candidate(client, user_a, org_a, "Taylor Example")
    await create_application(client, user_a, org_a, job["id"], morgan["id"])
    await upload(client, user_a, org_a, filename="Priya Uploaded CV.pdf")

    async def names(query: str) -> list[str]:
        return [
            c["display_name"]
            for c in (await client.get(f"/api/v1/candidates?{query}", headers=h)).json()
        ]

    assert await names("q=morgan") == ["Morgan Example"]
    assert await names("q=MORGAN%40example") == ["Morgan Example"]  # email
    assert await names("q=priya") == ["Priya Uploaded CV"]  # file name, before AI parsing
    assert await names(f"job_id={job['id']}") == ["Morgan Example"]
    assert await names("stage=applied") == ["Morgan Example"]
    assert len(await names("")) == 3


async def test_detail_and_update(client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID) -> None:
    body = (await upload(client, user_a, org_a)).json()
    await runner.run_once()
    url = f"/api/v1/candidates/{body['candidate_id']}"
    r = await client.patch(
        url,
        json={"full_name": "Jordan Sample", "email": "jordan@example.com"},
        headers=user_a.headers(org_a),
    )
    assert r.status_code == 200
    detail = r.json()
    assert detail["display_name"] == "Jordan Sample"
    assert detail["documents"][0]["status"] == "parsed"
    assert detail["extracted_text"]

    # The audit log records which fields changed, never the personal values.
    meta = await owner_sql(
        "SELECT metadata::text FROM audit_logs WHERE action = 'candidate.updated'"
    )
    assert "email,full_name" in meta[0][0]
    assert "jordan@example.com" not in meta[0][0]


async def test_unknown_candidate_is_404(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    r = await client.get(f"/api/v1/candidates/{uuid.uuid4()}", headers=user_a.headers(org_a))
    assert (r.status_code, r.json()["code"]) == (404, "not_found")
