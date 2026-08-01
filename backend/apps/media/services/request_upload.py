"""Create a MediaAsset row and hand back a signed direct-upload URL."""
from __future__ import annotations

import os
import uuid
from dataclasses import dataclass
from uuid import UUID

from django.conf import settings
from django.db import transaction

from apps.inspections.models import Inspection
from shared.exceptions import ValidationError
from shared.storage import PresignedUpload, get_storage

from ..models import MediaAsset, MediaType, ProcessingStatus

_EXT_BY_CONTENT_TYPE = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
    "image/heic": "heic",
    "application/pdf": "pdf",
}


@dataclass(frozen=True)
class RequestUploadCommand:
    organization_id: UUID
    uploaded_by_id: UUID
    filename: str
    content_type: str
    size_bytes: int
    inspection_id: UUID | None = None


def _build_storage_key(organization_id, inspection_id, asset_id, ext) -> str:
    if inspection_id:
        return f"organizations/{organization_id}/inspections/{inspection_id}/{asset_id}.{ext}"
    return f"organizations/{organization_id}/uploads/{asset_id}.{ext}"


@transaction.atomic
def request_upload(command: RequestUploadCommand) -> tuple[MediaAsset, PresignedUpload]:
    if command.content_type not in settings.MEDIA_ALLOWED_CONTENT_TYPES:
        raise ValidationError(f"Unsupported content type '{command.content_type}'.")
    if command.size_bytes <= 0 or command.size_bytes > settings.MEDIA_MAX_UPLOAD_BYTES:
        raise ValidationError("File size is outside the allowed range.")

    if command.inspection_id is not None:
        if not Inspection.objects.filter(
            id=command.inspection_id, organization_id=command.organization_id
        ).exists():
            raise ValidationError("Inspection not found in this organization.")

    media_type = (
        MediaType.DOCUMENT if command.content_type == "application/pdf" else MediaType.IMAGE
    )
    asset_id = uuid.uuid4()
    ext = _EXT_BY_CONTENT_TYPE.get(command.content_type, "bin")
    storage_key = _build_storage_key(
        command.organization_id, command.inspection_id, asset_id, ext
    )

    asset = MediaAsset.objects.create(
        id=asset_id,
        organization_id=command.organization_id,
        inspection_id=command.inspection_id,
        uploaded_by_id=command.uploaded_by_id,
        storage_key=storage_key,
        media_type=media_type,
        original_filename=os.path.basename(command.filename)[:255],
        content_type=command.content_type,
        size_bytes=command.size_bytes,
        processing_status=ProcessingStatus.PENDING,
    )

    presigned = get_storage().generate_upload_url(
        storage_key=storage_key,
        content_type=command.content_type,
        max_bytes=settings.MEDIA_MAX_UPLOAD_BYTES,
    )
    return asset, presigned
