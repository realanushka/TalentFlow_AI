"""In-memory storage for tests: fast, isolated, no network."""

import time

from app.storage.base import StorageError


class InMemoryStorage:
    def __init__(self) -> None:
        self.objects: dict[str, tuple[bytes, str]] = {}

    async def upload(self, path: str, data: bytes, content_type: str) -> None:
        if path in self.objects:
            raise StorageError("Object already exists")
        self.objects[path] = (data, content_type)

    async def download(self, path: str) -> bytes:
        if path not in self.objects:
            raise StorageError("Object not found")
        return self.objects[path][0]

    async def delete(self, path: str) -> None:
        self.objects.pop(path, None)

    async def signed_url(self, path: str, expires_in: int) -> str:
        if path not in self.objects:
            raise StorageError("Object not found")
        return f"memory://{path}?expires={int(time.time()) + expires_in}"
