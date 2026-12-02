"""The embedding contract every provider adapter implements."""

from typing import Protocol


class EmbeddingClient(Protocol):
    model_version: str  # saved next to every vector, e.g. "gemini:gemini-embedding-001"
    dimensions: int

    async def embed(self, texts: list[str]) -> list[list[float]]: ...
