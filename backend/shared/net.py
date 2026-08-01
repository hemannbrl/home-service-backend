"""Network helpers shared across apps.

HSI-7: derive the client IP from ``X-Forwarded-For`` using a configured count of
trusted proxies rather than blindly trusting the leftmost (client-controlled)
entry. With ``TRUSTED_PROXY_COUNT = n`` we take the (n+1)-th address from the right,
which is the real client when exactly ``n`` trusted proxies sit in front of us.
"""
from __future__ import annotations

from django.conf import settings


def get_client_ip(request) -> str | None:
    trusted = int(getattr(settings, "TRUSTED_PROXY_COUNT", 0) or 0)
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded and trusted > 0:
        parts = [p.strip() for p in forwarded.split(",") if p.strip()]
        if parts:
            # The right-most `trusted` entries were appended by our proxies; the
            # client is the one immediately before them.
            idx = len(parts) - trusted - 1
            if idx < 0:
                idx = 0
            return parts[idx]
    return request.META.get("REMOTE_ADDR")
