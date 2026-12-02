"""The candidate profile: AI-extracted values, recruiter corrections, and the merge of both.

- `profile_json`          what the AI extracted (with evidence and flags). Replaced on re-parse.
- `profile_verified_json` recruiter corrections, field by field. Never touched by the AI.
- effective profile       verified value if there is one, else the extracted value.
"""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tenancy import TenantContext
from app.models.candidate import Candidate, CandidateSkill
from app.models.enums import SkillSource
from app.services.matching.skills import clean_skill, normalize_skill

# Single-value fields a recruiter can correct.
SCALAR_FIELDS = ("full_name", "email", "phone", "location", "headline", "total_experience_years")
# These also live in their own columns (search, uniqueness, display).
CONTACT_COLUMNS = ("full_name", "email", "phone")
CORRECTABLE_FIELDS = (*SCALAR_FIELDS, "skills")


@dataclass
class FieldValue:
    value: Any = None
    source: str | None = None  # "extracted" | "recruiter" | None
    evidence: str | None = None
    confidence: str | None = None
    flagged: bool = False


@dataclass
class SkillValue:
    name: str
    normalized: str
    source: str
    evidence: str | None = None
    confidence: str | None = None
    flagged: bool = False


@dataclass
class EffectiveProfile:
    fields: dict[str, FieldValue]
    skills: list[SkillValue]
    skills_source: str | None
    work_history: list[dict[str, Any]] = field(default_factory=list)
    education: list[dict[str, Any]] = field(default_factory=list)
    projects: list[dict[str, Any]] = field(default_factory=list)
    certifications: list[dict[str, Any]] = field(default_factory=list)
    experience_reasoning: str | None = None

    def value(self, name: str) -> Any:
        return self.fields[name].value

    @property
    def titles(self) -> list[str]:
        titles = [self.fields["headline"].value] if self.fields["headline"].value else []
        titles += [w["title"] for w in self.work_history if w.get("title") and not w.get("flagged")]
        return titles

    def usable_skills(self) -> list[SkillValue]:
        """Skills matching may rely on: recruiter-set, or extracted with verified evidence."""
        return [s for s in self.skills if not s.flagged]


def _extracted_field(profile: dict[str, Any], name: str) -> FieldValue:
    if name == "total_experience_years":
        exp = profile.get("total_experience_years") or {}
        if exp.get("value") is None:
            return FieldValue()
        return FieldValue(value=exp["value"], source="extracted", confidence="medium")
    item = profile.get(name) or {}
    if item.get("value") is None:
        return FieldValue()
    return FieldValue(
        value=item["value"],
        source="extracted",
        evidence=item.get("evidence"),
        confidence=item.get("confidence"),
        flagged=bool(item.get("flagged")),
    )


def effective_profile(candidate: Candidate, skills: list[CandidateSkill]) -> EffectiveProfile:
    extracted = candidate.profile_json or {}
    verified = candidate.profile_verified_json or {}
    fields: dict[str, FieldValue] = {}
    for name in SCALAR_FIELDS:
        if name in verified:
            fields[name] = FieldValue(value=verified[name].get("value"), source="recruiter")
        else:
            fields[name] = _extracted_field(extracted, name)
    # Contact columns can also be set directly (manual candidates, Week 2 data).
    for name in CONTACT_COLUMNS:
        column_value = getattr(candidate, name)
        if fields[name].value is None and column_value:
            fields[name] = FieldValue(value=column_value, source="recruiter")

    recruiter_skills = "skills" in verified
    wanted = SkillSource.RECRUITER if recruiter_skills else SkillSource.EXTRACTED
    flagged_extracted = [
        SkillValue(
            name=s["name"],
            normalized=normalize_skill(s["name"]),
            source="extracted",
            evidence=s.get("evidence"),
            confidence=s.get("confidence"),
            flagged=True,
        )
        for s in extracted.get("skills", [])
        if s.get("flagged")
    ]
    skill_values = [
        SkillValue(
            name=s.skill,
            normalized=normalize_skill(s.skill),
            source=s.source.value,
            evidence=s.evidence,
            confidence="high" if s.source == SkillSource.RECRUITER else None,
        )
        for s in skills
        if s.source == wanted
    ]
    if not recruiter_skills:
        skill_values += flagged_extracted  # shown as uncertain, never used for matching
    exp = extracted.get("total_experience_years") or {}
    return EffectiveProfile(
        fields=fields,
        skills=skill_values,
        skills_source="recruiter" if recruiter_skills else ("extracted" if skill_values else None),
        work_history=list(extracted.get("work_history", [])),
        education=list(extracted.get("education", [])),
        projects=list(extracted.get("projects", [])),
        certifications=list(extracted.get("certifications", [])),
        experience_reasoning=exp.get("reasoning")
        if "total_experience_years" not in verified
        else None,
    )


async def replace_skills(
    session: AsyncSession,
    ctx: TenantContext,
    candidate_id: uuid.UUID,
    source: SkillSource,
    items: list[tuple[str, str | None]],
) -> None:
    """Replace all skills of one source with `items` (display name, evidence), de-duplicated."""
    await session.execute(
        delete(CandidateSkill).where(
            CandidateSkill.organization_id == ctx.org_id,
            CandidateSkill.candidate_id == candidate_id,
            CandidateSkill.source == source,
        )
    )
    seen: set[str] = set()
    for name, evidence in items:
        display, key = clean_skill(name)[:100], normalize_skill(name)[:100]
        if not key or key in seen:
            continue
        seen.add(key)
        session.add(
            CandidateSkill(
                organization_id=ctx.org_id,
                candidate_id=candidate_id,
                skill=display,
                normalized_skill=key,
                source=source,
                evidence=(evidence or None) and evidence[:600],
            )
        )
    await session.flush()


async def apply_extraction(
    session: AsyncSession,
    ctx: TenantContext,
    candidate: Candidate,
    profile: dict[str, Any],
    meta: dict[str, Any],
    *,
    email_taken: bool = False,
) -> None:
    """Save a fresh AI profile. Recruiter-verified fields are never overwritten."""
    previous = candidate.profile_json or {}
    candidate.profile_json = profile
    candidate.extraction_meta = meta
    verified = candidate.profile_verified_json or {}
    for name in CONTACT_COLUMNS:
        if name in verified:
            continue
        # Only replace an empty column or one the AI filled before. A value typed by a
        # person (e.g. before Week 3) is never overwritten.
        current = getattr(candidate, name)
        if current and current != (previous.get(name) or {}).get("value"):
            continue
        item = profile.get(name) or {}
        value = item.get("value")
        if value and not item.get("flagged"):
            if name == "email" and email_taken:
                continue  # another candidate in this organization already has it
            setattr(candidate, name, str(value)[: 320 if name == "email" else 200])
    await replace_skills(
        session,
        ctx,
        candidate.id,
        SkillSource.EXTRACTED,
        [(s["name"], s.get("evidence")) for s in profile.get("skills", []) if not s.get("flagged")],
    )
    await session.flush()


async def apply_corrections(
    session: AsyncSession,
    ctx: TenantContext,
    candidate: Candidate,
    corrections: dict[str, Any],
    reset: list[str],
) -> list[str]:
    """Save recruiter corrections (or drop them with `reset`). Returns the changed field names."""
    verified = dict(candidate.profile_verified_json or {})
    stamp = {
        "updated_by": str(ctx.user_id) if ctx.user_id else None,
        "updated_at": datetime.now(UTC).isoformat(),
    }
    changed: list[str] = []
    for name, value in corrections.items():
        if name == "skills":
            cleaned = [clean_skill(s) for s in value if clean_skill(s)]
            verified["skills"] = {"value": cleaned, **stamp}
            await replace_skills(
                session, ctx, candidate.id, SkillSource.RECRUITER, [(s, None) for s in cleaned]
            )
        else:
            verified[name] = {"value": value, **stamp}
            if name in CONTACT_COLUMNS:
                setattr(candidate, name, value)
        changed.append(name)
    for name in reset:
        if name in verified:
            verified.pop(name)
            changed.append(name)
            if name == "skills":
                await replace_skills(session, ctx, candidate.id, SkillSource.RECRUITER, [])
            elif name in CONTACT_COLUMNS:
                # Fall back to the extracted value (if it was trustworthy).
                item = (candidate.profile_json or {}).get(name) or {}
                value = item.get("value") if not item.get("flagged") else None
                setattr(candidate, name, value)
    candidate.profile_verified_json = verified
    await session.flush()
    return changed
