"""The Gemini adapter retries busy errors, then falls back to other models."""

import pytest
from google.genai import types
from pydantic import BaseModel

from app.ai.llm.base import LLMError
from app.ai.llm.gemini_client import GeminiClient


class Answer(BaseModel):
    ok: bool


def client(
    fallbacks: list[str], replies: dict[str, list[object]]
) -> tuple[GeminiClient, list[str]]:
    """A GeminiClient whose network call is replaced: each model answers from its list."""
    c = GeminiClient(
        api_key="test-key",
        model="main",
        fallback_models=fallbacks,
        retries=2,
        retry_base_seconds=0,
    )
    seen: list[str] = []

    async def fake_call(model: str, prompt: str, config: types.GenerateContentConfig) -> str:
        seen.append(model)
        reply = replies[model].pop(0)
        if isinstance(reply, Exception):
            raise reply
        return str(reply)

    c._call = fake_call  # type: ignore[method-assign]
    return c, seen


def busy() -> LLMError:
    return LLMError("status_503", retryable=True)


async def test_busy_model_is_retried_until_it_answers() -> None:
    c, seen = client([], {"main": [busy(), busy(), '{"ok": true}']})
    assert await c.generate_json(system="s", prompt="p", schema=Answer) == '{"ok": true}'
    assert seen == ["main", "main", "main"]


async def test_falls_back_when_main_model_stays_busy() -> None:
    c, seen = client(["backup"], {"main": [busy(), busy(), busy()], "backup": ['{"ok": true}']})
    assert await c.generate_json(system="s", prompt="p", schema=Answer) == '{"ok": true}'
    assert seen == ["main", "main", "main", "backup"]


async def test_gives_up_with_the_busy_error_when_everything_is_busy() -> None:
    c, seen = client(["backup"], {"main": [busy()] * 3, "backup": [busy()] * 3})
    with pytest.raises(LLMError) as err:
        await c.generate_json(system="s", prompt="p", schema=Answer)
    assert err.value.retryable and len(seen) == 6


async def test_bad_main_model_fails_at_once() -> None:
    c, seen = client(["backup"], {"main": [LLMError("status_401", retryable=False)], "backup": []})
    with pytest.raises(LLMError) as err:
        await c.generate_json(system="s", prompt="p", schema=Answer)
    assert not err.value.retryable and seen == ["main"]  # no pointless retries or fallbacks


async def test_unavailable_fallback_is_skipped() -> None:
    c, seen = client(
        ["retired", "backup"],
        {
            "main": [busy()] * 3,
            "retired": [LLMError("status_404", retryable=False)],
            "backup": ['{"ok": true}'],
        },
    )
    assert await c.generate_json(system="s", prompt="p", schema=Answer) == '{"ok": true}'
    assert seen == ["main", "main", "main", "retired", "backup"]
