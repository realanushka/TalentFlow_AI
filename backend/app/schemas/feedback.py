"""In-app beta feedback."""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.models.enums import FeedbackCategory


class FeedbackCreate(BaseModel):
    category: FeedbackCategory
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=2000)]
    # The page's route template (e.g. "/jobs/[jobId]"), never a URL with ids or query strings.
    page: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] | None = None
    rating: int | None = Field(default=None, ge=1, le=5)


class FeedbackCreated(BaseModel):
    id: uuid.UUID
    created_at: datetime
