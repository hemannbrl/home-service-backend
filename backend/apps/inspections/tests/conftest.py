import pytest

from apps.customers.models import Customer
from apps.inspection_templates.services.manage_template import (
    CreateTemplateCommand,
    create_template,
    publish_version,
)
from apps.properties.models import Property

SCHEMA = {
    "sections": [
        {
            "key": "exterior",
            "title": "Exterior",
            "fields": [
                {"key": "roof_ok", "type": "boolean", "label": "Roof OK?", "required": True},
                {"key": "notes", "type": "long_text", "label": "Notes"},
                {"key": "roof_photos", "type": "photo", "label": "Photos", "required": True},
            ],
        }
    ]
}


@pytest.fixture
def published_version(make_user, make_org):
    def _make(org):
        version = create_template(
            CreateTemplateCommand(organization_id=org.id, name="Roof", schema=SCHEMA)
        )
        return publish_version(version_id=version.id, organization_id=org.id)

    return _make


@pytest.fixture
def make_ready_asset(db):
    """Create a fully-processed MediaAsset and return its id as a string."""
    import uuid

    from apps.media.models import MediaAsset, ProcessingStatus

    def _make(organization, inspection=None):
        asset_id = uuid.uuid4()
        MediaAsset.objects.create(
            id=asset_id,
            organization=organization,
            inspection=inspection,
            storage_key=f"organizations/{organization.id}/uploads/{asset_id}.jpg",
            original_filename="photo.jpg",
            content_type="image/jpeg",
            size_bytes=1000,
            processing_status=ProcessingStatus.READY,
        )
        return str(asset_id)

    return _make


@pytest.fixture
def inspection_setup(make_user, make_org, published_version):
    """Return (owner, org, property, version) ready to create an inspection."""
    owner = make_user()
    org = make_org(owner)
    customer = Customer.objects.create(organization=org, name="Jane")
    prop = Property.objects.create(
        organization=org, customer=customer, address_line1="1 Main St"
    )
    version = published_version(org)
    return owner, org, prop, version
