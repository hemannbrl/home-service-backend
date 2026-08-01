"""GROW-7: marketing campaigns to a customer segment."""
import pytest

from apps.customers.models import Customer

pytestmark = pytest.mark.django_db


def test_campaign_sends_to_all_with_email(api_client, make_user, make_org, django_capture_on_commit_callbacks, mailoutbox):
    owner = make_user()
    org = make_org(owner)
    Customer.objects.create(organization=org, name="A", email="a@x.com")
    Customer.objects.create(organization=org, name="B", email="b@x.com")
    Customer.objects.create(organization=org, name="No email", email="")
    api_client.force_authenticate(owner)

    with django_capture_on_commit_callbacks(execute=True):
        r = api_client.post(f"/api/v1/organizations/{org.id}/campaigns/",
                            {"segment": "all", "subject": "Spring special", "body": "15% off gutters"},
                            format="json")
    assert r.status_code == 201
    assert r.json()["recipient_count"] == 2
    to = {tuple(m.to) for m in mailoutbox}
    assert ("a@x.com",) in to and ("b@x.com",) in to

    listed = api_client.get(f"/api/v1/organizations/{org.id}/campaigns/").json()
    assert listed[0]["subject"] == "Spring special" and listed[0]["recipient_count"] == 2
