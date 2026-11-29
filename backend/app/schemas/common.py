"""Shared response shapes."""

from typing import Any

from pydantic import BaseModel


class Problem(BaseModel):
    """RFC 7807 error body returned by every failing request."""

    type: str = "about:blank"
    title: str
    status: int
    code: str
    detail: str | None = None
    errors: list[dict[str, Any]] | None = None
