"""AI job criteria: job description → suggested required/preferred skills and experience.

Nothing is saved here. The recruiter edits the suggestions and saves them with the
normal job update, so a human always confirms what the job requires.
"""

from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.extraction.evidence import canonical
from app.ai.llm.factory import get_llm
from app.ai.llm.structured import structured_call
from app.ai.llm.usage import track_llm_usage
from app.ai.prompts.loader import load_prompt
from app.core.tenancy import TenantContext
from app.schemas.ai.job_criteria import CriteriaSkill, JobCriteria
from app.services.ai_errors import ai_request
from app.services.audit.service import record
from app.services.matching.skills import clean_skill, normalize_skill
from app.services.usage import record_ai_calls

PROMPT_NAME, PROMPT_VERSION = "job_criteria", "v1"
MAX_DESCRIPTION_CHARS = 20_000


@dataclass
class SuggestedSkill:
    name: str
    evidence: str | None
    verified: bool  # the evidence quote really is in the description


@dataclass
class CriteriaSuggestion:
    required_skills: list[SuggestedSkill] = field(default_factory=list)
    preferred_skills: list[SuggestedSkill] = field(default_factory=list)
    experience_min: int | None = None
    experience_max: int | None = None
    domain: str | None = None
    prompt_version: str = ""
    model_version: str = ""


def _clean(skills: list[CriteriaSkill], haystack: str, seen: set[str]) -> list[SuggestedSkill]:
    out: list[SuggestedSkill] = []
    for s in skills:
        key = normalize_skill(s.name)
        if not key or key in seen:
            continue
        seen.add(key)
        name_in_text = canonical(s.name) in haystack
        quote_in_text = bool(s.evidence) and canonical(s.evidence or "") in haystack
        out.append(SuggestedSkill(clean_skill(s.name), s.evidence, quote_in_text or name_in_text))
    return out


async def suggest_criteria(
    session: AsyncSession, ctx: TenantContext, *, title: str, description: str
) -> CriteriaSuggestion:
    prompt = load_prompt(PROMPT_NAME, PROMPT_VERSION)
    with ai_request(), track_llm_usage() as calls:
        llm = get_llm()
        criteria = await structured_call(
            llm,
            system=prompt.system,
            prompt=prompt.render(title=title, description=description[:MAX_DESCRIPTION_CHARS]),
            schema=JobCriteria,
        )
    await record_ai_calls(session, ctx, "job_criteria", calls)
    haystack = canonical(f"{title}\n{description}")
    seen: set[str] = set()
    suggestion = CriteriaSuggestion(
        required_skills=_clean(criteria.required_skills, haystack, seen),  # required wins
        preferred_skills=_clean(criteria.preferred_skills, haystack, seen),
        experience_min=criteria.experience_min,
        experience_max=criteria.experience_max,
        domain=criteria.domain,
        prompt_version=prompt.id,
        model_version=llm.model_version,
    )
    await record(session, ctx, "job.criteria_suggested", "job", None, {"prompt": prompt.id})
    return suggestion
