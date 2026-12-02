"""Steps 21: job CRUD, status lifecycle, archive, skills."""

import uuid

from httpx import AsyncClient

from tests.conftest import ApiUser, add_member, owner_sql
from tests.factories import create_job


async def test_create_and_read_job(client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID) -> None:
    job = await create_job(
        client,
        user_a,
        org_a,
        required_skills=["Python", " postgresql ", "python"],  # duplicates collapse
        preferred_skills=["Docker", "PostgreSQL"],  # required wins over preferred
    )
    assert job["status"] == "draft"
    assert job["required_skills"] == ["postgresql", "Python"]  # first spelling kept, sorted
    assert job["preferred_skills"] == ["Docker"]
    assert job["applicant_count"] == 0

    r = await client.get(f"/api/v1/jobs/{job['id']}", headers=user_a.headers(org_a))
    assert r.status_code == 200
    assert r.json()["title"] == "Backend Engineer"

    actions = [row[0] for row in await owner_sql("SELECT action FROM audit_logs")]
    assert "job.created" in actions


async def test_update_keeps_and_changes_skills(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    job = await create_job(client, user_a, org_a)
    r = await client.patch(
        f"/api/v1/jobs/{job['id']}",
        json={"title": "Senior Backend Engineer", "required_skills": ["Python", "Kubernetes"]},
        headers=user_a.headers(org_a),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["title"] == "Senior Backend Engineer"
    assert body["required_skills"] == ["Kubernetes", "Python"]
    assert body["preferred_skills"] == ["Docker"]  # untouched
    assert body["department"] == "Engineering"  # not sent = not changed


async def test_invalid_experience_range(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    r = await client.post(
        "/api/v1/jobs",
        json={"title": "QA Engineer", "experience_min": 8, "experience_max": 2},
        headers=user_a.headers(org_a),
    )
    assert r.status_code == 422


async def test_status_lifecycle(client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID) -> None:
    job = await create_job(client, user_a, org_a)
    url, h = f"/api/v1/jobs/{job['id']}/status", user_a.headers(org_a)

    r = await client.patch(url, json={"status": "paused"}, headers=h)
    assert (r.status_code, r.json()["code"]) == (409, "invalid_transition")  # draft can't pause

    for status in ("open", "paused", "open", "closed", "open"):
        r = await client.patch(url, json={"status": status}, headers=h)
        assert r.status_code == 200, (status, r.text)
        assert r.json()["status"] == status


async def test_archive_hides_job_from_list(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    job = await create_job(client, user_a, org_a)
    h = user_a.headers(org_a)
    assert (await client.post(f"/api/v1/jobs/{job['id']}/archive", headers=h)).status_code == 200

    listed = (await client.get("/api/v1/jobs", headers=h)).json()
    assert listed == []
    listed = (await client.get("/api/v1/jobs?include_archived=true", headers=h)).json()
    assert [j["id"] for j in listed] == [job["id"]]

    r = await client.patch(f"/api/v1/jobs/{job['id']}/status", json={"status": "open"}, headers=h)
    assert r.json()["code"] == "job_archived"
    assert (await client.post(f"/api/v1/jobs/{job['id']}/restore", headers=h)).status_code == 200


async def test_search_and_filter(client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID) -> None:
    h = user_a.headers(org_a)
    a = await create_job(client, user_a, org_a, title="Data Analyst", department="Analytics")
    await create_job(client, user_a, org_a, title="Frontend Developer")
    await client.patch(f"/api/v1/jobs/{a['id']}/status", json={"status": "open"}, headers=h)

    by_text = (await client.get("/api/v1/jobs?q=analy", headers=h)).json()
    assert [j["title"] for j in by_text] == ["Data Analyst"]
    by_status = (await client.get("/api/v1/jobs?status=open", headers=h)).json()
    assert [j["title"] for j in by_status] == ["Data Analyst"]
    # LIKE wildcards in user input are treated literally.
    assert (await client.get("/api/v1/jobs?q=%25", headers=h)).json() == []


async def test_viewer_can_read_but_not_write(
    client: AsyncClient, user_a: ApiUser, user_b: ApiUser, org_a: uuid.UUID
) -> None:
    job = await create_job(client, user_a, org_a)
    await add_member(client, user_a, org_a, user_b, "viewer")
    h = user_b.headers(org_a)
    assert (await client.get(f"/api/v1/jobs/{job['id']}", headers=h)).status_code == 200
    r = await client.post("/api/v1/jobs", json={"title": "Nope Job"}, headers=h)
    assert r.status_code == 403
    r = await client.patch(f"/api/v1/jobs/{job['id']}", json={"title": "Changed"}, headers=h)
    assert r.status_code == 403
