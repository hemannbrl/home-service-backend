"""Deployment safety system checks.

Run by `manage.py check` (also in CI and on deploy). HSI-4: refuse to run outside
DEBUG with the known insecure fallback SECRET_KEY.
"""
from __future__ import annotations

from django.conf import settings
from django.core.checks import Error, register

INSECURE_SECRET_KEY = "insecure-dev-key-change-me"  # noqa: S105 - sentinel, not a real secret


@register()
def secret_key_is_set(app_configs, **kwargs):
    errors = []
    if not settings.DEBUG and settings.SECRET_KEY == INSECURE_SECRET_KEY:
        errors.append(
            Error(
                "DJANGO_SECRET_KEY is the insecure development default.",
                hint="Set a strong, unique DJANGO_SECRET_KEY environment variable.",
                id="shared.E001",
            )
        )
    return errors
