"""Matching evaluation: how often does the scorer's band agree with a human's judgement?

Runs the exact scoring code the app uses (app.services.matching.service.evaluate) on the
synthetic labeled set in scripts/labeled_data, using the hand-labeled ("ground truth")
profiles, so this measures the SCORER alone, not the resume parser. No network, no key.

    python scripts/eval_matching.py            # print the report
    python scripts/eval_matching.py --save     # also write scripts/results/matching-<date>.json
    python scripts/eval_matching.py --parsed scripts/results/parsing-<date>.json
        # end to end: use the AI-parsed profiles from eval_parsing.py instead of the hand labels

Run from the project root with the venv active.
"""

import argparse
import json
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.services.matching import config  # noqa: E402
from app.services.matching.scoring import CandidateSkillInput  # noqa: E402
from app.services.matching.service import CandidateInput, JobInput, evaluate  # noqa: E402

DATA = ROOT / "scripts" / "labeled_data"
BANDS = ["limited", "moderate", "strong"]  # ordinal; "insufficient" counts as limited


def cohen_kappa(pairs: list[tuple[str, str]]) -> float:
    n = len(pairs)
    observed = sum(a == b for a, b in pairs) / n
    human, model = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    expected = sum(human[k] * model[k] for k in BANDS) / (n * n)
    return (observed - expected) / (1 - expected) if expected < 1 else 1.0


def spearman(xs: list[float], ys: list[float]) -> float:
    def ranks(values: list[float]) -> list[float]:
        order = sorted(range(len(values)), key=lambda i: values[i])
        out = [0.0] * len(values)
        i = 0
        while i < len(order):  # average ranks for ties
            j = i
            while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
                j += 1
            for k in range(i, j + 1):
                out[order[k]] = (i + j) / 2
            i = j + 1
        return out

    rx, ry = ranks(xs), ranks(ys)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    sx = sum((a - mx) ** 2 for a in rx) ** 0.5
    sy = sum((b - my) ** 2 for b in ry) ** 0.5
    return cov / (sx * sy) if sx and sy else 0.0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true", help="write results JSON")
    parser.add_argument("--parsed", type=Path, help="parsing results JSON (end-to-end mode)")
    args = parser.parse_args()

    labels = json.loads((DATA / "labels.json").read_text(encoding="utf-8"))
    parsed: dict[str, dict[str, object]] = {}
    if args.parsed:
        report = json.loads(args.parsed.read_text(encoding="utf-8"))
        parsed = {r["resume"]: r["profile"] for r in report["per_resume"] if "profile" in r}
    source = "AI-parsed profiles" if parsed else "hand-labeled profiles"
    rows = []
    for pair in labels["match_labels"]:
        job = labels["jobs"][pair["job"]]
        resume = labels["resumes"][pair["resume"]]
        text = (DATA / "resumes" / f"{pair['resume']}.txt").read_text(encoding="utf-8")
        low, high = resume["years"]
        skills, years, titles = resume["skills"], (low + high) / 2, [resume["title"]]
        if parsed:
            profile = parsed.get(pair["resume"], {"skills": [], "years": None, "titles": []})
            skills, years, titles = profile["skills"], profile["years"], profile["titles"]
        outcome = evaluate(
            JobInput(
                title=job["title"],
                required=job["required"],
                preferred=job["preferred"],
                experience_min=job["experience_min"],
                experience_max=job["experience_max"],
            ),
            CandidateInput(
                skills=[CandidateSkillInput(str(s)) for s in skills],  # type: ignore[attr-defined]
                flagged_skills=[],
                years=None if years is None else float(years),  # type: ignore[arg-type]
                years_source="extracted" if parsed else "recruiter",
                years_reasoning=None,
                titles=[str(t) for t in titles],  # type: ignore[attr-defined]
                resume_text=text,
            ),
            similarity=None,  # embeddings need a provider; measured separately when configured
        )
        band = "limited" if outcome.band == "insufficient" else outcome.band
        rows.append({**pair, "score": outcome.score, "band": band})

    pairs = [(r["label"], r["band"]) for r in rows]
    n = len(pairs)
    exact = sum(a == b for a, b in pairs) / n
    adjacent = sum(abs(BANDS.index(a) - BANDS.index(b)) <= 1 for a, b in pairs) / n
    kappa = cohen_kappa(pairs)
    rho = spearman(
        [float(r["score"]) for r in rows], [float(BANDS.index(r["label"])) for r in rows]
    )
    confusion = {
        h: {m: sum(1 for a, b in pairs if a == h and b == m) for m in BANDS} for h in BANDS
    }
    mean_score = {
        b: round(
            sum(r["score"] for r in rows if r["label"] == b)
            / max(1, sum(1 for r in rows if r["label"] == b)),
            1,
        )
        for b in BANDS
    }
    disagreements = [r for r in rows if r["label"] != r["band"]]

    print(
        f"Matching evaluation - scoring {config.SCORING_VERSION} - {n} labeled pairs"
        f" - {source} - embeddings off"
    )
    print(f"  exact band agreement   {exact:.1%}")
    print(f"  within one band        {adjacent:.1%}")
    print(f"  Cohen's kappa          {kappa:.2f}")
    print(f"  Spearman (score~label) {rho:.2f}")
    print(f"  mean score by human label: {mean_score}")
    print("  confusion (rows = human, cols = scorer):")
    print("               " + "".join(f"{b:>10}" for b in BANDS))
    for h in BANDS:
        print(f"    {h:>10} " + "".join(f"{confusion[h][m]:>10}" for m in BANDS))
    if disagreements:
        print("  disagreements:")
        for r in disagreements:
            print(
                f"    {r['job']} x {r['resume']}: human {r['label']},"
                f" scorer {r['band']} ({r['score']})"
            )

    if args.save:
        out = ROOT / "scripts" / "results"
        out.mkdir(exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y-%m-%d")
        path = out / f"matching-{stamp}{'-e2e' if parsed else ''}.json"
        path.write_text(
            json.dumps(
                {
                    "scoring_version": config.SCORING_VERSION,
                    "weights": config.WEIGHTS,
                    "embeddings": None,
                    "profiles": source,
                    "pairs": n,
                    "exact_agreement": round(exact, 4),
                    "adjacent_agreement": round(adjacent, 4),
                    "cohen_kappa": round(kappa, 4),
                    "spearman": round(rho, 4),
                    "mean_score_by_label": mean_score,
                    "confusion": confusion,
                    "rows": rows,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        print(f"Saved {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
