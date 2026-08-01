"""Read-side queries for templates."""
from __future__ import annotations

from uuid import UUID

from django.db.models import QuerySet

from .models import InspectionTemplate, TemplateVersion, VersionStatus


def list_templates(*, organization) -> QuerySet[InspectionTemplate]:
    return InspectionTemplate.objects.filter(organization=organization).prefetch_related(
        "versions"
    )


def get_template(*, organization, template_id: UUID) -> InspectionTemplate | None:
    return (
        InspectionTemplate.objects.filter(organization=organization, id=template_id)
        .prefetch_related("versions")
        .first()
    )


def get_version(*, organization, version_id: UUID) -> TemplateVersion | None:
    return (
        TemplateVersion.objects.select_related("template")
        .filter(template__organization=organization, id=version_id)
        .first()
    )


def latest_published_version(*, organization, template_id: UUID) -> TemplateVersion | None:
    return (
        TemplateVersion.objects.filter(
            template__organization=organization,
            template_id=template_id,
            status=VersionStatus.PUBLISHED,
        )
        .order_by("-version_number")
        .first()
    )
