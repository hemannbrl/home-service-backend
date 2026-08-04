"""Executive summary action — the first capability re-homed onto the framework.

Behaviour is identical to the original ``generate_summary`` service; the prompt,
schema, and validation are unchanged. It just runs through the shared engine now.
"""
from __future__ import annotations

from ..models import AIRequestKind
from ..prompts import (
    EXECUTIVE_SUMMARY_SCHEMA,
    SUMMARY_PROMPT_VERSION,
    SYSTEM_BOUNDARIES,
    build_inspection_facts,
)
from ..validation import validate_executive_summary
from .base import AIAction, ModelTier, TrustPolicy


class ExecutiveSummaryAction(AIAction):
    kind = AIRequestKind.EXECUTIVE_SUMMARY
    prompt_version = SUMMARY_PROMPT_VERSION
    system = SYSTEM_BOUNDARIES
    schema = EXECUTIVE_SUMMARY_SCHEMA
    tier = ModelTier.STRONG          # report prose benefits from the stronger model
    trust = TrustPolicy.APPROVE
    audience = "inspector"

    def build_prompt(self, context, payload: dict) -> str:
        return build_inspection_facts(context.inspection)

    def validate(self, data: dict, context) -> dict:
        return validate_executive_summary(data, valid_finding_ids=context.valid_finding_ids)
