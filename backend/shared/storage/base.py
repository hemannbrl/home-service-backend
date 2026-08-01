"""Storage backend interface.

Large uploads never pass through Django memory: the browser uploads directly to
object storage using a signed URL, and a background worker later reads the object
to process it. Both the API and the worker talk to storage only through this
interface, so S3 can be swapped for a local backend in tests.
"""
from __future__ import annotations

import abc
from dataclasses import dataclass


@dataclass(frozen=True)
class PresignedUpload:
    url: str
    method: str
    headers: dict[str, str]
    storage_key: str


class StorageBackend(abc.ABC):
    @abc.abstractmethod
    def generate_upload_url(self, *, storage_key: str, content_type: str, max_bytes: int) -> PresignedUpload:
        ...

    @abc.abstractmethod
    def generate_download_url(self, *, storage_key: str, expires_in: int = 3600) -> str:
        ...

    @abc.abstractmethod
    def exists(self, storage_key: str) -> bool:
        ...

    @abc.abstractmethod
    def read_bytes(self, storage_key: str) -> bytes:
        ...

    @abc.abstractmethod
    def write_bytes(self, *, storage_key: str, data: bytes, content_type: str) -> None:
        ...

    @abc.abstractmethod
    def delete(self, storage_key: str) -> None:
        ...
