from django.conf import settings
from django.db import models

from shared.models import BaseModel


class MediaType(models.TextChoices):
    IMAGE = "image", "Image"
    DOCUMENT = "document", "Document"


class ProcessingStatus(models.TextChoices):
    PENDING = "pending", "Pending upload"
    UPLOADED = "uploaded", "Uploaded, awaiting processing"
    PROCESSING = "processing", "Processing"
    READY = "ready", "Ready"
    FAILED = "failed", "Failed"


class MediaAsset(BaseModel):
    """A file uploaded for an inspection.

    The row is created before the upload so the API can hand back a signed URL; the
    browser uploads directly to object storage, then a worker validates and derives
    variants. Storage keys are opaque and tenant-scoped.
    """

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.PROTECT, related_name="media_assets"
    )
    inspection = models.ForeignKey(
        "inspections.Inspection",
        on_delete=models.CASCADE,
        related_name="media_assets",
        null=True,
        blank=True,
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="uploaded_media",
    )

    storage_key = models.CharField(max_length=512, unique=True)
    thumbnail_key = models.CharField(max_length=512, blank=True)
    media_type = models.CharField(max_length=16, choices=MediaType.choices, default=MediaType.IMAGE)
    original_filename = models.CharField(max_length=255)
    content_type = models.CharField(max_length=100)
    size_bytes = models.BigIntegerField(default=0)
    checksum = models.CharField(max_length=64, blank=True)
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    processing_status = models.CharField(
        max_length=16, choices=ProcessingStatus.choices, default=ProcessingStatus.PENDING
    )
    processing_error = models.CharField(max_length=500, blank=True)
    captured_at = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["organization", "inspection"]),
            models.Index(fields=["processing_status"]),
        ]

    def __str__(self):
        return self.original_filename

    @property
    def is_ready(self) -> bool:
        return self.processing_status == ProcessingStatus.READY
