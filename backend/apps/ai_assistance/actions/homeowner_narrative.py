"""Homeowner-friendly narrative of an inspection (plain-language summary)."""
from __future__ import annotations

from ..models import AIRequestKind
from ..prompts import (
    HOMEOWNER_NARRATIVE_PROMPT_VERSION,
    HOMEOWNER_NARRATIVE_SCHEMA,
    SYSTEM_BOUNDARIES,
    build_inspection_facts,
)
from ..validation import validate_homeowner_narrative
from .base import AIAction, ModelTier, TrustPolicy


class HomeownerNarrativeAction(AIAction):
    kind = AIRequestKind.HOMEOWNER_NARRATIVE
    prompt_version = HOMEOWNER_NARRATIVE_PROMPT_VERSION
    system = SYSTEM_BOUNDARIES
    schema = HOMEOWNER_NARRATIVE_SCHEMA
    tier = ModelTier.STRONG          # customer-facing prose
    trust = TrustPolicy.APPROVE
    audience = "homeowner"

    def build_prompt(self, context, payload: dict) -> str:
        return (
            "Write a warm, plain-language summary of this inspection for the "
            "homeowner (no jargon), and list what is most urgent. Use only these "
            "facts.\n\n" + build_inspection_facts(context.inspection)
        )

    def validate(self, data: dict, context) -> dict:
        return validate_homeowner_narrative(data)
