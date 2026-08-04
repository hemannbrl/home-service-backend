"""AI action framework: register every capability here so it's discoverable.

Import side effect: registering the built-in actions. New actions (voice/photo
capture, finding rewrite, quote suggestion, homeowner Q&A, …) get added to the
list below as they land.
"""
from __future__ import annotations

from .base import AIAction, ModelTier, TrustPolicy
from .executive_summary import ExecutiveSummaryAction
from .finding_from_note import FindingFromNoteAction, RewriteFindingAction
from .quote_suggest import HomeownerNarrativeAction, QuoteSuggestAction
from .registry import all_actions, get_action, register
from .report_qa import ReportQAAction
from .top_of_funnel import (
    IntakeParseAction,
    MarketingDraftAction,
    TemplateGenerateAction,
)

register(ExecutiveSummaryAction())
register(FindingFromNoteAction())
register(RewriteFindingAction())
register(QuoteSuggestAction())
register(HomeownerNarrativeAction())
register(ReportQAAction())
register(IntakeParseAction())
register(TemplateGenerateAction())
register(MarketingDraftAction())

__all__ = [
    "AIAction",
    "ModelTier",
    "TrustPolicy",
    "register",
    "get_action",
    "all_actions",
]
