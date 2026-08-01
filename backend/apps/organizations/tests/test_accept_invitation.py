"""HSI-14/15: invitation acceptance flow and invite email."""
from urllib.parse import parse_qs, urlparse

import pytest

from apps.notifications.models import OutboxEvent
from apps.organizations.models import Membership

pytestmark = pytest.mark.django_db


def test_full_invite_accept_and_login(api_client, make_user, make_org, mailoutbox, django_capture_on_commit_callbacks):
    owner = make_user()
    org = make_org(owner)
    api_client.force_authenticate(owner)

    # Capture the outbox event payload BEFORE the on-commit drainer scrubs it.
    resp = api_client.post(
        f"/api/v1/organizations/{org.id}/members/",
        {"email": "invitee@example.com", "role_slug": "inspector"},
        format="json",
    )
    assert resp.status_code == 201
    event = OutboxEvent.objects.get(event_type="member.invited")
    accept_url = event.payload["accept_url"]
    token = parse_qs(urlparse(accept_url).query)["token"][0]

    # Accept the invitation.
    api_client.force_authenticate(user=None)
    accept = api_client.post(
        "/api/v1/auth/accept-invite/",
        {"token": token, "password": "newpass12345", "full_name": "New Person"},
        format="json",
    )
    assert accept.status_code == 200

    membership = Membership.objects.get(organization=org, user__email="invitee@example.com")
    assert membership.status == "active"
    assert membership.user.is_active is True
    assert membership.invite_token_hash == ""  # single use

    # The new member can now log in.
    login = api_client.post(
        "/api/v1/auth/login/",
        {"email": "invitee@example.com", "password": "newpass12345"},
        format="json",
    )
    assert login.status_code == 200


def test_invite_sends_email(api_client, make_user, make_org, mailoutbox, django_capture_on_commit_callbacks):
    owner = make_user()
    org = make_org(owner)
    api_client.force_authenticate(owner)
    with django_capture_on_commit_callbacks(execute=True):
        api_client.post(
            f"/api/v1/organizations/{org.id}/members/",
            {"email": "invitee2@example.com", "role_slug": "inspector"},
            format="json",
        )
    assert any(m.to == ["invitee2@example.com"] for m in mailoutbox)


def test_bad_token_rejected(api_client):
    resp = api_client.post(
        "/api/v1/auth/accept-invite/",
        {"token": "not-a-real-token", "password": "whatever12345"},
        format="json",
    )
    assert resp.status_code == 404
