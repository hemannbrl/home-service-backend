"""HSI-3: Stripe webhook must fail closed when no secret is configured."""
import json

import pytest
from django.test import override_settings

pytestmark = pytest.mark.django_db

URL = "/api/v1/billing/webhooks/stripe/"
EVENT = {"id": "evt_test", "type": "customer.subscription.updated", "data": {"object": {}}}


def test_no_secret_in_production_rejects(api_client):
    # Test settings run with DEBUG=False and an empty STRIPE_WEBHOOK_SECRET.
    resp = api_client.post(URL, json.dumps(EVENT), content_type="application/json")
    assert resp.status_code == 503


@override_settings(DEBUG=True)
def test_no_secret_in_debug_accepts(api_client):
    resp = api_client.post(URL, json.dumps(EVENT), content_type="application/json")
    assert resp.status_code == 200
