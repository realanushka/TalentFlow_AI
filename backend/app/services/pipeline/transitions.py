"""Which pipeline stage moves are allowed.

applied → screening → shortlisted → interview → offer → hired
Active stages can move forward or back (recruiters correct mistakes).
Any active stage → rejected / withdrawn (a reason is required).
rejected / withdrawn → any active stage (re-open).
hired is final.
"""

from app.core.errors import BadRequest, Conflict
from app.models.enums import PipelineStage

ACTIVE_STAGES: tuple[PipelineStage, ...] = (
    PipelineStage.APPLIED,
    PipelineStage.SCREENING,
    PipelineStage.SHORTLISTED,
    PipelineStage.INTERVIEW,
    PipelineStage.OFFER,
)
CLOSED_STAGES = frozenset({PipelineStage.REJECTED, PipelineStage.WITHDRAWN})
BOARD_ORDER: tuple[PipelineStage, ...] = (
    *ACTIVE_STAGES,
    PipelineStage.HIRED,
    PipelineStage.REJECTED,
    PipelineStage.WITHDRAWN,
)


def requires_reason(to_stage: PipelineStage) -> bool:
    return to_stage in CLOSED_STAGES


def check_transition(from_stage: PipelineStage, to_stage: PipelineStage) -> None:
    if from_stage == to_stage:
        raise BadRequest("The application is already in this stage", code="no_change")
    if from_stage == PipelineStage.HIRED:
        raise Conflict("Hired is a final stage", code="invalid_transition")
    if from_stage in CLOSED_STAGES and to_stage not in ACTIVE_STAGES:
        raise Conflict(
            "Re-open a rejected or withdrawn application to an active stage first",
            code="invalid_transition",
        )
