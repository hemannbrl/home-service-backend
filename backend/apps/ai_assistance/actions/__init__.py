"""AI action framework: register every capability here so it's discoverable.

Import side effect: registering the built-in actions. New actions (voice/photo
capture, finding rewrite, quote suggestion, homeowner Q&A, …) get added to the
list below as they land.
"""
from __future__ import annotations

from .base import AIAction, ModelTier, TrustPolicy
from .executive_summary import ExecutiveSummaryAction
from .registry import all_actions, get_action, register

register(ExecutiveSummaryAction())

__all__ = [
    "AIAction",
    "ModelTier",
    "TrustPolicy",
    "register",
    "get_action",
    "all_actions",
]
