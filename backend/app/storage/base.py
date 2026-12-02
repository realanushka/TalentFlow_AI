"""StorageClient protocol. Business code depends on this, never on a provider."""

from typing import Protocol

from app.core.errors import AppError


class StorageError(AppError):
    status, code, title = 502, "storage_error", "File storage is unavailable"


class StorageNotConfigured(AppError):
    status, code, title = 503, "storage_not_configured", "File storage is not configured"


class StorageClient(Protocol):
    async def upload(self, path: str, data: bytes, content_type: str) -> None: ...

    async def download(self, path: str) -> bytes: ...

    async def delete(self, path: str) -> None: ...

    async def signed_url(self, path: str, expires_in: int) -> str: ...
