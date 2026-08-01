"""Autosave a single field response during field execution."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from uuid import UUID

from django.db import transaction
from django.utils import timezone

from apps.inspection_templates.field_types import VALUE_TYPE_BY_FIELD
from apps.inspection_templates.schema import iter_fields
from shared.exceptions import ConflictError, NotFound, ValidationError

from ..enums import InspectionStatus
from ..models import Inspection, InspectionResponse

_EDITABLE = {InspectionStatus.DRAFT, InspectionStatus.SCHEDULED, InspectionStatus.IN_PROGRESS}

_PY_TYPE_BY_VALUE_TYPE = {
    "string": str,
    "boolean": bool,
    "number": (int, float),
    "array": list,
}


@dataclass(frozen=True)
class SaveResponseCommand:
    inspection_id: UUID
    organization_id: UUID
    field_key: str
    value: Any
    severity: str = ""
    recommendation: str = ""


def _field_index(schema) -> dict[str, dict]:
    return {f["key"]: f for f in iter_fields(schema)}


def _check_value_type(value, value_type: str, field_key: str):
    if value is None:
        return
    expected = _PY_TYPE_BY_VALUE_TYPE[value_type]
    # bool is a subclass of int; guard number fields against booleans.
    if value_type == "number" and isinstance(value, bool):
        raise ValidationError(f"{field_key}: expected a number, got a boolean.")
    if not isinstance(value, expected):
        raise ValidationError(f"{field_key}: value does not match field type '{value_type}'.")


@transaction.atomic
def save_response(command: SaveResponseCommand) -> InspectionResponse:
    inspection = (
        Inspection.objects.select_for_update()
        .filter(id=command.inspection_id, organization_id=command.organization_id)
        .first()
    )
    if inspection is None:
        raise NotFound("Inspection not found.")
    if inspection.status not in _EDITABLE:
        raise ConflictError("This inspection is read-only and cannot be edited.")

    fields = _field_index(inspection.template_version.schema)
    field = fields.get(command.field_key)
    if field is None:
        raise ValidationError(f"Unknown field '{command.field_key}' for this template.")

    value_type = VALUE_TYPE_BY_FIELD[field["type"]]
    _check_value_type(command.value, value_type, command.field_key)

    # Begin fieldwork on first save.
    if inspection.status in (InspectionStatus.DRAFT, InspectionStatus.SCHEDULED):
        inspection.status = InspectionStatus.IN_PROGRESS
        inspection.started_at = timezone.now()
        inspection.save(update_fields=["status", "started_at", "updated_at"])

    response, _ = InspectionResponse.objects.update_or_create(
        inspection=inspection,
        field_key=command.field_key,
        defaults={
            "value_type": value_type,
            "value_json": command.value,
            "severity": command.severity or "",
            "recommendation": command.recommendation or "",
        },
    )
    return response
