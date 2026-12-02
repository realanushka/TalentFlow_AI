"""Parsing evaluation: precision/recall of AI resume extraction against hand labels.

Calls the REAL LLM configured in backend/.env (LLM_PROVIDER / LLM_MODEL / LLM_API_KEY)
with the production prompt, validation and evidence check, on the 20 synthetic resumes
in scripts/labeled_data. All people are fictional, so this is safe on a free tier.

    python scripts/eval_parsing.py                 # all 20 resumes
    python scripts/eval_parsing.py --limit 3       # quick smoke test
    python scripts/eval_parsing.py --delay 6       # seconds between calls (free-tier rate limits)
    python scripts/eval_parsing.py --save          # write scripts/results/parsing-<date>.json

Run from the project root with the venv active.
"""

import argparse
import asyncio
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.ai.extraction.evidence import canonical, verify_evidence  # noqa: E402
from app.ai.extraction.parse_resume import parse_resume, resume_prompt_id  # noqa: E402
from app.ai.llm.base import LLMError, LLMOutputInvalid  # noqa: E402
from app.ai.llm.factory import get_llm  # noqa: E402
from app.services.matching.skills import normalize_skill  # noqa: E402

DATA = ROOT / "scripts" / "labeled_data"
# Strings that must never appear in a profile (r19 lists a birth date and marital status).
PROTECTED_MARKERS = ["1990", "married", "date of birth", "marital"]


def _same(a: str | None, b: str | None) -> bool:
    return bool(a) and bool(b) and canonical(a or "") == canonical(b or "")


async def run(limit: int | None, delay: float) -> dict[str, object]:
    labels = json.loads((DATA / "labels.json").read_text(encoding="utf-8"))
    llm = get_llm()
    keys = sorted(labels["resumes"])[:limit]
    tp = fp = fn = 0
    counts = {"name": 0, "email": 0, "title": 0, "years": 0, "failed": 0, "leaks": 0, "flagged": 0}
    seconds: list[float] = []
    per_resume = []
    for i, key in enumerate(keys):
        truth = labels["resumes"][key]
        text = (DATA / "resumes" / f"{key}.txt").read_text(encoding="utf-8")
        start = time.perf_counter()
        try:
            parsed = await parse_resume(llm, text)
        except (LLMOutputInvalid, LLMError) as exc:
            counts["failed"] += 1
            per_resume.append({"resume": key, "error": type(exc).__name__})
            print(f"  {key}: FAILED ({type(exc).__name__})")
            continue
        seconds.append(time.perf_counter() - start)
        profile, flagged = verify_evidence(parsed, text)
        counts["flagged"] += flagged

        predicted = {normalize_skill(s["name"]) for s in profile["skills"] if not s["flagged"]}
        expected = {normalize_skill(s) for s in truth["skills"]}
        tp += len(predicted & expected)
        fp += len(predicted - expected)
        fn += len(expected - predicted)

        name_ok = _same(profile["full_name"]["value"], truth["name"])
        email_ok = (profile["email"]["value"] or "").lower() == truth["email"]
        title_ok = _same(profile["headline"]["value"], truth["title"])
        years = profile["total_experience_years"]["value"]
        low, high = truth["years"]
        years_ok = years is not None and low - 1 <= years <= high + 1  # ±1 year tolerance
        leak = any(m in json.dumps(profile).lower() for m in PROTECTED_MARKERS)
        for field, ok in (
            ("name", name_ok),
            ("email", email_ok),
            ("title", title_ok),
            ("years", years_ok),
        ):
            counts[field] += ok
        counts["leaks"] += leak
        per_resume.append(
            {
                "resume": key,
                "name": name_ok,
                "email": email_ok,
                "title": title_ok,
                "years": years,
                "years_ok": years_ok,
                "missed_skills": sorted(expected - predicted),
                "extra_skills": sorted(predicted - expected),
                "flagged": flagged,
                "protected_leak": leak,
                # What matching would see (used by eval_matching.py --parsed).
                "profile": {
                    "skills": [s["name"] for s in profile["skills"] if not s["flagged"]],
                    "years": years,
                    "titles": [profile["headline"]["value"]]
                    if profile["headline"]["value"]
                    else [],
                },
                "seconds": round(seconds[-1], 2),
            }
        )
        print(
            f"  {key}: skills +{len(predicted & expected)} -{len(expected - predicted)}"
            f" extra {len(predicted - expected)}"
            f" | name {'ok' if name_ok else 'X'} email {'ok' if email_ok else 'X'}"
            f" title {'ok' if title_ok else 'X'} years {years} {'ok' if years_ok else 'X'}"
            f" | {seconds[-1]:.1f}s"
        )
        if delay and i < len(keys) - 1:
            await asyncio.sleep(delay)

    parsed_n = len(keys) - counts["failed"]
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "prompt_version": resume_prompt_id(),
        "model_version": llm.model_version,
        "resumes": len(keys),
        "parsed": parsed_n,
        "failed": counts["failed"],
        "skills_precision": round(precision, 4),
        "skills_recall": round(recall, 4),
        "skills_f1": round(f1, 4),
        "name_accuracy": round(counts["name"] / parsed_n, 4) if parsed_n else None,
        "email_accuracy": round(counts["email"] / parsed_n, 4) if parsed_n else None,
        "title_accuracy": round(counts["title"] / parsed_n, 4) if parsed_n else None,
        "years_within_1": round(counts["years"] / parsed_n, 4) if parsed_n else None,
        "flagged_values": counts["flagged"],
        "protected_leaks": counts["leaks"],
        "median_seconds": round(sorted(seconds)[len(seconds) // 2], 2) if seconds else None,
        "max_seconds": round(max(seconds), 2) if seconds else None,
        "per_resume": per_resume,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--delay", type=float, default=4.0)
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()

    result = asyncio.run(run(args.limit, args.delay))
    print(f"\nParsing evaluation - {result['prompt_version']} - {result['model_version']}")
    for key in (
        "resumes",
        "failed",
        "skills_precision",
        "skills_recall",
        "skills_f1",
        "name_accuracy",
        "email_accuracy",
        "title_accuracy",
        "years_within_1",
        "flagged_values",
        "protected_leaks",
        "median_seconds",
        "max_seconds",
    ):
        print(f"  {key:<18} {result[key]}")
    if args.save:
        out = ROOT / "scripts" / "results"
        out.mkdir(exist_ok=True)
        path = out / f"parsing-{datetime.now(UTC).strftime('%Y-%m-%d')}.json"
        path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(f"Saved {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
