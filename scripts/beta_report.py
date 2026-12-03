"""Beta report (Step 55/57): how far testers get, how often they come back, and what the AI
costs. Reads across ALL organizations with the database OWNER login, so only the product
team runs it (never part of the app).

    python scripts/beta_report.py                      # last 30 days, on screen
    python scripts/beta_report.py --days 7             # last week
    python scripts/beta_report.py --save               # also docs/beta/reports/<date>.md
    python scripts/beta_report.py --feedback           # also write feedback text to beta_private/
    python scripts/beta_report.py --price-in 0.10 --price-out 0.40   # $ per 1M tokens

Demo organizations (name contains "demo") are left out unless --include-demo. Saved reports
show "Org 1, Org 2…" instead of names, and never contain feedback text: that goes to the
git-ignored beta_private/ folder because testers may write personal details in it.

Against production: set MIGRATIONS_DATABASE_URL (and DATABASE_URL) for this PowerShell
session to the production owner connection first (see docs/deployment.md step 2).
"""

import argparse
import asyncio
import statistics
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import settings  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402


def pct(part: float, whole: float) -> str:
    return f"{100 * part / whole:.0f}%" if whole else "—"


def quantiles(values: list[float]) -> tuple[str, str]:
    """(p50, p95) as text; '—' when there is too little data to mean anything."""
    if len(values) < 2:
        return ("—", "—") if not values else (f"{values[0]:.1f}", "—")
    cuts = statistics.quantiles(values, n=20, method="inclusive")
    return f"{statistics.median(values):.1f}", f"{cuts[18]:.1f}"


async def rows(conn: AsyncConnection, sql: str, **params: Any) -> list[Any]:
    return list((await conn.execute(text(sql), params)).all())


async def build(days: int, include_demo: bool, price_in: float, price_out: float) -> dict[str, Any]:
    since = datetime.now(UTC) - timedelta(days=days)
    engine = create_async_engine(settings.migrations_database_url, poolclass=NullPool)
    try:
        async with engine.connect() as conn:
            demo_filter = "" if include_demo else "AND o.name NOT ILIKE '%demo%'"
            orgs = await rows(
                conn,
                f"SELECT o.id, o.name, o.created_at FROM organizations o WHERE true {demo_filter}"
                " ORDER BY o.created_at",
            )
            org_ids = [o[0] for o in orgs]
            p = {"orgs": org_ids, "since": since}

            async def per_org(sql: str) -> dict[Any, int]:
                return {r[0]: int(r[1]) for r in await rows(conn, sql, **p)}

            members = await per_org(
                "SELECT organization_id, count(*) FROM memberships"
                " WHERE organization_id = ANY(:orgs) GROUP BY 1"
            )
            jobs = await per_org(
                "SELECT organization_id, count(*) FROM jobs WHERE organization_id = ANY(:orgs)"
                " AND created_at >= :since GROUP BY 1"
            )
            uploaded = await per_org(
                "SELECT organization_id, count(*) FROM documents WHERE organization_id = ANY(:orgs)"
                " AND created_at >= :since GROUP BY 1"
            )
            parsed = await per_org(
                "SELECT organization_id, count(*) FROM documents WHERE organization_id = ANY(:orgs)"
                " AND created_at >= :since AND status = 'parsed' GROUP BY 1"
            )
            viewed = await per_org(
                "SELECT organization_id, count(*) FROM usage_events"
                " WHERE organization_id = ANY(:orgs)"
                " AND created_at >= :since AND event = 'match.viewed' GROUP BY 1"
            )
            moved = await per_org(
                "SELECT organization_id, count(*) FROM stage_history"
                " WHERE organization_id = ANY(:orgs) AND created_at >= :since"
                " AND from_stage IS NOT NULL AND actor_id IS NOT NULL"
                " GROUP BY 1"
            )
            feedback = await per_org(
                "SELECT organization_id, count(*) FROM feedback WHERE organization_id = ANY(:orgs)"
                " AND created_at >= :since GROUP BY 1"
            )

            # Users reaching each funnel step (a person, not an organization, does the work).
            async def users(sql: str) -> set[Any]:
                return {r[0] for r in await rows(conn, sql, **p) if r[0] is not None}

            u_job = await users(
                "SELECT DISTINCT created_by FROM jobs WHERE organization_id = ANY(:orgs)"
                " AND created_at >= :since"
            )
            u_upload = await users(
                "SELECT DISTINCT uploaded_by FROM documents WHERE organization_id = ANY(:orgs)"
                " AND created_at >= :since"
            )
            u_parsed = await users(
                "SELECT DISTINCT uploaded_by FROM documents WHERE organization_id = ANY(:orgs)"
                " AND created_at >= :since AND status = 'parsed'"
            )
            u_view = await users(
                "SELECT DISTINCT user_id FROM usage_events WHERE organization_id = ANY(:orgs)"
                " AND created_at >= :since AND event = 'match.viewed'"
            )
            u_move = await users(
                "SELECT DISTINCT actor_id FROM stage_history WHERE organization_id = ANY(:orgs)"
                " AND created_at >= :since AND from_stage IS NOT NULL"
            )

            # Repeat usage: distinct days on which each person did anything recorded.
            active_days = {
                r[0]: int(r[1])
                for r in await rows(
                    conn,
                    "SELECT actor, count(DISTINCT day) FROM ("
                    "  SELECT actor_id AS actor, created_at::date AS day FROM audit_logs"
                    "   WHERE organization_id = ANY(:orgs) AND created_at >= :since"
                    "  UNION ALL"
                    "  SELECT user_id, created_at::date FROM usage_events"
                    "   WHERE organization_id = ANY(:orgs) AND created_at >= :since"
                    ") a WHERE actor IS NOT NULL GROUP BY actor",
                    **p,
                )
            }

            failures = await rows(
                conn,
                "SELECT coalesce(error_code, 'unknown'), count(*) FROM documents"
                " WHERE organization_id = ANY(:orgs) AND created_at >= :since AND status = 'failed'"
                " GROUP BY 1 ORDER BY 2 DESC",
                **p,
            )
            upload_to_parsed = [
                float(r[0])
                for r in await rows(
                    conn,
                    "SELECT extract(epoch FROM updated_at - created_at) FROM documents"
                    " WHERE organization_id = ANY(:orgs) AND created_at >= :since"
                    " AND status = 'parsed'",
                    **p,
                )
            ]
            ai = await rows(
                conn,
                "SELECT props->>'purpose', props->>'model', (props->>'input_tokens')::int,"
                " (props->>'output_tokens')::int, (props->>'ms')::int, (props->>'ok')::boolean"
                " FROM usage_events WHERE organization_id = ANY(:orgs) AND created_at >= :since"
                " AND event = 'ai.call'",
                **p,
            )
            feedback_by_category = await rows(
                conn,
                "SELECT category, count(*) FROM feedback WHERE organization_id = ANY(:orgs)"
                " AND created_at >= :since GROUP BY 1 ORDER BY 2 DESC",
                **p,
            )
            feedback_items = await rows(
                conn,
                "SELECT f.created_at, o.name, f.category, f.rating, f.page, f.message"
                " FROM feedback f JOIN organizations o ON o.id = f.organization_id"
                " WHERE f.organization_id = ANY(:orgs) AND f.created_at >= :since"
                " ORDER BY f.category, f.created_at",
                **p,
            )
    finally:
        await engine.dispose()

    ai_summary = []
    for purpose in sorted({a[0] for a in ai}):
        calls = [a for a in ai if a[0] == purpose]
        ok = [a for a in calls if a[5]]
        tin = sum(a[2] for a in calls)
        tout = sum(a[3] for a in calls)
        p50, p95 = quantiles([a[4] / 1000 for a in ok])
        ai_summary.append(
            {
                "purpose": purpose,
                "calls": len(calls),
                "failed": len(calls) - len(ok),
                "avg_in": round(tin / len(calls)) if calls else 0,
                "avg_out": round(tout / len(calls)) if calls else 0,
                "cost": (tin * price_in + tout * price_out) / 1_000_000,
                "p50": p50,
                "p95": p95,
                "models": sorted({a[1] for a in calls}),
            }
        )
    parse_cost = next((a["cost"] for a in ai_summary if a["purpose"] == "resume_parse"), 0.0)
    total_parsed = sum(parsed.values())
    return {
        "days": days,
        "since": since,
        "orgs": [
            {
                "id": o[0],
                "name": o[1],
                "label": f"Org {i}",
                "created": o[2],
                "members": members.get(o[0], 0),
                "jobs": jobs.get(o[0], 0),
                "uploaded": uploaded.get(o[0], 0),
                "parsed": parsed.get(o[0], 0),
                "viewed": viewed.get(o[0], 0),
                "moved": moved.get(o[0], 0),
                "feedback": feedback.get(o[0], 0),
            }
            for i, o in enumerate(orgs, start=1)
        ],
        "funnel": [
            ("Created a job", len(u_job)),
            ("Uploaded a resume", len(u_upload)),
            ("Got a parsed resume", len(u_parsed)),
            ("Viewed a match explanation", len(u_view)),
            ("Moved a candidate's stage", len(u_move)),
        ],
        "active_users": len(active_days),
        "returning_users": sum(1 for d in active_days.values() if d >= 2),
        "median_active_days": statistics.median(active_days.values()) if active_days else 0,
        "uploaded": sum(uploaded.values()),
        "parsed": total_parsed,
        "failures": failures,
        "upload_to_parsed": quantiles(upload_to_parsed),
        "ai": ai_summary,
        "cost_per_parsed_resume": parse_cost / total_parsed if total_parsed else None,
        "prices": (price_in, price_out),
        "feedback_by_category": feedback_by_category,
        "feedback_items": feedback_items,
    }


def render(r: dict[str, Any], *, anonymize: bool) -> str:
    out = [
        f"# Beta report: last {r['days']} days",
        "",
        f"_Generated {datetime.now(UTC):%Y-%m-%d %H:%M} UTC · since {r['since']:%Y-%m-%d} ·"
        f" {len(r['orgs'])} organizations (demo excluded unless requested)_",
        "",
        "## Funnel (people)",
        "",
        "| Step | People | Of those who created a job |",
        "|---|---|---|",
    ]
    first = r["funnel"][0][1]
    for step, n in r["funnel"]:
        out.append(f"| {step} | {n} | {pct(n, first)} |")
    out += [
        "",
        f"**Repeat usage:** {r['returning_users']} of {r['active_users']} active people came back"
        f" on 2+ different days ({pct(r['returning_users'], r['active_users'])}); median"
        f" {r['median_active_days']} active days per person.",
        "",
        "## Organizations",
        "",
        "| Organization | Members | Jobs | Resumes up / parsed | Matches viewed | Stage moves"
        " | Feedback |",
        "|---|---|---|---|---|---|---|",
    ]
    for o in r["orgs"]:
        name = o["label"] if anonymize else o["name"]
        out.append(
            f"| {name} | {o['members']} | {o['jobs']} | {o['uploaded']} / {o['parsed']}"
            f" | {o['viewed']} | {o['moved']} | {o['feedback']} |"
        )
    p50, p95 = r["upload_to_parsed"]
    failed = sum(n for _, n in r["failures"])
    out += [
        "",
        "## Resume processing",
        "",
        f"- Uploaded {r['uploaded']}, parsed {r['parsed']}, failed {failed}"
        f" (**failure rate {pct(failed, r['uploaded'])}**).",
        f"- Time from upload to parsed profile: median **{p50} s**, p95 **{p95} s**"
        " (includes queue wait and cold starts).",
    ]
    if r["failures"]:
        out.append("- Failure reasons: " + ", ".join(f"`{c}` × {n}" for c, n in r["failures"]))
    price_in, price_out = r["prices"]
    out += [
        "",
        f"## AI usage (priced at ${price_in}/1M input, ${price_out}/1M output tokens)",
        "",
        "| Purpose | Calls | Failed | Avg tokens in / out | Est. cost"
        " | Latency p50 / p95 (s) | Model |",
        "|---|---|---|---|---|---|---|",
    ]
    for a in r["ai"]:
        out.append(
            f"| {a['purpose']} | {a['calls']} | {a['failed']} | {a['avg_in']} / {a['avg_out']}"
            f" | ${a['cost']:.4f} | {a['p50']} / {a['p95']} | {', '.join(a['models'])} |"
        )
    if r["cost_per_parsed_resume"] is not None:
        out.append(f"\n**AI cost per parsed resume:** ${r['cost_per_parsed_resume']:.5f}")
    if price_in == 0 and price_out == 0:
        out.append(
            "\n_Prices are 0 (free tier). Pass --price-in/--price-out from the provider's price"
            " page to estimate paid-tier cost._"
        )
    out += ["", "## Feedback", ""]
    if r["feedback_by_category"]:
        out.append(", ".join(f"{c}: {n}" for c, n in r["feedback_by_category"]))
        out.append("\n_Text: run with `--feedback` (written to the git-ignored `beta_private/`)._")
    else:
        out.append("None yet.")
    out += [
        "",
        "## Not covered here",
        "",
        "API request latency per endpoint is in the request logs (`duration_ms`). Download the"
        " Render logs and run `python scripts/latency_from_logs.py <file>`.",
    ]
    return "\n".join(out) + "\n"


def render_feedback(r: dict[str, Any]) -> str:
    out = [
        "# Beta feedback (PRIVATE: may contain personal details; do not commit)",
        "",
        "| When | Organization | Category | Rating | Page | Message |",
        "|---|---|---|---|---|---|",
    ]
    for when, org, category, rating, page, message in r["feedback_items"]:
        text_ = " ".join(message.split()).replace("|", "/")
        out.append(
            f"| {when:%Y-%m-%d} | {org} | {category} | {rating or ''} | {page or ''} | {text_} |"
        )
    return "\n".join(out) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--include-demo", action="store_true")
    parser.add_argument("--price-in", type=float, default=0.0, help="$ per 1M input tokens")
    parser.add_argument("--price-out", type=float, default=0.0, help="$ per 1M output tokens")
    parser.add_argument(
        "--save", action="store_true", help="write an anonymized report to docs/beta/reports/"
    )
    parser.add_argument(
        "--feedback", action="store_true", help="write feedback text to beta_private/"
    )
    args = parser.parse_args()

    report = asyncio.run(build(args.days, args.include_demo, args.price_in, args.price_out))
    print(render(report, anonymize=False))
    stamp = datetime.now(UTC).strftime("%Y-%m-%d")
    if args.save:
        folder = ROOT / "docs" / "beta" / "reports"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"beta-report-{stamp}.md"
        path.write_text(render(report, anonymize=True), encoding="utf-8")
        print(f"Saved {path.relative_to(ROOT)} (organizations anonymized)")
    if args.feedback:
        folder = ROOT / "beta_private"
        folder.mkdir(exist_ok=True)
        path = folder / f"feedback-{stamp}.md"
        path.write_text(render_feedback(report), encoding="utf-8")
        print(f"Saved {path.relative_to(ROOT)} (private, git-ignored)")


if __name__ == "__main__":
    main()
