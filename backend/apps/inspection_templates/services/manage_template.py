"""Template lifecycle services.

Rules enforced here:
  * Only draft versions can be edited.
  * Publishing validates the schema and freezes the version.
  * Published versions are immutable; further edits require a new draft version.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from django.db import transaction
from django.utils import timezone

from shared.exceptions import ConflictError, NotFound, ValidationError

from ..models import (
    InspectionTemplate,
    TemplateStatus,
    TemplateVersion,
    VersionStatus,
)
from ..schema import validate_template_schema

_EMPTY_SCHEMA = {"sections": []}


@dataclass(frozen=True)
class CreateTemplateCommand:
    organization_id: UUID
    name: str
    industry: str = ""
    schema: dict = field(default_factory=lambda: {"sections": []})


@transaction.atomic
def create_template(command: CreateTemplateCommand) -> TemplateVersion:
    if not command.name.strip():
        raise ValidationError("Template name is required.")

    template = InspectionTemplate.objects.create(
        organization_id=command.organization_id,
        name=command.name.strip(),
        industry=command.industry,
        status=TemplateStatus.DRAFT,
    )
    version = TemplateVersion.objects.create(
        template=template,
        version_number=1,
        status=VersionStatus.DRAFT,
        schema=command.schema or _EMPTY_SCHEMA,
    )
    return version


@transaction.atomic
def update_draft_schema(*, version_id: UUID, organization_id: UUID, schema: dict) -> TemplateVersion:
    version = _get_version_for_update(version_id, organization_id)
    if version.status != VersionStatus.DRAFT:
        raise ConflictError("Published versions are immutable. Create a new version instead.")

    validate_template_schema(schema)
    version.schema = schema
    version.save(update_fields=["schema", "updated_at"])
    return version


@transaction.atomic
def publish_version(*, version_id: UUID, organization_id: UUID) -> TemplateVersion:
    version = _get_version_for_update(version_id, organization_id)
    if version.status == VersionStatus.PUBLISHED:
        raise ConflictError("This version is already published.")

    validate_template_schema(version.schema)

    version.status = VersionStatus.PUBLISHED
    version.published_at = timezone.now()
    version.save(update_fields=["status", "published_at", "updated_at"])

    template = version.template
    if template.status != TemplateStatus.ACTIVE:
        template.status = TemplateStatus.ACTIVE
        template.save(update_fields=["status", "updated_at"])

    return version


@transaction.atomic
def create_new_version(*, template_id: UUID, organization_id: UUID) -> TemplateVersion:
    """Start a new draft version, cloning the schema of the latest version."""
    template = InspectionTemplate.objects.filter(
        id=template_id, organization_id=organization_id
    ).first()
    if template is None:
        raise NotFound("Template not found.")

    latest = template.versions.order_by("-version_number").first()
    if latest and latest.status == VersionStatus.DRAFT:
        raise ConflictError("An unpublished draft version already exists.")

    next_number = (latest.version_number + 1) if latest else 1
    return TemplateVersion.objects.create(
        template=template,
        version_number=next_number,
        status=VersionStatus.DRAFT,
        schema=latest.schema if latest else _EMPTY_SCHEMA,
    )


def _get_version_for_update(version_id: UUID, organization_id: UUID) -> TemplateVersion:
    version = (
        TemplateVersion.objects.select_for_update()
        .select_related("template")
        .filter(id=version_id, template__organization_id=organization_id)
        .first()
    )
    if version is None:
        raise NotFound("Template version not found.")
    return version
