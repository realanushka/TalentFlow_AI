"""Ask for JSON, validate with Pydantic, retry once with the validation errors, else fail.

Invalid model output never leaves this function, so it can never reach the database.
"""

import json
import logging

from pydantic import BaseModel, ValidationError

from app.ai.llm.base import LLMClient, LLMOutputInvalid

logger = logging.getLogger(__name__)


def _error_summary(exc: ValidationError | json.JSONDecodeError) -> str:
    if isinstance(exc, json.JSONDecodeError):
        return f"The answer was not valid JSON ({exc.msg} at position {exc.pos})."
    # Locations and messages only (never the input values, which hold resume text).
    lines = [
        f"- {'.'.join(str(p) for p in e['loc']) or '(root)'}: {e['msg']}" for e in exc.errors()[:20]
    ]
    return "The answer did not match the schema:\n" + "\n".join(lines)


async def structured_call[T: BaseModel](
    llm: LLMClient, *, system: str, prompt: str, schema: type[T]
) -> T:
    attempt_prompt = prompt
    for attempt in (1, 2):
        raw = await llm.generate_json(system=system, prompt=attempt_prompt, schema=schema)
        try:
            return schema.model_validate(json.loads(raw))
        except (json.JSONDecodeError, ValidationError) as exc:
            logger.warning(
                "llm_output_invalid", extra={"schema": schema.__name__, "attempt": attempt}
            )
            attempt_prompt = (
                f"{prompt}\n\n---\nYour previous answer was rejected. {_error_summary(exc)}\n"
                "Return corrected JSON that follows the schema exactly."
            )
    raise LLMOutputInvalid(schema.__name__)
