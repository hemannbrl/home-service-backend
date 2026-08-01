"""SMS delivery (Twilio). No-ops safely when credentials aren't configured, so the
whole notification pipeline works without SMS until you set TWILIO_* env vars —
same pattern as the console email fallback.
"""
from __future__ import annotations

import logging
import urllib.parse
import urllib.request

from django.conf import settings

logger = logging.getLogger(__name__)


def sms_enabled() -> bool:
    return bool(
        getattr(settings, "TWILIO_ACCOUNT_SID", "")
        and getattr(settings, "TWILIO_AUTH_TOKEN", "")
        and getattr(settings, "TWILIO_FROM_NUMBER", "")
    )


def send_sms(*, to: str, body: str) -> bool:
    """Send one SMS. Returns True if dispatched, False if skipped (no creds / no number)."""
    to = (to or "").strip()
    if not to:
        return False
    if not sms_enabled():
        logger.info("SMS skipped (Twilio not configured): to=%s", to)
        return False

    sid = settings.TWILIO_ACCOUNT_SID
    url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
    data = urllib.parse.urlencode({"To": to, "From": settings.TWILIO_FROM_NUMBER, "Body": body}).encode()
    req = urllib.request.Request(url, data=data, method="POST")
    auth = f"{sid}:{settings.TWILIO_AUTH_TOKEN}"
    import base64

    req.add_header("Authorization", "Basic " + base64.b64encode(auth.encode()).decode())
    try:
        urllib.request.urlopen(req, timeout=10)
        return True
    except Exception:  # noqa: BLE001
        logger.exception("SMS send failed to %s", to)
        return False
