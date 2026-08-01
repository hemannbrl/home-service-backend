"""In-memory storage backend for local development and tests.

Presigned "URLs" point at real DEBUG-only endpoints (`/_dev_upload/`, `/_dev_media/`)
that read/write this process-global store, so the full media pipeline (signed
upload → browser PUT → processing → display) works locally without S3.
"""
from __future__ import annotations

from django.conf import settings

from .base import PresignedUpload, StorageBackend

_STORE: dict[str, bytes] = {}


def _base() -> str:
    return getattr(settings, "MEDIA_DEV_BASE_URL", "http://localhost:8001").rstrip("/")


class MemoryStorage(StorageBackend):
    def generate_upload_url(self, *, storage_key, content_type, max_bytes) -> PresignedUpload:
        return PresignedUpload(
            url=f"{_base()}/_dev_upload/{storage_key}",
            method="PUT",
            headers={"Content-Type": content_type},
            storage_key=storage_key,
        )

    def generate_download_url(self, *, storage_key, expires_in=3600) -> str:
        return f"{_base()}/_dev_media/{storage_key}"

    def exists(self, storage_key) -> bool:
        return storage_key in _STORE

    def read_bytes(self, storage_key) -> bytes:
        return _STORE[storage_key]

    def write_bytes(self, *, storage_key, data, content_type) -> None:
        _STORE[storage_key] = data

    def delete(self, storage_key) -> None:
        _STORE.pop(storage_key, None)
