"""GROW-4: public API tokens + webhooks."""
import pytest

from apps.api_access.models import Webhook
from apps.api_access.services import dispatch_event_to_webhooks
from apps.customers.models import Customer

pytestmark = pytest.mark.django_db


def test_api_token_issue_and_use(api_client, make_user, make_org):
    owner = make_user()
    org = make_org(owner)
    Customer.objects.create(organization=org, name="Jane", email="jane@x.com")
    api_client.force_authenticate(owner)

    created = api_client.post(f"/api/v1/organizations/{org.id}/api-tokens/", {"name": "CI"}, format="json")
    assert created.status_code == 201
    raw = created.json()["token"]
    assert raw.startswith("hsk_")

    # Use the token against the ext API.
    api_client.force_authenticate(None)
    r = api_client.get("/api/v1/ext/customers/", HTTP_AUTHORIZATION=f"Bearer {raw}")
    assert r.status_code == 200
    assert any(c["email"] == "jane@x.com" for c in r.json())

    # A bad token is rejected.
    assert api_client.get("/api/v1/ext/customers/", HTTP_AUTHORIZATION="Bearer nope").status_code == 401


def test_webhook_registration_and_dispatch(make_user, make_org):
    org = make_org(make_user())
    Webhook.objects.create(organization=org, url="https://example.test/hook", secret="s",
                           event_types=["report.published"], active=True)

    class Ev:
        event_type = "quote.sent"      # not subscribed -> no crash, no send
        organization_id = org.id
        id = "abc"

    dispatch_event_to_webhooks(Ev())  # should be a no-op, not raise
