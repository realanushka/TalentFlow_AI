"""Regenerate docs/database-schema.md and docs/api-design.md from the code itself.

    python scripts/gen_reference_docs.py

The tables come from the SQLAlchemy models, the endpoints from FastAPI's OpenAPI
schema, so the reference docs can't drift from the code. Hand-written context
(tenancy rules, conventions) lives at the top of each generated file.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402
from sqlalchemy import CheckConstraint, Column, DateTime, Table, UniqueConstraint  # noqa: E402

DOCS = ROOT / "docs"


def _type(col: Column) -> str:  # type: ignore[type-arg]
    if isinstance(col.type, DateTime):
        return "timestamptz" if col.type.timezone else "timestamp"
    try:
        text = str(col.type)
    except Exception:
        text = type(col.type).__name__
    return text.replace("VARCHAR", "varchar").replace("TIMESTAMP", "timestamptz")


def _column_notes(col: Column) -> str:  # type: ignore[type-arg]
    notes = []
    if col.primary_key:
        notes.append("PK")
    for fk in col.foreign_keys:
        target = fk.target_fullname
        notes.append(f"→ `{target}`" + (f" ({fk.ondelete.lower()})" if fk.ondelete else ""))
    if col.unique:
        notes.append("unique")
    if col.index:
        notes.append("indexed")
    return ", ".join(notes)


def database_schema() -> str:
    out = [
        "# Database schema",
        "",
        "> **Generated** by `python scripts/gen_reference_docs.py` from the SQLAlchemy models.",
        "> Edit the models (and add an Alembic migration), not this file.",
        "",
        "PostgreSQL 16 with `pgvector`. Every primary key is a UUID. Every table with an",
        "`organization_id` column has **Row Level Security enabled and forced**, with the",
        "`tenant_isolation` policy `organization_id = app_current_org()`. The API connects as",
        "`talentflow_app` (no `BYPASSRLS`) and sets `app.org_id` per transaction after the",
        "membership check. Exceptions: `users` (global, no RLS) and `organizations`/`memberships`/",
        "`invitations`, whose policies also allow the signed-in user's own rows",
        "(migration `0003`). `audit_logs` is append-only for the app role (INSERT/SELECT).",
        "",
        "Two `SECURITY DEFINER` functions are the only way to act across organizations, and each",
        "does one thing: `claim_processing_job()` (worker queue claim, `0004`) and",
        "`enqueue_retention_purges()` (queue retention purges, `0006`).",
        "",
        "## Tables",
        "",
    ]
    tables: list[Table] = sorted(Base.metadata.tables.values(), key=lambda t: t.name)
    out.append(", ".join(f"[`{t.name}`](#{t.name.replace('_', '-')})" for t in tables))
    out.append("")
    for table in tables:
        rls = "RLS ✅" if "organization_id" in table.c else "global (no organization)"
        out += [f"### {table.name}", "", f"_{rls}_", ""]
        out += ["| Column | Type | Null | Notes |", "|---|---|---|---|"]
        for col in table.columns:
            out.append(
                f"| `{col.name}` | {_type(col)} | {'yes' if col.nullable else 'no'}"
                f" | {_column_notes(col)} |"
            )
        extras = []
        for c in table.constraints:
            if isinstance(c, UniqueConstraint) and len(c.columns) > 1:
                extras.append(f"unique({', '.join(col.name for col in c.columns)})")
            if isinstance(c, CheckConstraint) and c.name and "retention" in str(c.name):
                extras.append(f"check: `{c.sqltext}`")
        for idx in table.indexes:
            if len(idx.expressions) > 1 or idx.unique:
                cols = ", ".join(str(e) for e in idx.expressions)
                extras.append(f"{'unique ' if idx.unique else ''}index `{idx.name}` ({cols})")
        if extras:
            out += ["", "Constraints and indexes: " + "; ".join(extras)]
        out.append("")
    return "\n".join(out)


def api_design() -> str:
    spec = app.openapi()
    out = [
        "# API design",
        "",
        "> **Generated** by `python scripts/gen_reference_docs.py` from FastAPI's OpenAPI schema.",
        "> Interactive docs with request/response bodies: `/docs` on a running backend.",
        "",
        "## Conventions",
        "",
        "- Base path `/api/v1`, JSON in and out (resume upload is `multipart/form-data`).",
        "- **Auth:** `Authorization: Bearer <Supabase access token>`, verified against the",
        "  project's JWKS. **Tenant:** `X-Org-Id: <organization id>` on organization-scoped calls;",
        "  it only *selects* an organization, and access comes from the membership row.",
        "- Another organization's ids always produce **404** (never 403), so their existence",
        "  isn't revealed. Missing permission in your own organization gives **403**.",
        "- Errors are RFC 7807 `application/problem+json` with a stable `code`, e.g.",
        '  `{"status": 409, "code": "stage_conflict", "title": "Conflict", "detail": "…"}`.',
        "  Validation errors (422) list field locations and messages, never the submitted values.",
        "- Long work (resume parsing, embeddings, match scoring) runs in the background queue;",
        "  poll `GET /documents/{id}/status` or `GET /applications/{id}/match`.",
        "- Stage moves send `expected_stage`: a stale screen gets **409** instead of overwriting.",
        "- Rate limits (per user, **429** with `Retry-After`): uploads 30/min, AI endpoints",
        "  10/min, invitations 20/hour. Resume processing is also capped per organization per day.",
        "- Lists use `limit`/`offset`; the audit log uses an opaque `cursor`.",
        "",
        "## Permissions",
        "",
        "| Role | Can |",
        "|---|---|",
        "| viewer | read jobs, candidates, pipeline, matches, analytics, team |",
        "| recruiter | + create/edit jobs, upload and correct candidates, move stages, notes,"
        " AI actions |",
        "| admin | + manage team and invitations, delete candidates, read the audit log |",
        "| owner | + organization settings (name, retention) |",
        "",
        "## Endpoints",
        "",
    ]
    by_tag: dict[str, list[tuple[str, str, str]]] = {}
    for path, methods in spec["paths"].items():
        for method, op in methods.items():
            tag = (op.get("tags") or ["other"])[0]
            summary = (op.get("description") or op.get("summary") or "").strip().split("\n")[0]
            by_tag.setdefault(tag, []).append((method.upper(), path, summary))
    for tag in sorted(by_tag):
        out += [f"### {tag}", "", "| Method | Path | Notes |", "|---|---|---|"]
        for method, path, summary in sorted(by_tag[tag], key=lambda r: (r[1], r[0])):
            out.append(f"| `{method}` | `{path}` | {summary.replace('|', '/')} |")
        out.append("")
    return "\n".join(out)


def main() -> None:
    (DOCS / "database-schema.md").write_text(database_schema() + "\n", encoding="utf-8")
    (DOCS / "api-design.md").write_text(api_design() + "\n", encoding="utf-8")
    print("Wrote docs/database-schema.md and docs/api-design.md")


if __name__ == "__main__":
    main()
