"""Deterministic stand-ins for the LLM, so AI flows can be tested offline and for free.

They read the rendered prompt like a (very simple) model would, and quote evidence
verbatim, so the real validation and evidence checks run against realistic output.
"""

import re
from typing import Any

from pydantic import BaseModel

from app.ai.llm.fake import FakeLLM
from app.schemas.ai.interview_questions import InterviewQuestionSet
from app.schemas.ai.job_criteria import JobCriteria
from app.schemas.ai.parsed_resume import ParsedResume

KNOWN_SKILLS = ["Python", "FastAPI", "PostgreSQL", "Docker", "Kubernetes", "React", "TypeScript"]


def _between(prompt: str, tag: str) -> str:
    m = re.search(rf"<{tag}>\n?(.*?)\n?</{tag}>", prompt, re.S)
    return m.group(1) if m else ""


def _ev(value: str | None, evidence: str | None, confidence: str = "high") -> dict[str, Any]:
    return {"value": value, "evidence": evidence, "confidence": confidence}


def fake_parse(prompt: str, _schema: type[BaseModel]) -> dict[str, Any]:
    text = _between(prompt, "resume")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    name = lines[0] if lines else None
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text)
    skills_line = next((ln for ln in lines if ln.lower().startswith("skills:")), None)
    skills = (
        [
            {"name": s.strip(), "evidence": skills_line, "confidence": "high"}
            for s in skills_line.split(":", 1)[1].split(",")
            if s.strip()
        ]
        if skills_line
        else []
    )
    exp_line = next((ln for ln in lines if ln.lower().startswith("experience:")), None)
    work: list[dict[str, Any]] = []
    years = None
    if exp_line:
        m = re.search(r"Experience:\s*(.+?) at (.+?) \((\d{4}) - (\d{4})\)", exp_line)
        if m:
            work.append(
                {
                    "title": m.group(1),
                    "employer": m.group(2),
                    "start": m.group(3),
                    "end": m.group(4),
                    "evidence": exp_line,
                }
            )
            years = float(int(m.group(4)) - int(m.group(3)))
    return {
        "full_name": _ev(name, name),
        "email": _ev(email.group(0), email.group(0)) if email else _ev(None, None, "low"),
        "phone": _ev(None, None, "low"),
        "location": _ev(None, None, "low"),
        "headline": _ev(work[0]["title"], exp_line) if work else _ev(None, None, "low"),
        "skills": skills,
        "work_history": work,
        "education": [],
        "projects": [],
        "certifications": [],
        "total_experience_years": {
            "value": years,
            "low": years,
            "high": years,
            "reasoning": "Counted the dated role." if years is not None else None,
        },
    }


def fake_criteria(prompt: str, _schema: type[BaseModel]) -> dict[str, Any]:
    text = _between(prompt, "job_description")
    split = re.split(r"nice to have", text, flags=re.I)
    required_part, preferred_part = split[0], (split[1] if len(split) > 1 else "")
    years = re.search(r"(\d+)\+? years", text)
    return {
        "required_skills": [
            {"name": s, "evidence": s} for s in KNOWN_SKILLS if s.lower() in required_part.lower()
        ],
        "preferred_skills": [
            {"name": s, "evidence": s} for s in KNOWN_SKILLS if s.lower() in preferred_part.lower()
        ],
        "experience_min": int(years.group(1)) if years else None,
        "experience_max": None,
        "domain": None,
    }


def fake_questions(_prompt: str, _schema: type[BaseModel]) -> dict[str, Any]:
    return {
        "candidate_summary": "Backend engineer with API experience. PostgreSQL depth is unclear.",
        "competencies": [
            {
                "competency": "API design",
                "questions": [
                    {
                        "question": "How did you design the REST APIs in your last role?",
                        "follow_ups": ["How did you handle versioning?"],
                        "rationale": "Assesses API design experience.",
                    },
                    {"question": "How do you document an API for other teams?"},
                ],
            },
            {
                "competency": "PostgreSQL",
                "questions": [{"question": "Walk me through diagnosing a slow query."}],
            },
        ],
    }


def default_responders(fake: FakeLLM) -> None:
    fake.respond(ParsedResume, fake_parse)
    fake.respond(JobCriteria, fake_criteria)
    fake.respond(InterviewQuestionSet, fake_questions)
