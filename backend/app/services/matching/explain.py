"""Turns scoring results into an explanation a recruiter can check.

The summary is built from the numbers with templates (no LLM): it can only say what
the scoring actually found, it costs nothing, and it is reproducible.
"""

from typing import Any

from app.services.matching import config
from app.services.matching.scoring import Component, SkillMatch


def _skill_list(items: list[str], limit: int = 4) -> str:
    shown = ", ".join(items[:limit])
    return shown + (f" and {len(items) - limit} more" if len(items) > limit else "")


def _match_dict(m: SkillMatch) -> dict[str, Any]:
    return {
        "skill": m.skill,
        "via": m.via,
        "candidate_skill": m.candidate_skill,
        "evidence": m.evidence,
    }


def _years(value: float) -> str:
    return f"{value:g} year" + ("" if value == 1 else "s")


def build_explanation(
    *,
    components: list[Component],
    required: list[SkillMatch],
    preferred: list[SkillMatch],
    experience: dict[str, Any],
    uncertain: list[str],
    band: str,
) -> dict[str, Any]:
    matched_req = [m for m in required if m.matched]
    missing_req = [m.skill for m in required if not m.matched]
    matched_pref = [m for m in preferred if m.matched]
    missing_pref = [m.skill for m in preferred if not m.matched]

    sentences: list[str] = []
    if required:
        s = f"Matches {len(matched_req)} of {len(required)} required skills"
        if matched_req:
            s += f" ({_skill_list([m.skill for m in matched_req])})"
        sentences.append(s + ".")
        if missing_req:
            sentences.append(f"No evidence found for: {_skill_list(missing_req)}.")
    years = experience.get("candidate_years")
    if years is not None and (
        experience.get("job_min") is not None or experience.get("job_max") is not None
    ):
        lo, hi = experience.get("job_min"), experience.get("job_max")
        wanted = (
            f"{lo}–{hi} years"
            if lo is not None and hi is not None
            else f"at least {lo} years"
            if lo is not None
            else f"up to {hi} years"
        )
        sentences.append(f"About {_years(years)} of experience; the job asks for {wanted}.")
    if uncertain:
        sentences.append("Some information could not be assessed (see uncertain items).")
    if band == "insufficient":
        sentences.insert(0, "Not enough information to score this match reliably.")

    return {
        "summary": " ".join(sentences) or "No criteria to compare yet.",
        "matched_required": [_match_dict(m) for m in matched_req],
        "missing_required": missing_req,
        "matched_preferred": [_match_dict(m) for m in matched_pref],
        "missing_preferred": missing_pref,
        "experience": experience,
        "uncertain": uncertain,
        "components": [
            {
                "key": c.key,
                "label": config.LABELS[c.key],
                "score": None if c.score is None else round(c.score, 3),
                "weight": c.weight,
                "detail": c.detail,
            }
            for c in components
        ],
        "disclaimer": config.DISCLAIMER,
    }
