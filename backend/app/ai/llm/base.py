"""The LLM contract every provider adapter implements.

Adapters only move text: prompt in, JSON text out. Validation against the Pydantic
schema (and the one retry with the validation errors) lives in `structured.py`, so it
behaves the same whatever provider is configured.
"""

from typing import Protocol

from pydantic import BaseModel


class LLMError(Exception):
    """The provider call failed. `retryable` errors (timeout, 429, 5xx) are retried by
    the worker with backoff; the rest (bad key, unknown model) fail straight away."""

    def __init__(self, detail: str, *, retryable: bool = True) -> None:
        super().__init__(detail)
        self.retryable = retryable
        self.code = "llm_unavailable" if retryable else "llm_config_error"


class LLMNotConfigured(Exception):
    code = "llm_not_configured"


class LLMOutputInvalid(Exception):
    """The model's answer still didn't match the schema after the retry."""

    code = "llm_invalid_output"


class LLMClient(Protocol):
    # Saved with every result, e.g. "gemini:gemini-2.5-flash".
    model_version: str

    async def generate_json(self, *, system: str, prompt: str, schema: type[BaseModel]) -> str:
        """Return the model's raw JSON text for `prompt`, asked to follow `schema`."""
        ...
