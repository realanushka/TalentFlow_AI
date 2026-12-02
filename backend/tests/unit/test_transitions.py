"""Allowed and forbidden pipeline stage moves, and job status changes."""

import pytest

from app.core.errors import BadRequest, Conflict
from app.models.enums import JobStatus
from app.models.enums import PipelineStage as S
from app.services.jobs.service import ALLOWED_STATUS_CHANGES
from app.services.pipeline.transitions import check_transition, requires_reason


@pytest.mark.parametrize(
    ("src", "dst"),
    [
        (S.APPLIED, S.SCREENING),
        (S.SCREENING, S.INTERVIEW),  # skipping ahead is fine
        (S.INTERVIEW, S.SCREENING),  # moving back is fine
        (S.OFFER, S.HIRED),
        (S.SHORTLISTED, S.REJECTED),
        (S.APPLIED, S.WITHDRAWN),
        (S.REJECTED, S.SCREENING),  # re-open
    ],
)
def test_allowed(src: S, dst: S) -> None:
    check_transition(src, dst)


@pytest.mark.parametrize(
    ("src", "dst", "error"),
    [
        (S.SCREENING, S.SCREENING, BadRequest),
        (S.HIRED, S.REJECTED, Conflict),
        (S.HIRED, S.OFFER, Conflict),
        (S.REJECTED, S.WITHDRAWN, Conflict),
        (S.WITHDRAWN, S.HIRED, Conflict),
    ],
)
def test_forbidden(src: S, dst: S, error: type[Exception]) -> None:
    with pytest.raises(error):
        check_transition(src, dst)


def test_reason_required_only_for_closing_stages() -> None:
    assert requires_reason(S.REJECTED) and requires_reason(S.WITHDRAWN)
    assert not requires_reason(S.INTERVIEW)


def test_job_status_lifecycle() -> None:
    assert JobStatus.OPEN in ALLOWED_STATUS_CHANGES[JobStatus.DRAFT]
    assert JobStatus.PAUSED not in ALLOWED_STATUS_CHANGES[JobStatus.DRAFT]
    assert JobStatus.OPEN in ALLOWED_STATUS_CHANGES[JobStatus.CLOSED]  # re-open
    assert JobStatus.DRAFT not in ALLOWED_STATUS_CHANGES[JobStatus.OPEN]
