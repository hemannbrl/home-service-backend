import pytest

from apps.ai_assistance.models import AIRequestKind
from apps.ai_assistance.services.field_capture import (
    create_finding_from_ai_request,
    draft_finding_from_note,
    draft_finding_from_photo,
    rewrite_finding,
)
from apps.customers.models import Customer
from apps.findings.models import Finding
from apps.inspection_templates.services.manage_template import (
    CreateTemplateCommand,
    create_template,
    publish_version,
)
from apps.inspections.services.create_inspection import (
    CreateInspectionCommand,
    create_inspection,
)
from apps.properties.models import Property
from shared.exceptions import ValidationError

pytestmark = pytest.mark.django_db

SCHEMA = {"sections": [{"key": "s", "title": "S", "fields": [
    {"key": "ok", "type": "boolean", "label": "OK?"}
]}]}


def _inspection(org):
    customer = Customer.objects.create(organization=org, name="Jane")
    prop = Property.objects.create(organization=org, customer=customer, address_line1="1 Main St")
    version = publish_version(
        version_id=create_template(
            CreateTemplateCommand(organization_id=org.id, name="T", schema=SCHEMA)
        ).id,
        organization_id=org.id,
    )
    return create_inspection(
        CreateInspectionCommand(
            organization_id=org.id, property_id=prop.id, template_version_id=version.id
        )
    )


def test_draft_from_note_is_a_suggest_draft(make_user, make_org):
    org = make_org(make_user())
    inspection = _inspection(org)
    draft = draft_finding_from_note(
        organization_id=org.id, inspection_id=inspection.id, note="cracked shingles south slope"
    )
    assert draft.kind == AIRequestKind.FINDING_FROM_NOTE
    assert draft.accepted is False
    assert draft.output_json["title"]
    # severity/urgency clamped to valid enum values
    assert draft.output_json["severity"] in {"info", "low", "medium", "high", "critical"}
    assert draft.output_json["estimated_urgency"] in {"routine", "soon", "urgent", "immediate"}
    # nothing written to the inspection yet
    assert Finding.objects.filter(inspection=inspection).count() == 0


def test_empty_note_rejected(make_org, make_user):
    org = make_org(make_user())
    inspection = _inspection(org)
    with pytest.raises(ValidationError):
        draft_finding_from_note(organization_id=org.id, inspection_id=inspection.id, note="   ")


def test_confirm_draft_creates_finding(make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    inspection = _inspection(org)
    draft = draft_finding_from_note(
        organization_id=org.id, inspection_id=inspection.id, note="gutter separation NE corner"
    )
    finding = create_finding_from_ai_request(
        request_id=draft.id, organization_id=org.id, accepted_by_id=owner.id
    )
    assert isinstance(finding, Finding)
    assert finding.inspection_id == inspection.id
    draft.refresh_from_db()
    assert draft.accepted is True
    assert draft.was_edited is False


def test_confirm_with_overrides_marks_edited(make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    inspection = _inspection(org)
    draft = draft_finding_from_note(
        organization_id=org.id, inspection_id=inspection.id, note="water stain in attic"
    )
    finding = create_finding_from_ai_request(
        request_id=draft.id,
        organization_id=org.id,
        accepted_by_id=owner.id,
        overrides={"severity": "high", "title": "Attic water staining"},
    )
    assert finding.severity == "high"
    assert finding.title == "Attic water staining"
    draft.refresh_from_db()
    assert draft.was_edited is True


def test_client_key_is_idempotent(make_org, make_user):
    org = make_org(make_user())
    inspection = _inspection(org)
    first = draft_finding_from_note(
        organization_id=org.id, inspection_id=inspection.id,
        note="corroded water heater fitting", client_key="capture-abc",
    )
    # Same key (a retry from the offline queue) returns the same draft, no duplicate.
    again = draft_finding_from_note(
        organization_id=org.id, inspection_id=inspection.id,
        note="corroded water heater fitting", client_key="capture-abc",
    )
    assert again.id == first.id
    from apps.ai_assistance.models import AIRequest, AIRequestKind
    assert AIRequest.objects.filter(
        organization=org, kind=AIRequestKind.FINDING_FROM_NOTE, client_key="capture-abc"
    ).count() == 1


def test_photo_finding_draft_then_confirm(make_user, make_org):
    import base64

    owner = make_user()
    org = make_org(owner)
    inspection = _inspection(org)
    img = base64.b64encode(b"fake-image-bytes").decode()
    draft = draft_finding_from_photo(
        organization_id=org.id, inspection_id=inspection.id, image_b64=img
    )
    assert draft.kind == AIRequestKind.PHOTO_TO_FINDING
    assert draft.model_name.startswith("fake-vision")
    assert Finding.objects.filter(inspection=inspection).count() == 0  # not filed yet

    finding = create_finding_from_ai_request(
        request_id=draft.id, organization_id=org.id, accepted_by_id=owner.id
    )
    assert finding.inspection_id == inspection.id


def test_photo_without_image_rejected(make_org, make_user):
    org = make_org(make_user())
    inspection = _inspection(org)
    with pytest.raises(ValidationError):
        draft_finding_from_photo(organization_id=org.id, inspection_id=inspection.id, image_b64="")


def test_rewrite_returns_polished_draft(make_org, make_user):
    org = make_org(make_user())
    inspection = _inspection(org)
    draft = rewrite_finding(
        organization_id=org.id, inspection_id=inspection.id, title="roof bad", note="shingles cracked"
    )
    assert draft.kind == AIRequestKind.REWRITE_FINDING
    assert draft.output_json["title"]
