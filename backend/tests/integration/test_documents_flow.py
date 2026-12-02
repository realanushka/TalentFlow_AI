"""Steps 23–26: upload → private storage → queue → worker → text extracted."""

import uuid
from typing import Any

import pytest
from httpx import AsyncClient

from app.core.config import settings
from app.storage.memory import InMemoryStorage
from app.workers import runner
from app.workers.tasks import TASKS
from app.workers.tasks.base import TaskSpec
from tests.conftest import ApiUser, owner_sql
from tests.factories import create_job, drain, make_pdf, make_scanned_pdf, upload


async def _status(
    client: AsyncClient, user: ApiUser, org: uuid.UUID, doc_id: str
) -> dict[str, Any]:
    r = await client.get(f"/api/v1/documents/{doc_id}/status", headers=user.headers(org))
    assert r.status_code == 200
    return dict(r.json())


async def test_upload_to_parsed(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, storage: InMemoryStorage
) -> None:
    job = await create_job(client, user_a, org_a)
    r = await upload(client, user_a, org_a, job_id=job["id"])
    assert r.status_code == 202, r.text
    body = r.json()
    assert body["status"] == "uploaded"
    assert body["duplicate"] is False
    assert body["application_id"]  # uploading to a job also creates the application

    # Stored privately under the organization's prefix.
    expected = f"org/{org_a}/candidates/{body['candidate_id']}/{body['document_id']}.pdf"
    assert list(storage.objects) == [expected]

    # The worker picks it up: uploaded → processing → parsed (plus follow-up jobs).
    assert await drain() >= 1
    status = await _status(client, user_a, org_a, body["document_id"])
    assert status["status"] == "parsed"
    assert status["page_count"] == 1
    assert await runner.run_once() is False  # queue empty

    candidate = (
        await client.get(
            f"/api/v1/candidates/{body['candidate_id']}", headers=user_a.headers(org_a)
        )
    ).json()
    assert "Jordan Sample" in candidate["extracted_text"]
    # AI is off in this test: the name comes from the file name.
    assert candidate["display_name"] == "Jordan Sample Resume"
    assert candidate["profile"]["extraction"]["status"] == "ai_off"
    assert [a["job_title"] for a in candidate["applications"]] == ["Backend Engineer"]


async def test_duplicate_upload_is_reused(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, storage: InMemoryStorage
) -> None:
    pdf = make_pdf()
    first = (await upload(client, user_a, org_a, pdf)).json()
    second = await upload(client, user_a, org_a, pdf, filename="renamed.pdf")
    assert second.status_code == 202
    assert second.json()["duplicate"] is True
    assert second.json()["document_id"] == first["document_id"]
    assert len(storage.objects) == 1
    rows = await owner_sql("SELECT count(*) FROM processing_jobs WHERE type = 'parse_document'")
    assert rows == [(1,)]  # processed once


async def test_duplicate_upload_to_new_job_adds_application(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    pdf = make_pdf()
    job1 = await create_job(client, user_a, org_a, title="Job One")
    job2 = await create_job(client, user_a, org_a, title="Job Two")
    first = (await upload(client, user_a, org_a, pdf, job_id=job1["id"])).json()
    second = (await upload(client, user_a, org_a, pdf, job_id=job2["id"])).json()
    assert second["duplicate"] is True
    assert second["application_id"] != first["application_id"]


@pytest.mark.parametrize(
    ("data", "filename", "status", "code"),
    [
        (b"MZ\x90\x00 fake exe", "resume.pdf", 422, "not_a_pdf"),
        (make_pdf(), "resume.docx", 422, "unsupported_file_type"),
    ],
)
async def test_rejected_uploads_store_nothing(
    client: AsyncClient,
    user_a: ApiUser,
    org_a: uuid.UUID,
    storage: InMemoryStorage,
    data: bytes,
    filename: str,
    status: int,
    code: str,
) -> None:
    r = await upload(client, user_a, org_a, data, filename=filename)
    assert (r.status_code, r.json()["code"]) == (status, code)
    assert storage.objects == {}
    assert await owner_sql("SELECT count(*) FROM documents") == [(0,)]


async def test_oversized_upload(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "MAX_UPLOAD_MB", 0)
    r = await upload(client, user_a, org_a)
    assert (r.status_code, r.json()["code"]) == (413, "file_too_large")


async def test_scanned_pdf_fails_clearly(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    body = (await upload(client, user_a, org_a, make_scanned_pdf(), filename="scan.pdf")).json()
    await runner.run_once()
    status = await _status(client, user_a, org_a, body["document_id"])
    assert (status["status"], status["error_code"]) == ("failed", "no_text_layer")
    rows = await owner_sql("SELECT status, attempts FROM processing_jobs")
    assert rows == [("failed", 1)]  # permanent: no pointless retries


async def test_failing_task_retries_then_fails(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A temporary error (e.g. storage down) is retried with backoff, then marked failed."""
    body = (await upload(client, user_a, org_a)).json()

    async def boom(*_: object) -> None:
        raise ConnectionError("storage unreachable at 10.0.0.1 for jane@example.com")

    original = TASKS["parse_document"]
    monkeypatch.setitem(
        TASKS,
        "parse_document",
        TaskSpec(run=boom, on_start=original.on_start, on_failure=original.on_failure),
    )
    for expected_attempt in (1, 2, 3):
        assert await runner.run_once() is True
        rows = await owner_sql("SELECT status, attempts, last_error FROM processing_jobs")
        status, attempts, last_error = rows[0]
        assert attempts == expected_attempt
        assert last_error == "ConnectionError"  # type only: the message had PII
        assert status == ("queued" if expected_attempt < 3 else "failed")

    assert await runner.run_once() is False
    status = await _status(client, user_a, org_a, body["document_id"])
    assert (status["status"], status["error_code"]) == ("failed", "ConnectionError")


def test_retry_delay_grows_exponentially(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "WORKER_RETRY_BASE_SECONDS", 10.0)
    assert [runner.retry_delay(n) for n in (1, 2, 3)] == [10.0, 20.0, 40.0]


async def test_signed_url_is_short_lived_and_audited(
    client: AsyncClient, user_a: ApiUser, org_a: uuid.UUID
) -> None:
    body = (await upload(client, user_a, org_a)).json()
    r = await client.get(
        f"/api/v1/documents/{body['document_id']}/url", headers=user_a.headers(org_a)
    )
    assert r.status_code == 200
    assert r.json()["expires_in"] <= 300
    assert r.json()["url"].startswith(f"memory://org/{org_a}/")
    actions = [row[0] for row in await owner_sql("SELECT action FROM audit_logs")]
    assert "document.accessed" in actions and "document.uploaded" in actions


async def test_worker_keeps_organizations_apart(
    client: AsyncClient, user_a: ApiUser, user_b: ApiUser, org_a: uuid.UUID, org_b: uuid.UUID
) -> None:
    """One worker processes both orgs' jobs, each inside its own organization context."""
    a = (await upload(client, user_a, org_a, make_pdf("Alice Example resume text here"))).json()
    b = (await upload(client, user_b, org_b, make_pdf("Bob Example resume text here"))).json()
    await drain()
    assert (await _status(client, user_a, org_a, a["document_id"]))["status"] == "parsed"
    assert (await _status(client, user_b, org_b, b["document_id"]))["status"] == "parsed"
