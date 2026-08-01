import io

import pytest

from apps.media.models import ProcessingStatus
from apps.media.services.request_upload import RequestUploadCommand, request_upload
from apps.media.tasks import process_media_asset
from shared.exceptions import ValidationError
from shared.storage import get_storage

pytestmark = pytest.mark.django_db


def _jpeg_bytes(size=(800, 600)):
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", size, (120, 140, 160)).save(buffer, format="JPEG")
    return buffer.getvalue()


def test_request_upload_returns_signed_url(make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    asset, presigned = request_upload(
        RequestUploadCommand(
            organization_id=org.id,
            uploaded_by_id=owner.id,
            filename="roof.jpg",
            content_type="image/jpeg",
            size_bytes=1000,
        )
    )
    assert asset.processing_status == ProcessingStatus.PENDING
    assert presigned.storage_key.startswith(f"organizations/{org.id}/")
    assert presigned.method == "PUT"


def test_request_upload_rejects_bad_content_type(make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    with pytest.raises(ValidationError):
        request_upload(
            RequestUploadCommand(
                organization_id=org.id,
                uploaded_by_id=owner.id,
                filename="x.exe",
                content_type="application/x-msdownload",
                size_bytes=10,
            )
        )


def test_processing_generates_thumbnail_and_dimensions(make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    asset, presigned = request_upload(
        RequestUploadCommand(
            organization_id=org.id,
            uploaded_by_id=owner.id,
            filename="roof.jpg",
            content_type="image/jpeg",
            size_bytes=5000,
        )
    )
    # Simulate the browser having uploaded the object to storage.
    get_storage().write_bytes(
        storage_key=asset.storage_key, data=_jpeg_bytes(), content_type="image/jpeg"
    )

    process_media_asset(str(asset.id))

    asset.refresh_from_db()
    assert asset.processing_status == ProcessingStatus.READY
    assert asset.width == 800 and asset.height == 600
    assert asset.thumbnail_key
    assert asset.checksum
    assert get_storage().exists(asset.thumbnail_key)


def test_processing_fails_on_content_mismatch(make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    asset, _ = request_upload(
        RequestUploadCommand(
            organization_id=org.id,
            uploaded_by_id=owner.id,
            filename="fake.pdf",
            content_type="application/pdf",
            size_bytes=100,
        )
    )
    get_storage().write_bytes(
        storage_key=asset.storage_key, data=b"not really a pdf", content_type="application/pdf"
    )
    # The task rejects a payload whose bytes don't match the declared content type.
    with pytest.raises(ValueError):
        process_media_asset(str(asset.id))
    asset.refresh_from_db()
    assert asset.processing_status == ProcessingStatus.FAILED
