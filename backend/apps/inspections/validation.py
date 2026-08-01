"""Submission-time validation against the inspection's template schema."""
from __future__ import annotations

from apps.inspection_templates.field_types import PHOTO
from apps.inspection_templates.schema import iter_fields
from shared.exceptions import ValidationError


def _is_empty(value) -> bool:
    return value is None or value == "" or value == [] or value == {}


def _is_visible(field: dict, responses: dict) -> bool:
    rule = field.get("visible_when")
    if not rule:
        return True
    return responses.get(rule["field"]) == rule["equals"]


def _responses_map(inspection) -> dict:
    return {r.field_key: r.value_json for r in inspection.responses.all()}


def validate_required_responses(inspection) -> None:
    """Ensure every required, currently-visible field has a non-empty answer."""
    schema = inspection.template_version.schema
    responses = _responses_map(inspection)

    missing: list[str] = []
    for field in iter_fields(schema):
        if not field.get("required"):
            continue
        if not _is_visible(field, responses):
            continue
        if _is_empty(responses.get(field["key"])):
            missing.append(field["key"])

    if missing:
        raise ValidationError(
            "Required fields are incomplete: " + ", ".join(sorted(missing))
        )


def validate_required_media(inspection) -> None:
    """Ensure required photo fields carry at least one fully-processed asset.

    A photo field's value is a list of MediaAsset ids. Every referenced asset must
    belong to this organization and have finished processing (status ``ready``).
    """
    from apps.media.models import MediaAsset, ProcessingStatus

    schema = inspection.template_version.schema
    responses = _responses_map(inspection)

    missing: list[str] = []
    not_ready: list[str] = []
    for field in iter_fields(schema):
        if field.get("type") != PHOTO or not field.get("required"):
            continue
        if not _is_visible(field, responses):
            continue

        value = responses.get(field["key"])
        if _is_empty(value):
            missing.append(field["key"])
            continue

        asset_ids = value if isinstance(value, list) else [value]
        ready_count = MediaAsset.objects.filter(
            id__in=asset_ids,
            organization_id=inspection.organization_id,
            processing_status=ProcessingStatus.READY,
        ).count()
        if ready_count < len(asset_ids):
            not_ready.append(field["key"])

    problems = []
    if missing:
        problems.append("missing photos: " + ", ".join(sorted(missing)))
    if not_ready:
        problems.append("photos still processing or invalid: " + ", ".join(sorted(not_ready)))
    if problems:
        raise ValidationError("; ".join(problems))
