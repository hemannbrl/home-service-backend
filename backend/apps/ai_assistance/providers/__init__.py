"""Provider factory."""
from __future__ import annotations

from django.conf import settings
from django.utils.module_loading import import_string

from .base import AIProvider, AIResult


def get_provider() -> AIProvider:
    return import_string(settings.AI_PROVIDER)()


__all__ = ["get_provider", "AIProvider", "AIResult"]
