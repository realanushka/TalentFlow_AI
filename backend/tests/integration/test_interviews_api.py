"""Step 40: interview questions: generate, edit, approve."""

import uuid

from httpx import AsyncClient

from app.ai.llm.fake import FakeLLM
from tests.conftest import ApiUser, add_member, new_user
from tests.factories import create_job, drain, upload


async def _application(client: AsyncClient, user: ApiUser, org: uuid.UUID) -> str:
    job = await create_job(client, user, org)
    body = (await upload(client, user, org, job_id=job["id"])).json()
    await drain()
    return str(body["application_id"])


async def test_generate_edit_approve(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_llm: FakeLLM
) -> None:
    app_id = await _application(client, user_a, org_a)
    h = user_a.headers(org_a)
    url = f"/api/v1/applications/{app_id}/interview-questions"

    empty = (await client.get(url, headers=h)).json()
    assert (empty["total_count"], empty["candidate_summary"]) == (0, None)

    kit = (await client.post(url, headers=h)).json()
    assert [g["competency"] for g in kit["groups"]] == ["API design", "PostgreSQL"]
    assert kit["total_count"] == 3 and kit["approved_count"] == 0
    assert kit["candidate_summary"] and kit["prompt_version"] == "interview_questions/v1"
    # The prompt carried no contact details.
    prompt = fake_llm.calls[-1]["prompt"]
    assert "jordan.sample@example.com" not in prompt and "Jordan Sample" not in prompt

    first = kit["groups"][0]["questions"][0]
    r = await client.post(f"/api/v1/interview-questions/{first['id']}/approve", json={}, headers=h)
    assert r.json()["approved"] is True
    second = kit["groups"][0]["questions"][1]
    r = await client.patch(
        f"/api/v1/interview-questions/{second['id']}",
        json={"question": "How do you write API docs others can use?"},
        headers=h,
    )
    assert (r.json()["edited"], r.json()["approved"]) == (True, False)
    third = kit["groups"][1]["questions"][0]
    assert (
        await client.delete(f"/api/v1/interview-questions/{third['id']}", headers=h)
    ).status_code == 204
    r = await client.post(
        f"{url}/custom",
        json={
            "competency": "Teamwork",
            "question": "Tell me about a code review you changed your mind in.",
        },
        headers=h,
    )
    assert r.status_code == 201 and r.json()["approved"] is True and r.json()["source"] == "human"

    # Regenerating keeps approved and edited questions, replaces untouched drafts.
    kit = (await client.post(url, headers=h)).json()
    questions = [q for g in kit["groups"] for q in g["questions"]]
    texts = [q["question"] for q in questions]
    assert (
        texts.count("How did you design the REST APIs in your last role?") == 2
    )  # approved + new draft
    assert "How do you write API docs others can use?" in texts
    assert kit["approved_count"] == 2


async def test_viewer_can_read_but_not_generate(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, fake_llm: FakeLLM
) -> None:
    app_id = await _application(client, user_a, org_a)
    viewer = new_user("viewer")
    await add_member(client, user_a, org_a, viewer, "viewer")
    url = f"/api/v1/applications/{app_id}/interview-questions"
    assert (await client.get(url, headers=viewer.headers(org_a))).status_code == 200
    assert (await client.post(url, headers=viewer.headers(org_a))).status_code == 403


async def test_generate_without_ai_is_503(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    app_id = await _application(client, user_a, org_a)
    r = await client.post(
        f"/api/v1/applications/{app_id}/interview-questions", headers=user_a.headers(org_a)
    )
    assert (r.status_code, r.json()["code"]) == (503, "ai_not_configured")
