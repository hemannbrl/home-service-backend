"""Mark an asset as uploaded and hand it to the processing pipeline."""
from __future__ import annotations

from uuid import UUID

from django.db import transaction

from shared.exceptions import ConflictError, NotFound
from shared.storage import get_storage

from ..models import MediaAsset, ProcessingStatus


@transaction.atomic
def complete_upload(*, asset_id: UUID, organization_id: UUID) -> MediaAsset:
    asset = (
        MediaAsset.objects.select_for_update()
        .filter(id=asset_id, organization_id=organization_id)
        .first()
    )
    if asset is None:
        raise NotFound("Media asset not found.")
    if asset.processing_status not in (ProcessingStatus.PENDING, ProcessingStatus.FAILED):
        raise ConflictError("This asset has already been submitted for processing.")

    # Confirm the object actually landed in storage before queuing work.
    if not get_storage().exists(asset.storage_key):
        raise ConflictError("Uploaded object not found in storage.")

    asset.processing_status = ProcessingStatus.UPLOADED
    asset.save(update_fields=["processing_status", "updated_at"])

    from ..tasks import process_media_asset

    transaction.on_commit(lambda: process_media_asset.delay(str(asset.id)))
    return asset
