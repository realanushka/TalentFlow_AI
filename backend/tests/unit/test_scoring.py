"""Step 38: scoring components, weights and bands (pure functions)."""

import pytest

from app.services.matching import config
from app.services.matching.scoring import (
    CandidateSkillInput,
    Component,
    combine,
    coverage,
    experience_fit,
    match_skills,
    semantic_score,
    title_relevance,
)


def test_weights_sum_to_one() -> None:
    assert sum(config.WEIGHTS.values()) == pytest.approx(1.0)


def test_skill_matching_uses_synonyms_and_resume_text() -> None:
    candidate = [CandidateSkillInput("JS", "Skills: JS"), CandidateSkillInput("k8s", "k8s")]
    text = "Built services on Postgres and Docker. Skills: JS, k8s"
    results = match_skills(["JavaScript", "Kubernetes", "PostgreSQL", "Rust"], candidate, text)
    by = {r.skill: r for r in results}
    assert by["JavaScript"].via == "profile" and by["JavaScript"].candidate_skill == "JS"
    assert by["Kubernetes"].matched
    assert by["PostgreSQL"].via == "resume_text"  # found as "Postgres" in the text
    assert "Postgres" in (by["PostgreSQL"].evidence or "")
    assert not by["Rust"].matched
    assert coverage(results) == 0.75


def test_short_aliases_are_not_searched_in_free_text() -> None:
    # "es" (Elasticsearch alias) must not match the word "es" inside other text.
    assert not match_skills(["Elasticsearch"], [], "Tests es ok")[0].matched


def test_no_job_skills_means_unknown_not_zero() -> None:
    assert coverage([]) is None


@pytest.mark.parametrize(
    ("years", "lo", "hi", "expected"),
    [
        (5, 2, 6, 1.0),
        (1, 2, 6, 0.5),
        (0, 4, None, 0.0),
        (10, 2, 6, config.OVER_MAX_SCORE),
        (3, None, None, None),
        (None, 2, 6, None),
    ],
)
def test_experience_fit(
    years: float | None, lo: int | None, hi: int | None, expected: float | None
) -> None:
    assert experience_fit(years, lo, hi) == expected


def test_title_relevance_ignores_seniority_words() -> None:
    assert title_relevance("Senior Backend Engineer", ["Backend Engineer"]) == 1.0
    assert title_relevance("Backend Engineer", ["Data Analyst"]) == 0.0
    assert title_relevance("Backend Engineer", []) is None


def test_semantic_mapping_is_clamped() -> None:
    assert semantic_score(None) is None
    assert semantic_score(0.1) == 0.0
    assert semantic_score(0.99) == 1.0


def test_missing_components_are_renormalized_not_zeroed() -> None:
    comps = [
        Component("required_skills", 1.0, 0.40),
        Component("preferred_skills", None, 0.15),
        Component("experience", 0.5, 0.20),
        Component("semantic", None, 0.20),
        Component("title", None, 0.05),
    ]
    score, measured = combine(comps)
    assert score == round(100 * (0.4 * 1.0 + 0.2 * 0.5) / 0.6)
    assert measured == pytest.approx(0.6)


@pytest.mark.parametrize(
    ("score", "measured", "band"),
    [(80, 1.0, "strong"), (60, 1.0, "moderate"), (20, 1.0, "limited"), (90, 0.2, "insufficient")],
)
def test_bands(score: int, measured: float, band: str) -> None:
    assert config.band_for(score, measured) == band
