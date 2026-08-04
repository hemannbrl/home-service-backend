"""Registry of AI actions, keyed by kind."""
from __future__ import annotations

from .base import AIAction

_REGISTRY: dict[str, AIAction] = {}


def register(action: AIAction) -> AIAction:
    if action.kind in _REGISTRY:
        raise RuntimeError(f"AI action already registered for kind {action.kind!r}")
    _REGISTRY[action.kind] = action
    return action


def get_action(kind: str) -> AIAction:
    try:
        return _REGISTRY[kind]
    except KeyError as exc:
        raise KeyError(f"No AI action registered for kind {kind!r}") from exc


def all_actions() -> list[AIAction]:
    return list(_REGISTRY.values())
