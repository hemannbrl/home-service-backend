"""S3-backed storage using presigned URLs."""
from __future__ import annotations

from functools import cached_property

from django.conf import settings

from .base import PresignedUpload, StorageBackend


class S3Storage(StorageBackend):
    def __init__(self):
        self.bucket = settings.AWS_STORAGE_BUCKET_NAME
        self.region = settings.AWS_S3_REGION_NAME

    @cached_property
    def _client(self):
        import boto3

        return boto3.client(
            "s3",
            region_name=self.region,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID or None,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY or None,
            endpoint_url=settings.AWS_S3_ENDPOINT_URL or None,
        )

    def generate_upload_url(self, *, storage_key, content_type, max_bytes) -> PresignedUpload:
        url = self._client.generate_presigned_url(
            "put_object",
            Params={"Bucket": self.bucket, "Key": storage_key, "ContentType": content_type},
            ExpiresIn=settings.MEDIA_UPLOAD_URL_TTL,
        )
        return PresignedUpload(
            url=url,
            method="PUT",
            headers={"Content-Type": content_type},
            storage_key=storage_key,
        )

    def generate_download_url(self, *, storage_key, expires_in=3600) -> str:
        return self._client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": storage_key},
            ExpiresIn=expires_in,
        )

    def exists(self, storage_key) -> bool:
        from botocore.exceptions import ClientError

        try:
            self._client.head_object(Bucket=self.bucket, Key=storage_key)
            return True
        except ClientError:
            return False

    def read_bytes(self, storage_key) -> bytes:
        obj = self._client.get_object(Bucket=self.bucket, Key=storage_key)
        return obj["Body"].read()

    def write_bytes(self, *, storage_key, data, content_type) -> None:
        self._client.put_object(
            Bucket=self.bucket, Key=storage_key, Body=data, ContentType=content_type
        )

    def delete(self, storage_key) -> None:
        self._client.delete_object(Bucket=self.bucket, Key=storage_key)
