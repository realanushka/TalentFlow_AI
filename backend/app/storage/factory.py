"""Returns the configured StorageClient. Tests swap it with `set_storage()`."""

from app.core.config import settings
from app.storage.base import StorageClient, StorageNotConfigured
from app.storage.supabase_storage import SupabaseStorage

_storage: StorageClient | None = None


def get_storage() -> StorageClient:
    global _storage
    if _storage is None:
        if not (settings.SUPABASE_URL and settings.SUPABASE_SERVICE_ROLE_KEY):
            raise StorageNotConfigured(
                "Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in backend/.env"
            )
        _storage = SupabaseStorage(
            settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY, settings.STORAGE_BUCKET
        )
    return _storage


def set_storage(storage: StorageClient | None) -> None:
    global _storage
    _storage = storage
