"""Pure scoring functions: no database, no network, easy to unit-test.

Each component returns a score in 0..1, or None when it can't be measured (missing
data). Missing components are left out and the remaining weights are re-normalized,
and the explanation lists them as uncertain, so "unknown" never counts as "bad".
"""

import math
import re
from dataclasses import dataclass, field
from typing import Any

from app.ai.extraction.evidence import canonical
from app.services.matching import config
from app.services.matching.skills import SYNONYMS, normalize_skill

_TITLE_STOPWORDS = {
    "a",
    "an",
    "and",
    "the",
    "of",
    "for",
    "in",
    "at",
    "to",
    "with",
    "i",
    "ii",
    "iii",
    "iv",
    "junior",
    "jr",
    "senior",
    "sr",
    "lead",
    "principal",
    "staff",
    "head",
    "intern",
    "trainee",
}


@dataclass
class SkillMatch:
    skill: str  # the job's skill, as written on the job
    matched: bool
    via: str | None = None  # "profile" | "resume_text"
    candidate_skill: str | None = None
    evidence: str | None = None


@dataclass
class CandidateSkillInput:
    name: str
    evidence: str | None = None


@dataclass
class Component:
    key: str
    score: float | None
    weight: float
    detail: dict[str, Any] = field(default_factory=dict)

    @property
    def measured(self) -> bool:
        return self.score is not None


def _snippet(text: str, term: str) -> str | None:
    pattern = re.compile(
        r"(?<![A-Za-z0-9])" + r"\s+".join(re.escape(p) for p in term.split()) + r"(?![A-Za-z0-9])",
        re.IGNORECASE,
    )
    m = pattern.search(text)
    if not m:
        return None
    start, end = max(m.start() - 60, 0), min(m.end() + 60, len(text))
    line = " ".join(text[start:end].split())
    return ("…" if start > 0 else "") + line + ("…" if end < len(text) else "")


def _search_terms(skill: str, key: str) -> list[str]:
    """The skill, its key, and its longer aliases ("Postgres" for "PostgreSQL").
    Aliases of 1-2 letters ("pg", "es") are skipped: too many false hits in free text."""
    aliases = [alias for alias, target in SYNONYMS.items() if target == key and len(alias) > 2]
    return list(dict.fromkeys([skill, key, *aliases]))


def match_skills(
    job_skills: list[str], candidate_skills: list[CandidateSkillInput], resume_text: str | None
) -> list[SkillMatch]:
    by_key = {normalize_skill(s.name): s for s in candidate_skills}
    text_canon = canonical(resume_text) if resume_text else ""
    results: list[SkillMatch] = []
    for skill in job_skills:
        key = normalize_skill(skill)
        found = by_key.get(key)
        if found:
            results.append(SkillMatch(skill, True, "profile", found.name, found.evidence))
            continue
        # Not in the skills list, but maybe named in the resume text (e.g. in a project).
        mentioned = None
        if text_canon:
            for term in _search_terms(skill, key):
                term_canon = canonical(term)
                if term_canon and re.search(
                    r"(?<![a-z0-9])" + re.escape(term_canon) + r"(?![a-z0-9])", text_canon
                ):
                    mentioned = _snippet(resume_text or "", term) or term
                    break
        if mentioned:
            results.append(SkillMatch(skill, True, "resume_text", None, mentioned))
        else:
            results.append(SkillMatch(skill, False))
    return results


def coverage(matches: list[SkillMatch]) -> float | None:
    if not matches:
        return None
    return sum(m.matched for m in matches) / len(matches)


def experience_fit(years: float | None, job_min: int | None, job_max: int | None) -> float | None:
    if years is None or (job_min is None and job_max is None):
        return None
    if job_min is not None and years < job_min:
        # Linear: half the minimum → 0.5; no experience → 0.
        return max(0.0, years / job_min) if job_min > 0 else 1.0
    if job_max is not None and years > job_max:
        return config.OVER_MAX_SCORE
    return 1.0


def _title_tokens(title: str) -> set[str]:
    return {t for t in canonical(title).split() if t not in _TITLE_STOPWORDS and len(t) > 1}


def title_relevance(job_title: str, candidate_titles: list[str]) -> float | None:
    job_tokens = _title_tokens(job_title)
    if not job_tokens or not candidate_titles:
        return None
    best = 0.0
    for title in candidate_titles:
        tokens = _title_tokens(title)
        if tokens:
            best = max(best, len(job_tokens & tokens) / len(job_tokens))
    return best


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def semantic_score(similarity: float | None) -> float | None:
    if similarity is None:
        return None
    span = config.SEMANTIC_CEILING - config.SEMANTIC_FLOOR
    return min(1.0, max(0.0, (similarity - config.SEMANTIC_FLOOR) / span))


def combine(components: list[Component]) -> tuple[int, float]:
    """Weighted average over measured components → (score 0-100, measured weight share)."""
    measured = [c for c in components if c.measured]
    total_weight = sum(c.weight for c in components)
    measured_weight = sum(c.weight for c in measured)
    if not measured or measured_weight == 0:
        return 0, 0.0
    value = sum(c.weight * (c.score or 0.0) for c in measured) / measured_weight
    return round(value * 100), measured_weight / total_weight
