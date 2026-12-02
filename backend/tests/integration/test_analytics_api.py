"""Step 41: analytics numbers match a hand count; small samples are withheld."""

import uuid
from typing import Any

from httpx import AsyncClient

from tests.conftest import ApiUser, add_member, new_user
from tests.factories import create_application, create_candidate, create_job


async def _move(
    client: AsyncClient, user: ApiUser, org: uuid.UUID, app_id: str, path: list[str]
) -> None:
    current = "applied"
    for stage in path:
        body: dict[str, Any] = {"to_stage": stage, "expected_stage": current}
        if stage in ("rejected", "withdrawn"):
            body["reason"] = "Not a fit for this role"
        r = await client.patch(
            f"/api/v1/applications/{app_id}/stage", json=body, headers=user.headers(org)
        )
        assert r.status_code == 200, r.text
        current = stage


def _metrics(body: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {m["key"]: m for m in body["metrics"]}


async def test_overview_matches_hand_count(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    h = user_a.headers(org_a)
    job1 = await create_job(client, user_a, org_a, title="Backend Engineer")
    job2 = await create_job(client, user_a, org_a, title="Data Analyst")
    await client.patch(f"/api/v1/jobs/{job1['id']}/status", json={"status": "open"}, headers=h)
    paths = [
        ["screening", "interview", "offer", "hired"],
        ["screening", "interview", "offer"],
        ["screening", "interview", "rejected"],
        ["screening", "interview"],
        ["screening", "interview", "offer", "hired"],
        ["rejected"],
        [],
    ]
    for i, path in enumerate(paths):
        cand = await create_candidate(client, user_a, org_a, f"Person {i}")
        job = job1 if i < 5 else job2
        app = await create_application(client, user_a, org_a, job["id"], cand["id"])
        await _move(client, user_a, org_a, app["id"], path)

    r = await client.get("/api/v1/analytics/overview", headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    m = _metrics(body)
    assert m["open_jobs"]["value"] == 1
    assert m["applicants"]["value"] == 7
    assert m["active_applicants"]["value"] == 3  # offer, interview, applied
    assert m["hires"]["value"] == 2
    # 5 reached interview; 3 of them reached offer/hired → 60%.
    assert (m["interview_to_offer"]["value"], m["interview_to_offer"]["sample_size"]) == (60.0, 5)
    # Only 2 hires: below the minimum sample → withheld.
    assert m["avg_days_to_hire"]["insufficient_data"] is True
    assert m["avg_days_to_hire"]["value"] is None
    by_stage = {s["stage"]: s["count"] for s in body["by_stage"]}
    assert by_stage == {
        "applied": 1,
        "screening": 0,
        "shortlisted": 0,
        "interview": 1,
        "offer": 1,
        "hired": 2,
        "rejected": 2,
        "withdrawn": 0,
    }
    per_job = {j["title"]: j["count"] for j in body["per_job"]}
    assert per_job == {"Backend Engineer": 5, "Data Analyst": 2}
    stage_time = {s["stage"]: s for s in body["time_in_stage"]}
    assert stage_time["applied"]["sample_size"] == 6  # 6 applications left "applied"
    assert stage_time["applied"]["insufficient_data"] is False
    assert stage_time["offer"]["sample_size"] == 2 and stage_time["offer"]["insufficient_data"]
    assert all(metric["definition"] for metric in body["metrics"])


async def test_viewer_can_read_analytics(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    viewer = new_user("viewer")
    await add_member(client, user_a, org_a, viewer, "viewer")
    r = await client.get("/api/v1/analytics/overview", headers=viewer.headers(org_a))
    assert r.status_code == 200
    assert _metrics(r.json())["interview_to_offer"]["insufficient_data"] is True
