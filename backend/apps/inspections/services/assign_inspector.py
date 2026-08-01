"""Assign an inspector to an inspection."""
from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from django.db import transaction

from apps.organizations.models import Membership
from shared.exceptions import NotFound, ValidationError

from ..models import Inspection


@dataclass(frozen=True)
class AssignInspectorCommand:
    inspection_id: UUID
    organization_id: UUID
    assignee_id: UUID


@transaction.atomic
def assign_inspector(command: AssignInspectorCommand) -> Inspection:
    inspection = (
        Inspection.objects.select_for_update()
        .filter(id=command.inspection_id, organization_id=command.organization_id)
        .first()
    )
    if inspection is None:
        raise NotFound("Inspection not found.")

    # The assignee must be an active member of the same organization.
    is_member = Membership.objects.filter(
        organization_id=command.organization_id,
        user_id=command.assignee_id,
        status="active",
    ).exists()
    if not is_member:
        raise ValidationError("Assignee is not an active member of this organization.")

    inspection.assigned_to_id = command.assignee_id
    inspection.save(update_fields=["assigned_to", "updated_at"])
    return inspection
