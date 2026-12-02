"""Deterministic fake embeddings for tests: bag-of-words hashed into a small vector.

Texts sharing words get similar vectors, so similarity tests behave sensibly.
"""

import hashlib
import math
import re

_WORD = re.compile(r"[a-z0-9+#]+")


class FakeEmbeddings:
    model_version = "fake:embed-v1"

    def __init__(self, dimensions: int = 768) -> None:
        self.dimensions = dimensions
        self.calls = 0

    def _vector(self, text: str) -> list[float]:
        vec = [0.0] * self.dimensions
        for word in _WORD.findall(text.lower()):
            bucket = int(hashlib.md5(word.encode()).hexdigest(), 16) % self.dimensions
            vec[bucket] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    async def embed(self, texts: list[str]) -> list[list[float]]:
        self.calls += 1
        return [self._vector(t) for t in texts]
