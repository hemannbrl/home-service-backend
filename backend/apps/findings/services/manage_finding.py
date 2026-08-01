"""Create and update findings on an inspection."""
from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from django.db import transaction

from apps.inspections.models import Inspection
from shared.exceptions import NotFound, ValidationError

from ..models import Finding


@dataclass(frozen=True)
class CreateFindingCommand:
    organization_id: UUID
    inspection_id: UUID
    title: str
    category: str = ""
    description: str = ""
    severity: str = "low"
    recommended_action: str = ""
    estimated_urgency: str = "routine"


@transaction.atomic
def create_finding(command: CreateFindingCommand) -> Finding:
    inspection = Inspection.objects.filter(
        id=command.inspection_id, organization_id=command.organization_id
    ).first()
    if inspection is None:
        raise NotFound("Inspection not found.")
    if not command.title.strip():
        raise ValidationError("Finding title is required.")

    order = Finding.objects.filter(inspection=inspection).count()
    return Finding.objects.create(
        organization_id=command.organization_id,
        inspection=inspection,
        title=command.title.strip(),
        category=command.category,
        description=command.description,
        severity=command.severity,
        recommended_action=command.recommended_action,
        estimated_urgency=command.estimated_urgency,
        display_order=order,
    )
