"""Field-capture services: draft a finding from a note, rewrite a finding, and
confirm a draft into a real finding.

The AI output is never written to the inspection automatically — an inspector
must confirm it (``create_finding_from_ai_request``), which is where the draft
becomes an actual ``Finding``.
"""
from __future__ import annotations

from uuid import UUID

from django.db import transaction
from django.utils import timezone

from apps.findings.models import Finding
from apps.findings.services.manage_finding import CreateFindingCommand, create_finding
from shared.exceptions import NotFound, ValidationError

from ..actions import get_action
from ..context import build_inspection_context
from ..models import AIRequest, AIRequestKind


def draft_finding_from_note(
    *,
    organization_id: UUID,
    inspection_id: UUID,
    note: str,
    requested_by_id: UUID | None = None,
    client_key: str = "",
) -> AIRequest:
    if not (note or "").strip():
        raise ValidationError("A note is required to draft a finding.")
    # Idempotency: a capture retried from the offline queue reuses its client_key,
    # so return the existing draft instead of drafting (and paying) again.
    if client_key:
        existing = AIRequest.objects.filter(
            organization_id=organization_id,
            kind=AIRequestKind.FINDING_FROM_NOTE,
            client_key=client_key,
        ).first()
        if existing is not None:
            return existing
    context = build_inspection_context(organization_id=organization_id, inspection_id=inspection_id)
    return get_action(AIRequestKind.FINDING_FROM_NOTE).run(
        context=context, payload={"note": note}, requested_by_id=requested_by_id, client_key=client_key
    )


def draft_finding_from_photo(
    *, organization_id: UUID, inspection_id: UUID, image_b64: str,
    requested_by_id: UUID | None = None, client_key: str = "",
) -> AIRequest:
    if not (image_b64 or "").strip():
        raise ValidationError("A photo is required to draft a finding.")
    if client_key:
        existing = AIRequest.objects.filter(
            organization_id=organization_id,
            kind=AIRequestKind.PHOTO_TO_FINDING,
            client_key=client_key,
        ).first()
        if existing is not None:
            return existing
    context = build_inspection_context(organization_id=organization_id, inspection_id=inspection_id)
    return get_action(AIRequestKind.PHOTO_TO_FINDING).run(
        context=context, payload={"image_b64": image_b64},
        requested_by_id=requested_by_id, client_key=client_key,
    )


def rewrite_finding(
    *, organization_id: UUID, inspection_id: UUID, title: str, note: str = "",
    requested_by_id: UUID | None = None,
) -> AIRequest:
    if not (title or "").strip():
        raise ValidationError("A title is required to rewrite.")
    context = build_inspection_context(organization_id=organization_id, inspection_id=inspection_id)
    return get_action(AIRequestKind.REWRITE_FINDING).run(
        context=context, payload={"title": title, "note": note}, requested_by_id=requested_by_id
    )


@transaction.atomic
def create_finding_from_ai_request(
    *, request_id: UUID, organization_id: UUID, accepted_by_id: UUID, overrides: dict | None = None
) -> Finding:
    ai_request = (
        AIRequest.objects.select_for_update()
        .filter(
            id=request_id,
            organization_id=organization_id,
            kind__in=[AIRequestKind.FINDING_FROM_NOTE, AIRequestKind.PHOTO_TO_FINDING],
        )
        .first()
    )
    if ai_request is None:
        raise NotFound("Finding draft not found.")
    if ai_request.inspection_id is None:
        raise ValidationError("Draft is not attached to an inspection.")

    draft = {**ai_request.output_json, **(overrides or {})}
    finding = create_finding(
        CreateFindingCommand(
            organization_id=organization_id,
            inspection_id=ai_request.inspection_id,
            title=draft.get("title", ""),
            category=draft.get("category", ""),
            description=draft.get("description", ""),
            severity=draft.get("severity", "low"),
            recommended_action=draft.get("recommended_action", ""),
            estimated_urgency=draft.get("estimated_urgency", "routine"),
        )
    )
    ai_request.accepted = True
    ai_request.accepted_by_id = accepted_by_id
    ai_request.accepted_at = timezone.now()
    ai_request.was_edited = bool(overrides)
    ai_request.save(
        update_fields=["accepted", "accepted_by", "accepted_at", "was_edited", "updated_at"]
    )
    return finding
