"""Google Gemini adapter (google-genai SDK), with JSON output constrained by a schema."""

import asyncio
import logging
import time
from typing import Any

from google import genai
from google.genai import errors, types
from pydantic import BaseModel

from app.ai.llm.base import LLMError
from app.ai.llm.usage import LLMCall, report

logger = logging.getLogger(__name__)


# Constraint keywords Gemini's constrained decoding can't afford ("too many states for
# serving"). They are dropped from what the provider sees, NOT from validation: Pydantic
# still enforces every limit on the answer, and an answer that breaks one is retried/failed.
_DROPPED_KEYWORDS = {
    "default",
    "title",
    "maxLength",
    "minLength",
    "maxItems",
    "minItems",
    "maximum",
    "minimum",
    "exclusiveMaximum",
    "exclusiveMinimum",
    "pattern",
    "format",
}


def provider_schema(schema: type[BaseModel]) -> dict[str, Any]:
    """The schema's *shape* for the provider: `$ref`s inlined, defaults and numeric/length
    constraints dropped (flat, simple schemas are what constrained output handles best).
    Our own Pydantic validation stays the real gatekeeper."""
    full = schema.model_json_schema()
    defs: dict[str, Any] = full.pop("$defs", {})

    def resolve(node: Any) -> Any:
        if isinstance(node, dict):
            if "$ref" in node:
                return resolve(defs[node["$ref"].rsplit("/", 1)[1]])
            out: dict[str, Any] = {}
            for k, v in node.items():
                if k == "properties":
                    # Field names (e.g. a field called "title") are not keywords: keep them all.
                    out[k] = {name: resolve(sub) for name, sub in v.items()}
                elif k not in _DROPPED_KEYWORDS:
                    out[k] = resolve(v)
            return out
        if isinstance(node, list):
            return [resolve(v) for v in node]
        return node

    result: dict[str, Any] = resolve(full)
    return result


class GeminiClient:
    def __init__(self, *, api_key: str, model: str, timeout_seconds: float = 60.0) -> None:
        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=int(timeout_seconds * 1000)),
        )
        self._model = model
        self._timeout = timeout_seconds
        self.model_version = f"gemini:{model}"

    async def generate_json(self, *, system: str, prompt: str, schema: type[BaseModel]) -> str:
        config = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_json_schema=provider_schema(schema),
            temperature=0,  # extraction: same input, same answer
        )
        start = time.perf_counter()

        def ms() -> int:
            return round((time.perf_counter() - start) * 1000)

        try:
            response = await asyncio.wait_for(
                self._client.aio.models.generate_content(
                    model=self._model, contents=prompt, config=config
                ),
                timeout=self._timeout + 5,
            )
        except TimeoutError as exc:
            report(LLMCall(self.model_version, 0, 0, ms(), ok=False))
            raise LLMError("timeout") from exc
        except errors.APIError as exc:
            report(LLMCall(self.model_version, 0, 0, ms(), ok=False))
            # Log the status only: the message may echo prompt text (personal data).
            logger.warning("llm_api_error", extra={"status": exc.code})
            retryable = exc.code in (408, 429) or (exc.code or 500) >= 500
            raise LLMError(f"status_{exc.code}", retryable=retryable) from exc
        usage = response.usage_metadata
        report(
            LLMCall(
                self.model_version,
                input_tokens=(usage.prompt_token_count or 0) if usage else 0,
                # Thinking tokens are billed as output.
                output_tokens=(
                    (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0)
                )
                if usage
                else 0,
                ms=ms(),
                ok=True,
            )
        )
        text = response.text
        if not text:
            # Blocked by a safety filter, or an empty answer: treat as invalid output.
            return "{}"
        return text
