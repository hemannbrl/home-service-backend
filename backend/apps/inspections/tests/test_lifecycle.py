import pytest

from apps.inspections.enums import InspectionStatus
from apps.inspections.services.create_inspection import (
    CreateInspectionCommand,
    create_inspection,
)
from apps.inspections.services.save_response import SaveResponseCommand, save_response
from apps.inspections.services.transitions import (
    InspectionActionCommand,
    approve_inspection,
    start_review,
    submit_inspection,
)
from shared.exceptions import ConflictError, ValidationError

pytestmark = pytest.mark.django_db


def _create(org, prop, version):
    return create_inspection(
        CreateInspectionCommand(
            organization_id=org.id,
            property_id=prop.id,
            template_version_id=version.id,
        )
    )


def test_create_assigns_reference_and_draft(inspection_setup):
    _owner, org, prop, version = inspection_setup
    inspection = _create(org, prop, version)
    assert inspection.reference == "INSP-000001"
    assert inspection.status == InspectionStatus.DRAFT


def test_saving_response_starts_fieldwork(inspection_setup):
    _owner, org, prop, version = inspection_setup
    inspection = _create(org, prop, version)

    save_response(
        SaveResponseCommand(
            inspection_id=inspection.id,
            organization_id=org.id,
            field_key="roof_ok",
            value=True,
        )
    )
    inspection.refresh_from_db()
    assert inspection.status == InspectionStatus.IN_PROGRESS
    assert inspection.started_at is not None


def test_save_response_type_checked(inspection_setup):
    _owner, org, prop, version = inspection_setup
    inspection = _create(org, prop, version)
    with pytest.raises(ValidationError):
        save_response(
            SaveResponseCommand(
                inspection_id=inspection.id,
                organization_id=org.id,
                field_key="roof_ok",
                value="not-a-boolean",
            )
        )


def test_submit_requires_required_fields(inspection_setup):
    _owner, org, prop, version = inspection_setup
    inspection = _create(org, prop, version)
    # Start fieldwork but leave required roof_photos empty.
    save_response(
        SaveResponseCommand(
            inspection_id=inspection.id, organization_id=org.id, field_key="roof_ok", value=True
        )
    )
    with pytest.raises(ValidationError):
        submit_inspection(
            InspectionActionCommand(inspection_id=inspection.id, organization_id=org.id)
        )


def test_full_happy_path(inspection_setup, make_ready_asset):
    owner, org, prop, version = inspection_setup
    inspection = _create(org, prop, version)
    for key, value in [("roof_ok", True), ("roof_photos", [make_ready_asset(org)])]:
        save_response(
            SaveResponseCommand(
                inspection_id=inspection.id, organization_id=org.id, field_key=key, value=value
            )
        )

    submit_inspection(InspectionActionCommand(inspection_id=inspection.id, organization_id=org.id))
    inspection.refresh_from_db()
    assert inspection.status == InspectionStatus.SUBMITTED
    assert inspection.completed_at is not None

    start_review(InspectionActionCommand(inspection_id=inspection.id, organization_id=org.id))
    approve_inspection(
        InspectionActionCommand(
            inspection_id=inspection.id, organization_id=org.id, actor_id=owner.id
        )
    )
    inspection.refresh_from_db()
    assert inspection.status == InspectionStatus.APPROVED
    assert inspection.reviewed_by_id == owner.id


def test_cannot_edit_after_submit(inspection_setup, make_ready_asset):
    _owner, org, prop, version = inspection_setup
    inspection = _create(org, prop, version)
    for key, value in [("roof_ok", True), ("roof_photos", [make_ready_asset(org)])]:
        save_response(
            SaveResponseCommand(
                inspection_id=inspection.id, organization_id=org.id, field_key=key, value=value
            )
        )
    submit_inspection(InspectionActionCommand(inspection_id=inspection.id, organization_id=org.id))

    with pytest.raises(ConflictError):
        save_response(
            SaveResponseCommand(
                inspection_id=inspection.id, organization_id=org.id, field_key="roof_ok", value=False
            )
        )


def test_create_rejects_unpublished_version(inspection_setup, make_org, make_user):
    from apps.inspection_templates.services.manage_template import (
        CreateTemplateCommand,
        create_template,
    )

    _owner, org, prop, _version = inspection_setup
    draft = create_template(
        CreateTemplateCommand(organization_id=org.id, name="Draft", schema={"sections": []})
    )
    with pytest.raises(ValidationError):
        create_inspection(
            CreateInspectionCommand(
                organization_id=org.id,
                property_id=prop.id,
                template_version_id=draft.id,
            )
        )
