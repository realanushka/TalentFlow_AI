"""Step 33: values whose evidence isn't in the resume are flagged."""

from app.ai.extraction.evidence import canonical, verify_evidence
from app.schemas.ai.parsed_resume import ParsedResume

TEXT = """Jordan Sample
Backend Engineer · jordan.sample@example.com
Skills: Python, FastAPI, PostgreSQL
Experience: Software Engineer at Example Corp (2019 - 2024)"""


def test_canonical_ignores_case_punctuation_and_spacing() -> None:
    assert canonical("Skills:  PYTHON,\nFastAPI") == canonical("skills python fastapi")
    assert canonical("Self–Managed “team”") == canonical('self-managed "team"')


def test_verified_and_invented_values() -> None:
    parsed = ParsedResume.model_validate(
        {
            "full_name": {
                "value": "Jordan Sample",
                "evidence": "Jordan Sample",
                "confidence": "high",
            },
            "skills": [
                {"name": "Python", "evidence": "Skills: Python, FastAPI", "confidence": "high"},
                # Invented: neither the skill nor the quote is in the resume.
                {
                    "name": "Kubernetes",
                    "evidence": "Led a Kubernetes migration",
                    "confidence": "high",
                },
                # Quote paraphrased, but the skill itself is in the text.
                {"name": "PostgreSQL", "evidence": "Expert in PostgreSQL", "confidence": "high"},
            ],
            "certifications": [
                {"value": "AWS Certified", "evidence": "AWS Certified", "confidence": "high"}
            ],
        }
    )
    profile, flagged = verify_evidence(parsed, TEXT)
    by_name = {s["name"]: s for s in profile["skills"]}
    assert by_name["Python"]["evidence_status"] == "verified" and not by_name["Python"]["flagged"]
    assert by_name["Kubernetes"]["flagged"] and by_name["Kubernetes"]["confidence"] == "low"
    assert by_name["PostgreSQL"]["evidence_status"] == "value_in_text"
    assert not by_name["PostgreSQL"]["flagged"]
    assert profile["certifications"][0]["flagged"]
    assert profile["full_name"]["evidence_status"] == "verified"
    assert profile["email"]["flagged"] is False  # null values are not flagged
    assert flagged == 2
