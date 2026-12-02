"""Versioned scoring configuration (architecture §8.3).

The weights are a documented heuristic, tuned against the synthetic labeled set in
scripts/labeled_data, NOT a validated predictor of job performance. Changing any number
here means a new SCORING_VERSION, so old and new results are never mixed up.
"""

from app.services.matching.skills import SKILLS_VERSION

SCORING_VERSION = f"v1+{SKILLS_VERSION}"

WEIGHTS: dict[str, float] = {
    "required_skills": 0.40,
    "preferred_skills": 0.15,
    "experience": 0.20,
    "semantic": 0.20,
    "title": 0.05,
}

LABELS: dict[str, str] = {
    "required_skills": "Required skills",
    "preferred_skills": "Preferred skills",
    "experience": "Experience fit",
    "semantic": "Semantic similarity",
    "title": "Title relevance",
}

# Score bands shown next to the number (score is 0-100).
STRONG_MIN = 75
MODERATE_MIN = 50
# If the components we could actually measure carry less than this share of the total
# weight, the score is shown as "not enough information" instead of a band.
MIN_MEASURED_WEIGHT = 0.4

# Semantic similarity: cosine of two embeddings mapped to 0-1. Unrelated texts from the
# same domain still score ~0.4-0.5 cosine, so the useful range is stretched.
SEMANTIC_FLOOR = 0.40
SEMANTIC_CEILING = 0.85

# Experience above the job's maximum is not a gap, but slightly less of a fit.
OVER_MAX_SCORE = 0.85

DISCLAIMER = (
    "This score is an assistance signal based on the resume text and the job's criteria. "
    "It can be wrong or incomplete and must not be used as the only reason to advance or "
    "reject anyone. Review the evidence before deciding."
)


def band_for(score: int, measured_weight: float) -> str:
    if measured_weight < MIN_MEASURED_WEIGHT:
        return "insufficient"
    if score >= STRONG_MIN:
        return "strong"
    if score >= MODERATE_MIN:
        return "moderate"
    return "limited"
