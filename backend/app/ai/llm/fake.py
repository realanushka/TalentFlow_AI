"""Fake LLM for tests: fast, free and deterministic. Never calls the network."""

import json
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel

Responder = Callable[[str, type[BaseModel]], Any]


class FakeLLM:
    """Answers come from, in order: queued replies, a responder per schema, or `{}`.

    A reply can be a dict (sent as JSON), a raw string (to simulate broken output)
    or an Exception instance (raised, to simulate provider errors).
    """

    model_version = "fake:test-model"

    def __init__(self) -> None:
        self.queue: list[Any] = []
        self.responders: dict[str, Responder] = {}
        self.calls: list[dict[str, Any]] = []

    def respond(self, schema: type[BaseModel], responder: Responder) -> None:
        self.responders[schema.__name__] = responder

    async def generate_json(self, *, system: str, prompt: str, schema: type[BaseModel]) -> str:
        self.calls.append({"system": system, "prompt": prompt, "schema": schema.__name__})
        if self.queue:
            reply = self.queue.pop(0)
        elif schema.__name__ in self.responders:
            reply = self.responders[schema.__name__](prompt, schema)
        else:
            reply = {}
        if isinstance(reply, Exception):
            raise reply
        return reply if isinstance(reply, str) else json.dumps(reply)
