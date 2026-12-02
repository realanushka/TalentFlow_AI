"""The text that gets embedded for a candidate or a job, and its change-detection hash."""

import hashlib

from app.models.job import Job
from app.services.candidates.profile import EffectiveProfile

MAX_CHARS = 8_000  # embedding models have input limits; the head of a resume carries most signal


def candidate_text(profile: EffectiveProfile, resume_text: str | None) -> str:
    parts = []
    if profile.value("headline"):
        parts.append(f"Title: {profile.value('headline')}")
    skills = [s.name for s in profile.usable_skills()]
    if skills:
        parts.append("Skills: " + ", ".join(skills))
    for item in profile.work_history[:8]:
        if item.get("flagged"):
            continue
        role = " at ".join(p for p in (item.get("title"), item.get("employer")) if p)
        if role:
            parts.append(f"Role: {role}")
    if resume_text:
        parts.append(resume_text)
    return "\n".join(parts)[:MAX_CHARS]


def job_text(job: Job) -> str:
    required = [s.skill for s in job.skills if s.is_required]
    preferred = [s.skill for s in job.skills if not s.is_required]
    parts = [f"Title: {job.title}"]
    if job.department:
        parts.append(f"Department: {job.department}")
    if required:
        parts.append("Required skills: " + ", ".join(required))
    if preferred:
        parts.append("Preferred skills: " + ", ".join(preferred))
    if job.description:
        parts.append(job.description)
    return "\n".join(parts)[:MAX_CHARS]


def content_hash(text: str, model_version: str) -> str:
    return hashlib.sha256(f"{model_version}\n{text}".encode()).hexdigest()
