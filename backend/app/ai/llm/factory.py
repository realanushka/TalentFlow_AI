"""Picks the LLM adapter from settings. Tests swap in a fake with `set_llm`."""

from app.ai.llm.base import LLMClient, LLMNotConfigured
from app.core.config import settings

_override: LLMClient | None = None
_cached: LLMClient | None = None


def llm_configured() -> bool:
    return _override is not None or bool(settings.LLM_PROVIDER)


def get_llm() -> LLMClient:
    global _cached
    if _override is not None:
        return _override
    if _cached is not None:
        return _cached
    provider = (settings.LLM_PROVIDER or "").lower()
    if provider == "gemini":
        if not settings.LLM_API_KEY or not settings.LLM_MODEL:
            raise LLMNotConfigured("LLM_API_KEY and LLM_MODEL are required")
        from app.ai.llm.gemini_client import GeminiClient

        _cached = GeminiClient(
            api_key=settings.LLM_API_KEY,
            model=settings.LLM_MODEL,
            timeout_seconds=settings.LLM_TIMEOUT_SECONDS,
            fallback_models=[m.strip() for m in settings.LLM_FALLBACK_MODELS.split(",")],
            retries=settings.LLM_RETRIES,
            retry_base_seconds=settings.LLM_RETRY_BASE_SECONDS,
        )
        return _cached
    raise LLMNotConfigured(f"Unsupported LLM_PROVIDER: {provider or '(empty)'}")


def set_llm(client: LLMClient | None) -> None:
    global _override
    _override = client
