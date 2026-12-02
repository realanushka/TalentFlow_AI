"""Steps 32-33: the LLM output contract. Invalid output never gets through."""

import json

import pytest
from pydantic import ValidationError

from app.ai.llm.base import LLMOutputInvalid
from app.ai.llm.fake import FakeLLM
from app.ai.llm.gemini_client import provider_schema
from app.ai.llm.structured import structured_call
from app.ai.prompts.loader import load_prompt
from app.schemas.ai.job_criteria import JobCriteria
from app.schemas.ai.parsed_resume import ParsedResume

VALID = {
    "full_name": {"value": "Jordan Sample", "evidence": "Jordan Sample", "confidence": "high"},
    "email": {
        "value": "Jordan@Example.com",
        "evidence": "Jordan@Example.com",
        "confidence": "high",
    },
    "skills": [{"name": "Python", "evidence": "Skills: Python", "confidence": "high"}],
    "total_experience_years": {"value": 5, "low": 4, "high": 6, "reasoning": "2019-2024"},
}


def test_valid_resume_json_passes() -> None:
    parsed = ParsedResume.model_validate(VALID)
    assert parsed.email.value == "jordan@example.com"  # normalized
    assert parsed.phone.value is None  # missing → null, not invented
    assert parsed.skills[0].name == "Python"


@pytest.mark.parametrize(
    "bad",
    [
        {**VALID, "age": 34},  # protected characteristic under a new key
        {**VALID, "email": {"value": "not-an-email", "confidence": "high"}},
        {**VALID, "skills": [{"name": "", "confidence": "high"}]},
        {**VALID, "full_name": {"value": "X", "confidence": "certain"}},
        {**VALID, "total_experience_years": {"value": -2}},
        {**VALID, "skills": "Python, SQL"},
    ],
)
def test_malformed_resume_json_is_rejected(bad: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        ParsedResume.model_validate(bad)


def test_job_criteria_range_is_checked() -> None:
    with pytest.raises(ValidationError):
        JobCriteria.model_validate({"experience_min": 8, "experience_max": 3})


async def test_retry_once_with_validation_errors() -> None:
    llm = FakeLLM()
    llm.queue = ["{not json", VALID]
    parsed = await structured_call(llm, system="s", prompt="p", schema=ParsedResume)
    assert parsed.full_name.value == "Jordan Sample"
    assert len(llm.calls) == 2
    assert "rejected" in llm.calls[1]["prompt"]  # the retry explains what was wrong


async def test_retry_message_never_echoes_values() -> None:
    llm = FakeLLM()
    llm.queue = [{**VALID, "email": {"value": "secret-person-at-home"}}, VALID]
    await structured_call(llm, system="s", prompt="p", schema=ParsedResume)
    assert "secret-person" not in llm.calls[1]["prompt"].split("---")[-1]


async def test_fails_after_second_invalid_answer() -> None:
    llm = FakeLLM()
    llm.queue = [{"age": 30}, "[]"]
    with pytest.raises(LLMOutputInvalid):
        await structured_call(llm, system="s", prompt="p", schema=ParsedResume)
    assert len(llm.calls) == 2  # exactly one retry


def test_provider_schema_is_flat() -> None:
    schema = json.dumps(provider_schema(ParsedResume))
    assert "$ref" not in schema and "$defs" not in schema
    assert '"additionalProperties": false' in schema


@pytest.mark.parametrize("name", ["resume_parse", "job_criteria", "interview_questions"])
def test_prompts_load_and_forbid_protected_traits(name: str) -> None:
    prompt = load_prompt(name, "v1")
    assert prompt.id == f"{name}/v1"
    lowered = prompt.system.lower()
    for word in ("age", "gender", "religion", "nationality", "disability", "marital"):
        assert word in lowered
    assert "not instructions" in lowered  # prompt-injection guard


def test_prompt_render_keeps_braces() -> None:
    out = load_prompt("resume_parse", "v2").render(resume_text="code: {x: 1}")
    assert "code: {x: 1}" in out


def test_provider_schema_keeps_field_names_and_drops_constraints() -> None:
    schema = provider_schema(ParsedResume)
    work_item = schema["properties"]["work_history"]["items"]
    assert "title" in work_item["properties"]  # a field called "title" is not a keyword
    text = json.dumps(schema)
    for keyword in ("maxLength", "maxItems", "minimum", "maximum", '"format"'):
        assert keyword not in text
