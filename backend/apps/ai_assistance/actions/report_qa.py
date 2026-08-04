"""Homeowner report Q&A — grounded strictly in the homeowner's own report.

Read-only and informational: it answers questions about the findings and never
mutates domain data, so there's no accept step. It still records an ``AIRequest``
(org-scoped) so homeowner Q&A is audited and costed like everything else.
"""
from __future__ import annotations

from ..models import AIRequestKind
from ..prompts import (
    REPORT_QA_PROMPT_VERSION,
    REPORT_QA_SCHEMA,
    REPORT_QA_SYSTEM,
    build_report_qa_prompt,
)
from ..validation import validate_report_answer
from .base import AIAction, ModelTier, TrustPolicy


class ReportQAAction(AIAction):
    kind = AIRequestKind.REPORT_QA
    prompt_version = REPORT_QA_PROMPT_VERSION
    system = REPORT_QA_SYSTEM
    schema = REPORT_QA_SCHEMA
    tier = ModelTier.STRONG
    trust = TrustPolicy.READONLY
    audience = "homeowner"

    def build_prompt(self, context, payload: dict) -> str:
        return build_report_qa_prompt(context, payload.get("question", ""))

    def validate(self, data: dict, context) -> dict:
        return validate_report_answer(data)
