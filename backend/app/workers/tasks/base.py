"""Task contract shared by the runner and every task."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings.base import EmbeddingClient
from app.ai.llm.base import LLMError
from app.core.tenancy import TenantContext

TaskFn = Callable[[AsyncSession, TenantContext, dict[str, Any]], Awaitable[None]]
FailureFn = Callable[[AsyncSession, TenantContext, dict[str, Any], str], Awaitable[None]]


class PermanentTaskError(Exception):
    """Retrying won't help (e.g. a scanned PDF). The job fails immediately with `code`."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class TaskSpec:
    run: TaskFn
    # Runs in its own committed transaction before `run`, so the UI sees progress.
    on_start: TaskFn | None = None
    # Runs when the job finally fails (no retries left, or a PermanentTaskError).
    on_failure: FailureFn | None = None


async def embed_or_raise(client: EmbeddingClient, texts: list[str]) -> list[list[float]]:
    """Embed, turning non-retryable provider errors into a permanent failure."""
    try:
        vectors = await client.embed(texts)
    except LLMError as exc:
        if not exc.retryable:
            raise PermanentTaskError(exc.code) from exc
        raise
    if len(vectors) != len(texts) or any(len(v) != client.dimensions for v in vectors):
        raise PermanentTaskError("embedding_dimension_mismatch")
    return vectors
