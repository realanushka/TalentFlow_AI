"""Registry: job type name -> task. Add new tasks here."""

from app.workers.tasks import parse_document
from app.workers.tasks.base import TaskSpec

TASKS: dict[str, TaskSpec] = {
    "parse_document": parse_document.TASK,
}
