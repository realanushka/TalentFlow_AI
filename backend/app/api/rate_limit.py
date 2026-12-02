"""Per-user rate limits for expensive or abusable endpoints (uploads, AI, invitations).

A sliding window kept in memory: fine for one API process (the free-tier deployment).
With several processes it would need a shared store such as Redis; the dependency
interface stays the same. The organization-wide daily cap on resume processing is
separate and lives in the database (ORG_DAILY_PROCESSING_LIMIT), so it holds across
processes and restarts.
"""

import math
import time
from collections import defaultdict, deque
from collections.abc import Awaitable, Callable

from app.api.deps import CurrentUser
from app.core.config import settings
from app.core.errors import TooManyRequests

_hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)


def reset() -> None:
    """Forget all counters (tests)."""
    _hits.clear()


def rate_limit(
    bucket: str, limit: Callable[[], int], window_seconds: float, *, what: str
) -> Callable[[CurrentUser], Awaitable[None]]:
    """FastAPI dependency: at most `limit()` calls per `window_seconds` per user.

    `limit` is a callable so settings changes (and tests) take effect without restarts.
    """

    async def check(user: CurrentUser) -> None:
        if not settings.RATE_LIMIT_ENABLED:
            return
        now = time.monotonic()
        hits = _hits[(bucket, str(user.id))]
        while hits and hits[0] <= now - window_seconds:
            hits.popleft()
        if len(hits) >= limit():
            retry_after = max(1, math.ceil(hits[0] + window_seconds - now))
            raise TooManyRequests(
                f"Too many {what}. Please wait {retry_after} seconds and try again.",
                code="rate_limited",
                headers={"Retry-After": str(retry_after)},
            )
        hits.append(now)

    return check


limit_uploads = rate_limit(
    "upload", lambda: settings.RATE_LIMIT_UPLOADS_PER_MINUTE, 60, what="uploads"
)
limit_ai = rate_limit("ai", lambda: settings.RATE_LIMIT_AI_PER_MINUTE, 60, what="AI requests")
limit_invites = rate_limit(
    "invite", lambda: settings.RATE_LIMIT_INVITES_PER_HOUR, 3600, what="invitations"
)
