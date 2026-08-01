"""Background processing for uploaded media.

Runs off the request path: validates the file is really an image, corrects EXIF
orientation, strips metadata, derives a thumbnail, records dimensions and a
checksum, then marks the asset ready. PDFs are validated by signature only.
"""
from __future__ import annotations

import hashlib
import io
import logging

from celery import shared_task
from django.conf import settings

from shared.storage import get_storage

from .models import MediaAsset, MediaType, ProcessingStatus

logger = logging.getLogger(__name__)

_IMAGE_MAGIC = {
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"RIFF": "image/webp",
}
_PDF_MAGIC = b"%PDF-"


def _sniff_matches(data: bytes, declared: str) -> bool:
    if declared == "application/pdf":
        return data[:5] == _PDF_MAGIC
    for magic in _IMAGE_MAGIC:
        if data[: len(magic)] == magic:
            return True
    # HEIC and other containers: fall back to trusting Pillow's decode below.
    return declared.startswith("image/")


@shared_task(bind=True, max_retries=3, default_retry_delay=10)
def process_media_asset(self, asset_id: str):
    asset = MediaAsset.objects.filter(id=asset_id).first()
    if asset is None:
        logger.warning("process_media_asset: asset %s missing", asset_id)
        return

    asset.processing_status = ProcessingStatus.PROCESSING
    asset.save(update_fields=["processing_status", "updated_at"])

    storage = get_storage()
    try:
        data = storage.read_bytes(asset.storage_key)
        asset.size_bytes = len(data)
        asset.checksum = hashlib.sha256(data).hexdigest()

        if not _sniff_matches(data, asset.content_type):
            raise ValueError("File signature does not match its declared content type.")

        if asset.media_type == MediaType.IMAGE:
            _process_image(asset, data, storage)

        asset.processing_status = ProcessingStatus.READY
        asset.processing_error = ""
        asset.save()
    except Exception as exc:  # noqa: BLE001
        logger.exception("Media processing failed for %s", asset_id)
        asset.processing_status = ProcessingStatus.FAILED
        asset.processing_error = str(exc)[:500]
        asset.save(update_fields=["processing_status", "processing_error", "updated_at"])
        raise


def _process_image(asset: MediaAsset, data: bytes, storage) -> None:
    from PIL import Image, ImageOps

    with Image.open(io.BytesIO(data)) as img:
        img = ImageOps.exif_transpose(img)  # apply and drop orientation
        asset.width, asset.height = img.size

        exif = getattr(img, "_getexif", lambda: None)() or {}
        captured = exif.get(36867)  # DateTimeOriginal
        if captured:
            asset.metadata["captured_at_raw"] = str(captured)

        thumb = img.convert("RGB")
        thumb.thumbnail(settings.MEDIA_THUMBNAIL_SIZE)
        buffer = io.BytesIO()
        thumb.save(buffer, format="JPEG", quality=82)

    thumb_key = f"{asset.storage_key}.thumb.jpg"
    storage.write_bytes(storage_key=thumb_key, data=buffer.getvalue(), content_type="image/jpeg")
    asset.thumbnail_key = thumb_key


@shared_task
def cleanup_pending_media(max_age_hours: int = 24, limit: int = 200):
    """HSI-22: reap orphaned uploads.

    A MediaAsset stays PENDING if the client requested a signed URL but never
    called complete_upload. This deletes such rows (and any storage object) older
    than max_age_hours so stale assets don't accumulate.
    """
    from datetime import timedelta

    from django.utils import timezone

    cutoff = timezone.now() - timedelta(hours=max_age_hours)
    stale = MediaAsset.objects.filter(
        processing_status=ProcessingStatus.PENDING, created_at__lt=cutoff
    )[:limit]
    storage = get_storage()
    reaped = 0
    for asset in list(stale):
        try:
            storage.delete(asset.storage_key)
        except Exception:  # noqa: BLE001
            pass
        asset.delete()
        reaped += 1
    if reaped:
        logger.info("cleanup_pending_media reaped %s stale assets", reaped)
    return reaped
