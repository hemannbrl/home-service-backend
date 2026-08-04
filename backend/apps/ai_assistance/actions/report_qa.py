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
from ..retrieval import rank_findings_by_question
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
        question = payload.get("question", "")
        # For a large report, ground the answer in the findings most relevant to the
        # question rather than dumping all of them into the prompt.
        findings = rank_findings_by_question(context.findings, question)
        return build_report_qa_prompt(context, question, findings)

    def validate(self, data: dict, context) -> dict:
        return validate_report_answer(data)
