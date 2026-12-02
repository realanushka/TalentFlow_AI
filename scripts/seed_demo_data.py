"""Create a realistic demo organization from SYNTHETIC data only (Step 51).

    python scripts/seed_demo_data.py --owner-email you@example.com
    python scripts/seed_demo_data.py --owner-email you@example.com --org-name "Acme Demo"

What it builds, through the app's own services (same validation, RLS and AI pipeline):
- an organization owned by an EXISTING user (sign in to the app once first),
- 3 open jobs and 20 fictional candidates (scripts/labeled_data/pdfs), uploaded to the
  bucket and processed by the AI exactly like real uploads,
- applications moved through the pipeline according to the human labels, with dates
  spread over the last six weeks so analytics have something to show,
- notes and one AI interview kit.

Needs: the database, storage (SUPABASE_*) and, for parsed profiles, the AI key in
backend/.env. Every person and company in the data is fictional. Run from the project
root with the venv active.
"""

import argparse
import asyncio
import json
import random
import sys
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.ai.llm.factory import llm_configured  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.core.db import SessionLocal, set_rls_org, set_rls_user  # noqa: E402
from app.core.security import AuthUser  # noqa: E402
from app.core.tenancy import TenantContext  # noqa: E402
from app.models.enums import JobStatus, PipelineStage, Role  # noqa: E402
from app.services.documents.service import upload_resume  # noqa: E402
from app.services.interviews import service as interviews  # noqa: E402
from app.services.jobs.service import change_status, create_job  # noqa: E402
from app.services.organizations.service import create_organization  # noqa: E402
from app.services.pipeline import notes  # noqa: E402
from app.services.pipeline.service import create_application, move_stage  # noqa: E402
from app.storage.factory import get_storage  # noqa: E402
from app.workers.runner import run_once  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

DATA = ROOT / "scripts" / "labeled_data"
S = PipelineStage
# Where each human label ends up in the demo pipeline (a few variations for realism).
PATHS = {
    "strong": [
        [S.SCREENING, S.SHORTLISTED, S.INTERVIEW],
        [S.SCREENING, S.SHORTLISTED, S.INTERVIEW, S.OFFER],
        [S.SCREENING, S.SHORTLISTED, S.INTERVIEW, S.OFFER, S.HIRED],
    ],
    "moderate": [
        [S.SCREENING],
        [S.SCREENING, S.SHORTLISTED],
        [S.SCREENING, S.SHORTLISTED, S.INTERVIEW],
        [S.SCREENING, S.REJECTED],
    ],
    "limited": [[], [S.REJECTED], [S.SCREENING, S.REJECTED]],
}
REASONS = ["Required skills not evidenced for this role", "Candidate accepted another offer"]


def owner_engine():  # type: ignore[no-untyped-def]
    return create_async_engine(settings.migrations_database_url, poolclass=NullPool)


async def find_user(email: str) -> AuthUser:
    engine = owner_engine()
    try:
        async with engine.connect() as conn:
            row = (
                await conn.execute(
                    text("SELECT id, email FROM users WHERE lower(email) = lower(:e)"), {"e": email}
                )
            ).first()
    finally:
        await engine.dispose()
    if row is None:
        sys.exit(f"No user with email {email!r}. Sign in to the app once with it, then re-run.")
    return AuthUser(id=row[0], email=row[1])


async def drain(label: str) -> int:
    done = 0
    while await run_once():
        done += 1
        if done % 10 == 0:
            print(f"  {label}: {done} background jobs done…")
    return done


async def seed(owner_email: str, org_name: str, rng: random.Random) -> None:
    labels = json.loads((DATA / "labels.json").read_text(encoding="utf-8"))
    user = await find_user(owner_email)
    print(f"Owner: {user.email}")
    if not llm_configured():
        print("! AI is off (no LLM_PROVIDER): resumes will be stored and read, but not parsed.")

    # 1. Organization + jobs -----------------------------------------------------------
    async with SessionLocal() as session, session.begin():
        await set_rls_user(session, user.id, user.email)
        org = await create_organization(session, user, org_name)
        org_id = org.id
    ctx = TenantContext(user_id=user.id, org_id=org_id, role=Role.OWNER)
    print(f"Organization: {org_name} ({org_id})")

    job_ids: dict[str, uuid.UUID] = {}
    async with SessionLocal() as session, session.begin():
        await set_rls_user(session, user.id, user.email)
        await set_rls_org(session, org_id)
        for key, job in labels["jobs"].items():
            created = await create_job(
                session,
                ctx,
                {
                    "title": job["title"],
                    "department": "Engineering" if key != "j3" else "Analytics",
                    "location": "Remote",
                    "employment_type": "full_time",
                    "experience_min": job["experience_min"],
                    "experience_max": job["experience_max"],
                    "description": job["description"],
                    "required_skills": job["required"],
                    "preferred_skills": job["preferred"],
                },
            )
            await change_status(session, ctx, created.id, JobStatus.OPEN)
            job_ids[key] = created.id
    print(f"Jobs: {len(job_ids)} open")

    # 2. Upload each resume to the job where the human rated it best ---------------------
    rank = {"strong": 2, "moderate": 1, "limited": 0}
    best: dict[str, tuple[str, str]] = {}
    for pair in labels["match_labels"]:
        current = best.get(pair["resume"])
        if current is None or rank[pair["label"]] > rank[current[1]]:
            best[pair["resume"]] = (pair["job"], pair["label"])
    storage = get_storage()
    uploads: dict[str, tuple[uuid.UUID, str]] = {}  # resume → (application id, label)
    for resume in sorted(best):
        job_key, label = best[resume]
        async with SessionLocal() as session, session.begin():
            await set_rls_user(session, user.id, user.email)
            await set_rls_org(session, org_id)
            pdf = (DATA / "pdfs" / f"{resume}.pdf").read_bytes()
            result = await upload_resume(
                session,
                ctx,
                storage,
                data=pdf,
                filename=f"{resume}-resume.pdf",
                job_id=job_ids[job_key],
            )
            assert result.application_id is not None
            uploads[resume] = (result.application_id, label)
    print(f"Resumes uploaded: {len(uploads)}. Processing (AI parsing, embeddings, matches)…")
    await drain("processing")

    # 3. One candidate also applies to a second job ---------------------------------------
    async with SessionLocal() as session, session.begin():
        await set_rls_user(session, user.id, user.email)
        await set_rls_org(session, org_id)
        row = (
            await session.execute(
                text("SELECT candidate_id FROM applications WHERE id = :id"),
                {"id": uploads["r05"][0]},
            )
        ).first()
        if row is not None:
            extra = await create_application(session, ctx, job_ids["j2"], row[0])
            uploads["r05-j2"] = (extra.id, "moderate")
    await drain("matching")

    # 4. Move applications through the pipeline ------------------------------------------
    async with SessionLocal() as session, session.begin():
        await set_rls_user(session, user.id, user.email)
        await set_rls_org(session, org_id)
        for _resume, (app_id, label) in sorted(uploads.items()):
            path = rng.choice(PATHS[label])
            current = S.APPLIED
            for stage in path:
                reason = rng.choice(REASONS) if stage == S.REJECTED else None
                await move_stage(
                    session, ctx, app_id, to_stage=stage, expected_stage=current, reason=reason
                )
                current = stage
            if current in (S.SHORTLISTED, S.INTERVIEW, S.OFFER):
                await notes.add_note(
                    session, ctx, app_id, "Strong API experience; confirm availability. (demo note)"
                )
    print("Pipeline: stages, reasons and notes added")

    # 5. Spread dates over the last 6 weeks (so time-in-stage analytics are meaningful) ----
    engine = owner_engine()
    try:
        async with engine.begin() as conn:
            now = datetime.now(UTC)
            apps = (
                await conn.execute(
                    text("SELECT id, candidate_id FROM applications WHERE organization_id = :o"),
                    {"o": org_id},
                )
            ).all()
            for app_id, candidate_id in apps:
                events = (
                    await conn.execute(
                        text(
                            "SELECT id FROM stage_history WHERE application_id = :a"
                            " ORDER BY created_at, id"
                        ),
                        {"a": app_id},
                    )
                ).all()
                when = now - timedelta(days=rng.uniform(20, 42))
                start = when
                for (event_id,) in events:
                    await conn.execute(
                        text("UPDATE stage_history SET created_at = :t WHERE id = :id"),
                        {"t": when, "id": event_id},
                    )
                    last = when
                    when = when + timedelta(days=rng.uniform(1.5, 6))
                await conn.execute(
                    text(
                        "UPDATE applications SET created_at = :s, stage_changed_at = :l"
                        " WHERE id = :id"
                    ),
                    {"s": start, "l": last, "id": app_id},
                )
                await conn.execute(
                    text("UPDATE candidates SET created_at = LEAST(created_at, :s) WHERE id = :c"),
                    {"s": start, "c": candidate_id},
                )
    finally:
        await engine.dispose()
    print("Dates spread over the last six weeks")

    # 6. One AI interview kit --------------------------------------------------------------
    if llm_configured():
        async with SessionLocal() as session, session.begin():
            await set_rls_user(session, user.id, user.email)
            await set_rls_org(session, org_id)
            try:
                await interviews.generate(session, ctx, uploads["r07"][0])
                print("Interview kit generated for one candidate")
            except Exception as exc:  # demo extra: never fail the whole seed for it
                print(f"! Interview kit skipped ({type(exc).__name__})")

    print(f"\nDone. Sign in as {user.email} and switch to '{org_name}'.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner-email", required=True, help="an existing user (signed in once)")
    parser.add_argument("--org-name", default="Northwind Talent (demo)")
    parser.add_argument("--seed", type=int, default=7, help="random seed for stage paths/dates")
    args = parser.parse_args()
    asyncio.run(seed(args.owner_email, args.org_name, random.Random(args.seed)))


if __name__ == "__main__":
    main()
