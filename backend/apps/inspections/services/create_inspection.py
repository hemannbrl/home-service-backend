"""Create an inspection from a customer, property, and template version."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from django.db import transaction

from apps.customers.models import Customer
from apps.inspection_templates.models import TemplateVersion, VersionStatus
from apps.properties.models import Property
from shared.exceptions import ValidationError

from ..enums import InspectionStatus
from ..models import Inspection


@dataclass(frozen=True)
class CreateInspectionCommand:
    organization_id: UUID
    property_id: UUID
    template_version_id: UUID
    customer_id: UUID | None = None
    assigned_to_id: UUID | None = None
    scheduled_at: datetime | None = None


def _next_reference(organization_id: UUID) -> str:
    from apps.organizations.sequences import next_sequence_value

    n = next_sequence_value(organization_id=organization_id, key="inspection")
    return f"INSP-{n:06d}"


@transaction.atomic
def create_inspection(command: CreateInspectionCommand) -> Inspection:
    prop = (
        Property.objects.select_related("customer")
        .filter(id=command.property_id, organization_id=command.organization_id)
        .first()
    )
    if prop is None:
        raise ValidationError("Property not found in this organization.")

    version = TemplateVersion.objects.filter(
        id=command.template_version_id,
        template__organization_id=command.organization_id,
    ).first()
    if version is None:
        raise ValidationError("Template version not found in this organization.")
    if version.status != VersionStatus.PUBLISHED:
        raise ValidationError("Inspections can only use a published template version.")

    customer_id = command.customer_id or prop.customer_id
    if not Customer.objects.filter(
        id=customer_id, organization_id=command.organization_id
    ).exists():
        raise ValidationError("Customer not found in this organization.")

    # HSI-13: atomically check the plan limit and consume a slot (locks the usage
    # row so concurrent creates can't overshoot the cap).
    from apps.billing.services.entitlements import reserve_inspection_slot

    reserve_inspection_slot(prop.organization)

    status = (
        InspectionStatus.SCHEDULED if command.scheduled_at else InspectionStatus.DRAFT
    )

    inspection = Inspection.objects.create(
        organization_id=command.organization_id,
        property=prop,
        customer_id=customer_id,
        template_version=version,
        assigned_to_id=command.assigned_to_id,
        scheduled_at=command.scheduled_at,
        status=status,
        reference=_next_reference(command.organization_id),
    )
    return inspection
