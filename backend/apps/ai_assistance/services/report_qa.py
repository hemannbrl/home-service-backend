"""Homeowner report Q&A service — answers a question grounded in a public report."""
from __future__ import annotations

from shared.exceptions import ValidationError

from ..actions import get_action
from ..context import build_report_context_from_token
from ..models import AIRequest, AIRequestKind


def ask_report_question(*, token: str, question: str) -> AIRequest:
    if not (question or "").strip():
        raise ValidationError("A question is required.")
    context = build_report_context_from_token(token)  # raises NotFound on bad token
    return get_action(AIRequestKind.REPORT_QA).run(context=context, payload={"question": question})
