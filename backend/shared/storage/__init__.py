"""Storage backend factory."""
from __future__ import annotations

from django.conf import settings
from django.utils.module_loading import import_string

from .base import PresignedUpload, StorageBackend

_backend: StorageBackend | None = None


def get_storage() -> StorageBackend:
    """Return the configured storage backend (cached per process)."""
    global _backend
    if _backend is None:
        _backend = import_string(settings.STORAGE_BACKEND)()
    return _backend


__all__ = ["get_storage", "StorageBackend", "PresignedUpload"]
