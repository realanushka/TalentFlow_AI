"""Collects token counts and timings of LLM calls, for cost and latency tracking.

    with track_llm_usage() as calls:
        result = await parse_resume(llm, text)
    # calls: one LLMCall per provider request (a validation retry makes two)

Adapters call `report()`; outside a `track_llm_usage()` block it does nothing. Uses a
context variable, so concurrent requests never mix their numbers.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass


@dataclass(frozen=True)
class LLMCall:
    model: str
    input_tokens: int
    output_tokens: int
    ms: int
    ok: bool


_calls: ContextVar[list[LLMCall] | None] = ContextVar("llm_calls", default=None)


@contextmanager
def track_llm_usage() -> Iterator[list[LLMCall]]:
    calls: list[LLMCall] = []
    token = _calls.set(calls)
    try:
        yield calls
    finally:
        _calls.reset(token)


def report(call: LLMCall) -> None:
    calls = _calls.get()
    if calls is not None:
        calls.append(call)
