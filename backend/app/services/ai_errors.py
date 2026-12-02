"""Maps AI provider failures in a request to clear API errors (problem+json codes)."""

from collections.abc import Iterator
from contextlib import contextmanager

from app.ai.llm.base import LLMError, LLMNotConfigured, LLMOutputInvalid
from app.core.errors import ServiceUnavailable


@contextmanager
def ai_request() -> Iterator[None]:
    try:
        yield
    except LLMNotConfigured as exc:
        raise ServiceUnavailable(
            "AI features are not configured on this server.", code="ai_not_configured"
        ) from exc
    except LLMOutputInvalid as exc:
        raise ServiceUnavailable(
            "The AI returned an unusable answer. Please try again.", code="ai_invalid_output"
        ) from exc
    except LLMError as exc:
        raise ServiceUnavailable(
            "The AI service is busy or unavailable. Please try again in a minute.",
            code=exc.code,
        ) from exc
