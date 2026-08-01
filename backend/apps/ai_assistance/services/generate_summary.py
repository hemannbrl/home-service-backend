"""Generate a draft executive summary for an inspection."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from uuid import UUID

from django.db import transaction
from django.utils import timezone

from apps.inspections.models import Inspection
from shared.exceptions import NotFound

from ..models import AIRequest, AIRequestKind
from ..prompts import (
    EXECUTIVE_SUMMARY_SCHEMA,
    SUMMARY_PROMPT_VERSION,
    SYSTEM_BOUNDARIES,
    build_inspection_facts,
)
from ..providers import get_provider
from ..validation import validate_executive_summary


@dataclass(frozen=True)
class GenerateSummaryCommand:
    organization_id: UUID
    inspection_id: UUID
    requested_by_id: UUID | None = None


def generate_summary(command: GenerateSummaryCommand) -> AIRequest:
    # HSI-17: no open transaction here — the (slow, external) LLM call must not hold
    # a DB connection/locks. Read facts, call the provider, then persist in a short
    # atomic block.
    inspection = (
        Inspection.objects.filter(
            id=command.inspection_id, organization_id=command.organization_id
        )
        .prefetch_related("findings", "responses")
        .select_related("property", "customer")
        .first()
    )
    if inspection is None:
        raise NotFound("Inspection not found.")

    facts = build_inspection_facts(inspection)
    input_hash = hashlib.sha256(
        f"{SUMMARY_PROMPT_VERSION}\n{facts}".encode()
    ).hexdigest()
    valid_ids = {str(f.id) for f in inspection.findings.all()}

    # External call — outside any transaction.
    result = get_provider().generate_json(
        system=SYSTEM_BOUNDARIES, prompt=facts, schema=EXECUTIVE_SUMMARY_SCHEMA
    )
    cleaned = validate_executive_summary(result.data, valid_finding_ids=valid_ids)

    with transaction.atomic():
        return AIRequest.objects.create(
            organization_id=command.organization_id,
            inspection=inspection,
            requested_by_id=command.requested_by_id,
            kind=AIRequestKind.EXECUTIVE_SUMMARY,
            model_name=result.model,
            prompt_version=SUMMARY_PROMPT_VERSION,
            input_hash=input_hash,
            output_json=cleaned,
            prompt_tokens=result.prompt_tokens,
            completion_tokens=result.completion_tokens,
        )


@transaction.atomic
def accept_ai_request(*, request_id: UUID, organization_id: UUID, accepted_by_id: UUID) -> AIRequest:
    ai_request = (
        AIRequest.objects.select_for_update()
        .filter(id=request_id, organization_id=organization_id)
        .first()
    )
    if ai_request is None:
        raise NotFound("AI request not found.")
    ai_request.accepted = True
    ai_request.accepted_by_id = accepted_by_id
    ai_request.accepted_at = timezone.now()
    ai_request.save(update_fields=["accepted", "accepted_by", "accepted_at", "updated_at"])
    return ai_request
