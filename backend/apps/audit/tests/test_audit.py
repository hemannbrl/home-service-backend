import pytest

from apps.audit.models import AuditEvent
from apps.audit.services import record_audit

pytestmark = pytest.mark.django_db


def test_record_audit_writes_event(make_user, make_org):
    org = make_org(make_user())
    event = record_audit(
        action="template.changed",
        organization_id=org.id,
        object_type="template",
        object_id="abc",
        metadata={"field": "value"},
    )
    assert event.pk
    assert AuditEvent.objects.filter(action="template.changed").exists()


def test_inspection_lifecycle_is_audited(make_user, make_org, django_capture_on_commit_callbacks):
    from apps.customers.models import Customer
    from apps.inspection_templates.services.manage_template import (
        CreateTemplateCommand,
        create_template,
        publish_version,
    )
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
    from apps.properties.models import Property

    owner = make_user()
    org = make_org(owner)
    customer = Customer.objects.create(organization=org, name="Jane")
    prop = Property.objects.create(organization=org, customer=customer, address_line1="1 Main St")
    version = publish_version(
        version_id=create_template(
            CreateTemplateCommand(
                organization_id=org.id, name="T",
                schema={"sections": [{"key": "s", "title": "S", "fields": [
                    {"key": "ok", "type": "boolean", "label": "OK?", "required": True}]}]},
            )
        ).id,
        organization_id=org.id,
    )
    inspection = create_inspection(
        CreateInspectionCommand(
            organization_id=org.id, property_id=prop.id, template_version_id=version.id
        )
    )
    save_response(
        SaveResponseCommand(
            inspection_id=inspection.id, organization_id=org.id, field_key="ok", value=True
        )
    )
    with django_capture_on_commit_callbacks(execute=True):
        submit_inspection(InspectionActionCommand(inspection_id=inspection.id, organization_id=org.id))
    start_review(InspectionActionCommand(inspection_id=inspection.id, organization_id=org.id))
    with django_capture_on_commit_callbacks(execute=True):
        approve_inspection(
            InspectionActionCommand(inspection_id=inspection.id, organization_id=org.id, actor_id=owner.id)
        )

    actions = set(
        AuditEvent.objects.filter(object_id=str(inspection.id)).values_list("action", flat=True)
    )
    assert "inspection.submitted" in actions
    assert "inspection.approved" in actions


def test_api_sets_security_headers(api_client, make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    api_client.force_authenticate(owner)
    resp = api_client.get(f"/api/v1/organizations/{org.id}/")
    assert resp["Content-Security-Policy"]
    assert resp["X-Content-Type-Options"] == "nosniff"
