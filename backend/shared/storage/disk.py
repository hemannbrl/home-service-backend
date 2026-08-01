"""Disk-backed storage for local development.

Like MemoryStorage it backs the DEBUG-only `/_dev_upload` and `/_dev_media`
endpoints, but persists bytes to a directory on disk so uploaded photos and
generated report PDFs survive server restarts / auto-reloads (the in-memory
backend loses everything on each reload, which makes local testing fragile).
"""
from __future__ import annotations

from pathlib import Path

from django.conf import settings

from .base import PresignedUpload, StorageBackend


def _base() -> str:
    return getattr(settings, "MEDIA_DEV_BASE_URL", "").rstrip("/")


def _root() -> Path:
    return Path(getattr(settings, "DEV_STORAGE_ROOT", "/tmp/hs_media"))


class DiskStorage(StorageBackend):
    def _path(self, storage_key: str) -> Path:
        # Contain the key under the root; strip any leading slashes so it can't escape.
        return _root() / storage_key.lstrip("/")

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
        return self._path(storage_key).exists()

    def read_bytes(self, storage_key) -> bytes:
        return self._path(storage_key).read_bytes()

    def write_bytes(self, *, storage_key, data, content_type) -> None:
        path = self._path(storage_key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def delete(self, storage_key) -> None:
        self._path(storage_key).unlink(missing_ok=True)
