"""Picks the embedding adapter from settings. Tests swap in a fake with `set_embeddings`."""

from app.ai.embeddings.base import EmbeddingClient
from app.core.config import settings

_override: EmbeddingClient | None = None
_cached: EmbeddingClient | None = None


def get_embeddings() -> EmbeddingClient | None:
    """None when embeddings are switched off: matching then skips semantic similarity."""
    global _cached
    if _override is not None:
        return _override
    if _cached is not None:
        return _cached
    provider = (settings.EMBEDDING_PROVIDER or "").lower()
    if provider == "gemini" and settings.EMBEDDING_API_KEY and settings.EMBEDDING_MODEL:
        from app.ai.embeddings.gemini import GeminiEmbeddings

        _cached = GeminiEmbeddings(
            api_key=settings.EMBEDDING_API_KEY,
            model=settings.EMBEDDING_MODEL,
            dimensions=settings.EMBEDDING_DIMENSIONS,
        )
        return _cached
    return None


def set_embeddings(client: EmbeddingClient | None) -> None:
    global _override
    _override = client
