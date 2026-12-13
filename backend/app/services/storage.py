import logging
from functools import lru_cache
from uuid import UUID

from supabase import Client, create_client

from app.core.config import get_settings

logger = logging.getLogger("samjhly")


class StorageError(Exception):
    """Storage failed. The message is safe to show; the original error is in __cause__."""


@lru_cache
def _client() -> Client:
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_service_key:
        raise StorageError("File storage is not configured.")
    return create_client(settings.supabase_url, settings.supabase_service_key)


def _bucket():
    return _client().storage.from_(get_settings().supabase_bucket)


def build_storage_path(session_id: str, document_id: UUID) -> str:
    """Built only from ids. The user's file name is never part of the path."""
    return f"{session_id}/{document_id}.pdf"


def upload_pdf(path: str, data: bytes) -> None:
    try:
        _bucket().upload(path=path, file=data, file_options={"content-type": "application/pdf"})
    except Exception as error:  # noqa: BLE001 - supabase raises several error types
        logger.error("Storage upload failed: %s: %s", type(error).__name__, str(error)[:300])
        # TEMPORARY DEBUG: shows the real reason in the browser. Remove the detail after the storage problem is fixed.
        raise StorageError(
            f"The file could not be saved to storage. [debug: {type(error).__name__}: {str(error)[:200]}]"
        ) from error


def delete_file(path: str) -> None:
    try:
        _bucket().remove([path])
    except Exception as error:  # noqa: BLE001
        logger.error("Storage delete failed: %s: %s", type(error).__name__, str(error)[:300])
        raise StorageError("The file could not be deleted from storage.") from error


def _entry_name(entry) -> str | None:
    if isinstance(entry, dict):
        return entry.get("name")
    return getattr(entry, "name", None)


def file_exists(path: str) -> bool:
    folder, _, name = path.rpartition("/")
    try:
        entries = _bucket().list(folder, {"search": name, "limit": 10})
    except Exception as error:  # noqa: BLE001
        logger.error("Storage check failed: %s: %s", type(error).__name__, str(error)[:300])
        raise StorageError("The file could not be checked in storage.") from error
    return any(_entry_name(entry) == name for entry in entries)