"""Gemini embeddings adapter."""

import logging
import math

from google import genai
from google.genai import errors, types

from app.ai.llm.base import LLMError

logger = logging.getLogger(__name__)


def _unit(vector: list[float]) -> list[float]:
    # Reduced-dimension Gemini vectors aren't normalized; cosine needs comparable lengths.
    norm = math.sqrt(sum(v * v for v in vector)) or 1.0
    return [v / norm for v in vector]


class GeminiEmbeddings:
    def __init__(self, *, api_key: str, model: str, dimensions: int) -> None:
        self._client = genai.Client(api_key=api_key)
        self._model = model
        self.dimensions = dimensions
        self.model_version = f"gemini:{model}:{dimensions}"

    async def embed(self, texts: list[str]) -> list[list[float]]:
        try:
            result = await self._client.aio.models.embed_content(
                model=self._model,
                contents=texts,  # type: ignore[arg-type]  # the SDK stub rejects list[str]
                config=types.EmbedContentConfig(
                    task_type="SEMANTIC_SIMILARITY", output_dimensionality=self.dimensions
                ),
            )
        except errors.APIError as exc:
            logger.warning("embedding_api_error", extra={"status": exc.code})
            retryable = exc.code in (408, 429) or (exc.code or 500) >= 500
            raise LLMError(f"status_{exc.code}", retryable=retryable) from exc
        return [_unit(list(e.values or [])) for e in result.embeddings or []]
