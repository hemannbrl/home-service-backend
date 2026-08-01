"""HSI-31: Stripe webhook signature verification (valid vs tampered)."""
import hashlib
import hmac
import json
import time

import pytest
from django.test import Client, override_settings

pytestmark = pytest.mark.django_db

URL = "/api/v1/billing/webhooks/stripe/"
SECRET = "whsec_test_secret"
EVENT = {
    "id": "evt_sig",
    "object": "event",
    "type": "customer.subscription.updated",
    "data": {"object": {"id": "sub_x", "status": "active"}},
}


def _sign(payload: str, secret: str) -> str:
    ts = int(time.time())
    signed = f"{ts}.{payload}".encode()
    sig = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    return f"t={ts},v1={sig}"


@override_settings(STRIPE_WEBHOOK_SECRET=SECRET)
def test_valid_signature_is_accepted():
    payload = json.dumps(EVENT)
    header = _sign(payload, SECRET)
    resp = Client().post(
        URL, data=payload, content_type="application/json", HTTP_STRIPE_SIGNATURE=header
    )
    assert resp.status_code == 200


@override_settings(STRIPE_WEBHOOK_SECRET=SECRET)
def test_tampered_signature_is_rejected():
    payload = json.dumps(EVENT)
    header = _sign(payload, "wrong-secret")
    resp = Client().post(
        URL, data=payload, content_type="application/json", HTTP_STRIPE_SIGNATURE=header
    )
    assert resp.status_code == 400
