"""GROW-4: API token issuance + webhook delivery."""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import urllib.request

from shared.tokens import hash_token

from .models import ApiToken, Webhook

# Events safe to broadcast to webhooks (no secret tokens in the payload).
WEBHOOK_EVENTS = {
    "report.published", "quote.sent", "quote.approved", "quote.declined",
    "inspection.scheduled", "intake.requested",
}


def issue_api_token(*, organization_id, name: str) -> tuple[ApiToken, str]:
    raw = "hsk_" + secrets.token_urlsafe(32)
    token = ApiToken.objects.create(
        organization_id=organization_id, name=name[:120],
        token_hash=hash_token(raw), prefix=raw[:12],
    )
    return token, raw


def _sign(secret: str, body: bytes) -> str:
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def deliver_webhook(webhook: Webhook, event_type: str, event_id: str) -> None:
    body = json.dumps({
        "event": event_type,
        "id": event_id,
        "organization": str(webhook.organization_id),
    }).encode()
    req = urllib.request.Request(
        webhook.url, data=body, method="POST",
        headers={"Content-Type": "application/json", "X-HS-Signature": _sign(webhook.secret, body)},
    )
    try:
        urllib.request.urlopen(req, timeout=5)  # best-effort
    except Exception:  # noqa: BLE001
        pass


def dispatch_event_to_webhooks(event) -> None:
    """Called from the outbox drainer for public events."""
    if event.event_type not in WEBHOOK_EVENTS or not event.organization_id:
        return
    hooks = Webhook.objects.filter(organization_id=event.organization_id, active=True)
    for hook in hooks:
        if not hook.event_types or event.event_type in hook.event_types:
            deliver_webhook(hook, event.event_type, str(event.id))
