"""Orchestrates one match: load the job and the effective candidate profile, score, explain,
and save a versioned result (earlier results stay as history)."""

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFound
from app.core.tenancy import TenantContext
from app.models.enums import DocumentStatus
from app.models.match_result import MatchResult
from app.repositories.applications import ApplicationRepository
from app.repositories.candidates import CandidateRepository
from app.repositories.documents import DocumentRepository
from app.repositories.matching import (
    CandidateEmbeddingRepository,
    JobEmbeddingRepository,
    MatchRepository,
)
from app.services.candidates.profile import effective_profile
from app.services.matching import config
from app.services.matching.explain import build_explanation
from app.services.matching.scoring import (
    CandidateSkillInput,
    Component,
    combine,
    cosine,
    coverage,
    experience_fit,
    match_skills,
    semantic_score,
    title_relevance,
)


@dataclass
class JobInput:
    title: str
    required: list[str]
    preferred: list[str]
    experience_min: int | None
    experience_max: int | None


@dataclass
class CandidateInput:
    skills: list[CandidateSkillInput]
    flagged_skills: list[str]
    years: float | None
    years_source: str | None
    years_reasoning: str | None
    titles: list[str]
    resume_text: str | None


@dataclass
class MatchOutcome:
    score: int
    band: str
    components: list[Component]
    explanation: dict[str, Any]


def evaluate(job: JobInput, cand: CandidateInput, similarity: float | None) -> MatchOutcome:
    """The whole scoring recipe as one pure function (also used by scripts/eval_matching.py)."""
    uncertain: list[str] = []

    # --- Skills ------------------------------------------------------------------------
    required = match_skills(job.required, cand.skills, cand.resume_text)
    preferred = match_skills(job.preferred, cand.skills, cand.resume_text)
    if not required:
        uncertain.append("The job has no required skills yet, so skill coverage can't be assessed.")
    if not cand.skills and not cand.resume_text:
        uncertain.append("No skills or resume text available for this candidate.")
    if cand.flagged_skills:
        uncertain.append(
            "Ignored skills without verifiable evidence in the resume: "
            + ", ".join(cand.flagged_skills[:6])
        )

    # --- Experience --------------------------------------------------------------------
    exp_score = experience_fit(cand.years, job.experience_min, job.experience_max)
    experience: dict[str, Any] = {
        "candidate_years": cand.years,
        "source": cand.years_source,
        "reasoning": cand.years_reasoning,
        "job_min": job.experience_min,
        "job_max": job.experience_max,
    }
    if cand.years is None:
        uncertain.append("Years of experience could not be determined from the resume.")
    elif job.experience_min is None and job.experience_max is None:
        uncertain.append("The job has no experience range set.")
    elif cand.years_source == "extracted":
        uncertain.append("Years of experience are an AI estimate from the resume dates.")

    # --- Semantic similarity -----------------------------------------------------------
    if similarity is None:
        uncertain.append(
            "Semantic similarity is not available (embeddings missing or switched off)."
        )

    components = [
        Component(
            "required_skills",
            coverage(required),
            config.WEIGHTS["required_skills"],
            {"matched": sum(m.matched for m in required), "total": len(required)},
        ),
        Component(
            "preferred_skills",
            coverage(preferred),
            config.WEIGHTS["preferred_skills"],
            {"matched": sum(m.matched for m in preferred), "total": len(preferred)},
        ),
        Component(
            "experience", exp_score, config.WEIGHTS["experience"], {"candidate_years": cand.years}
        ),
        Component(
            "semantic",
            semantic_score(similarity),
            config.WEIGHTS["semantic"],
            {"cosine": None if similarity is None else round(similarity, 4)},
        ),
        Component(
            "title",
            title_relevance(job.title, cand.titles),
            config.WEIGHTS["title"],
            {"titles": cand.titles[:3]},
        ),
    ]
    score, measured_weight = combine(components)
    band = config.band_for(score, measured_weight)
    explanation = build_explanation(
        components=components,
        required=required,
        preferred=preferred,
        experience=experience,
        uncertain=uncertain,
        band=band,
    )
    explanation["measured_weight"] = round(measured_weight, 3)
    return MatchOutcome(score, band, components, explanation)


async def compute_match(
    session: AsyncSession, ctx: TenantContext, application_id: uuid.UUID
) -> MatchResult:
    row = await ApplicationRepository(session, ctx).get_row(application_id)
    if row is None:
        raise NotFound("Application not found")
    job, candidate = row.job, row.candidate

    skills = await CandidateRepository(session, ctx).skills(candidate.id)
    profile = effective_profile(candidate, skills)
    documents = await DocumentRepository(session, ctx).for_candidate(candidate.id)
    resume_text = next(
        (
            d.extracted_text
            for d in documents
            if d.status == DocumentStatus.PARSED and d.extracted_text
        ),
        None,
    )
    similarity: float | None = None
    model_version: str | None = None
    cand_emb = await CandidateEmbeddingRepository(session, ctx).for_owner(candidate.id)
    job_emb = await JobEmbeddingRepository(session, ctx).for_owner(job.id)
    if cand_emb and job_emb and cand_emb.model_version == job_emb.model_version:
        similarity = cosine(list(cand_emb.embedding), list(job_emb.embedding))
        model_version = cand_emb.model_version

    years_field = profile.fields["total_experience_years"]
    result = evaluate(
        JobInput(
            title=job.title,
            required=[s.skill for s in job.skills if s.is_required],
            preferred=[s.skill for s in job.skills if not s.is_required],
            experience_min=job.experience_min,
            experience_max=job.experience_max,
        ),
        CandidateInput(
            skills=[CandidateSkillInput(s.name, s.evidence) for s in profile.usable_skills()],
            flagged_skills=[s.name for s in profile.skills if s.flagged],
            years=float(years_field.value) if years_field.value is not None else None,
            years_source=years_field.source,
            years_reasoning=profile.experience_reasoning,
            titles=profile.titles,
            resume_text=resume_text,
        ),
        similarity,
    )
    return await MatchRepository(session, ctx).save(
        application_id,
        score=result.score,
        band=result.band,
        components_json={c.key: c.score for c in result.components},
        explanation_json=result.explanation,
        scoring_version=config.SCORING_VERSION,
        model_version=model_version,
        prompt_version=(candidate.extraction_meta or {}).get("prompt_version"),
    )


async def current_match(
    session: AsyncSession, ctx: TenantContext, application_id: uuid.UUID
) -> MatchResult | None:
    if await ApplicationRepository(session, ctx).get(application_id) is None:
        raise NotFound("Application not found")
    return await MatchRepository(session, ctx).current(application_id)
