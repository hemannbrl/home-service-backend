"""HSI-22: orphaned PENDING media are reaped."""
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.media.models import MediaAsset, ProcessingStatus
from apps.media.tasks import cleanup_pending_media

pytestmark = pytest.mark.django_db


def test_cleanup_reaps_old_pending_assets(make_user, make_org):
    org = make_org(make_user())
    asset = MediaAsset.objects.create(
        organization=org, storage_key=f"organizations/{org.id}/uploads/x.jpg",
        original_filename="x.jpg", content_type="image/jpeg", size_bytes=1,
        processing_status=ProcessingStatus.PENDING,
    )
    # Backdate it past the cleanup threshold (created_at is auto_now_add).
    MediaAsset.objects.filter(pk=asset.pk).update(
        created_at=timezone.now() - timedelta(hours=48)
    )
    reaped = cleanup_pending_media(max_age_hours=24)
    assert reaped == 1
    assert not MediaAsset.objects.filter(pk=asset.pk).exists()


def test_cleanup_keeps_recent_and_ready_assets(make_user, make_org):
    org = make_org(make_user())
    MediaAsset.objects.create(
        organization=org, storage_key="k1", original_filename="a", content_type="image/jpeg",
        size_bytes=1, processing_status=ProcessingStatus.PENDING,  # recent
    )
    MediaAsset.objects.create(
        organization=org, storage_key="k2", original_filename="b", content_type="image/jpeg",
        size_bytes=1, processing_status=ProcessingStatus.READY,  # not pending
    )
    assert cleanup_pending_media(max_age_hours=24) == 0
    assert MediaAsset.objects.count() == 2
