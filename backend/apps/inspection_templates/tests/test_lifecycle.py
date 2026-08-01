import pytest

from apps.inspection_templates.models import TemplateStatus, VersionStatus
from apps.inspection_templates.services.manage_template import (
    CreateTemplateCommand,
    create_new_version,
    create_template,
    publish_version,
    update_draft_schema,
)
from shared.exceptions import ConflictError

pytestmark = pytest.mark.django_db

SCHEMA = {
    "sections": [
        {"key": "s1", "title": "Section 1", "fields": [
            {"key": "ok", "type": "boolean", "label": "OK?"}
        ]}
    ]
}


def _new_template(org):
    return create_template(
        CreateTemplateCommand(organization_id=org.id, name="Roof Inspection", schema=SCHEMA)
    )


def test_create_yields_draft_version_one(make_user, make_org):
    org = make_org(make_user())
    version = _new_template(org)
    assert version.version_number == 1
    assert version.status == VersionStatus.DRAFT
    assert version.template.status == TemplateStatus.DRAFT


def test_publish_freezes_version_and_activates_template(make_user, make_org):
    org = make_org(make_user())
    version = _new_template(org)

    published = publish_version(version_id=version.id, organization_id=org.id)
    assert published.status == VersionStatus.PUBLISHED
    assert published.published_at is not None
    published.template.refresh_from_db()
    assert published.template.status == TemplateStatus.ACTIVE


def test_published_version_is_immutable(make_user, make_org):
    org = make_org(make_user())
    version = _new_template(org)
    publish_version(version_id=version.id, organization_id=org.id)

    with pytest.raises(ConflictError):
        update_draft_schema(version_id=version.id, organization_id=org.id, schema=SCHEMA)


def test_new_version_clones_and_increments(make_user, make_org):
    org = make_org(make_user())
    version = _new_template(org)
    publish_version(version_id=version.id, organization_id=org.id)

    v2 = create_new_version(template_id=version.template_id, organization_id=org.id)
    assert v2.version_number == 2
    assert v2.status == VersionStatus.DRAFT
    assert v2.schema == SCHEMA


def test_cannot_open_second_draft(make_user, make_org):
    org = make_org(make_user())
    version = _new_template(org)  # already a draft v1
    with pytest.raises(ConflictError):
        create_new_version(template_id=version.template_id, organization_id=org.id)
