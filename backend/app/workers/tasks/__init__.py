"""Registry: job type name -> task. Add new tasks here."""

from app.services import processing
from app.workers.tasks import (
    compute_match,
    embed_candidate,
    embed_job,
    parse_document,
    purge_retention,
)
from app.workers.tasks.base import TaskSpec

TASKS: dict[str, TaskSpec] = {
    processing.PARSE_DOCUMENT: parse_document.TASK,
    processing.EMBED_CANDIDATE: embed_candidate.TASK,
    processing.EMBED_JOB: embed_job.TASK,
    processing.COMPUTE_MATCH: compute_match.TASK,
    processing.PURGE_RETENTION: purge_retention.TASK,
}
