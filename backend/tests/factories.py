"""Helpers to create synthetic test data quickly. No real people, ever."""

import uuid
from typing import Any

import pymupdf
from httpx import AsyncClient, Response

from app.workers import runner
from tests.conftest import ApiUser

SAMPLE_RESUME = """Jordan Sample
Backend Engineer · jordan.sample@example.com
Skills: Python, FastAPI, PostgreSQL, Docker
Experience: Software Engineer at Example Corp (2019 - 2024)
Built REST APIs and data pipelines for a logistics platform.
"""


async def drain(limit: int = 100) -> int:
    """Run the worker until the queue is empty (follow-up jobs included). Returns the count."""
    done = 0
    while done < limit and await runner.run_once():
        done += 1
    assert done < limit, "queue never emptied (a task keeps re-queueing itself?)"
    return done


def make_pdf(text: str = SAMPLE_RESUME, pages: int = 1) -> bytes:
    """A real, text-based PDF generated in memory."""
    doc = pymupdf.open()
    for i in range(pages):
        page = doc.new_page()
        page.insert_text((72, 72), f"{text}\n(page {i + 1})", fontsize=11)
    data: bytes = doc.tobytes()
    doc.close()
    return data


def make_scanned_pdf() -> bytes:
    """A valid PDF with no text layer (like a scanned image)."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.draw_rect(pymupdf.Rect(50, 50, 300, 300), color=(0, 0, 0), fill=(0.5, 0.5, 0.5))
    data: bytes = doc.tobytes()
    doc.close()
    return data


async def create_job(
    client: AsyncClient, user: ApiUser, org: uuid.UUID, **overrides: Any
) -> dict[str, Any]:
    body = {
        "title": "Backend Engineer",
        "department": "Engineering",
        "location": "Remote",
        "employment_type": "full_time",
        "experience_min": 2,
        "experience_max": 6,
        "description": "Build APIs.",
        "required_skills": ["Python", "PostgreSQL"],
        "preferred_skills": ["Docker"],
        **overrides,
    }
    r = await client.post("/api/v1/jobs", json=body, headers=user.headers(org))
    assert r.status_code == 201, r.text
    return dict(r.json())


async def upload(
    client: AsyncClient,
    user: ApiUser,
    org: uuid.UUID,
    data: bytes | None = None,
    *,
    filename: str = "Jordan Sample Resume.pdf",
    job_id: str | None = None,
) -> Response:
    files = {"file": (filename, data if data is not None else make_pdf(), "application/pdf")}
    form = {"job_id": job_id} if job_id else None
    return await client.post(
        "/api/v1/documents/upload", files=files, data=form, headers=user.headers(org)
    )


async def create_candidate(
    client: AsyncClient, user: ApiUser, org: uuid.UUID, name: str = "Sam Example", **extra: Any
) -> dict[str, Any]:
    r = await client.post(
        "/api/v1/candidates", json={"full_name": name, **extra}, headers=user.headers(org)
    )
    assert r.status_code == 201, r.text
    return dict(r.json())


async def create_application(
    client: AsyncClient, user: ApiUser, org: uuid.UUID, job_id: str, candidate_id: str
) -> dict[str, Any]:
    r = await client.post(
        "/api/v1/applications",
        json={"job_id": job_id, "candidate_id": candidate_id},
        headers=user.headers(org),
    )
    assert r.status_code == 201, r.text
    return dict(r.json())
