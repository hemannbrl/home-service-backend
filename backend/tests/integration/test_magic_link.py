"""Passwordless magic-link sign-in for homeowners."""
import re

import pytest

from apps.accounts.models import User

pytestmark = pytest.mark.django_db


def _extract_token(mailoutbox, email):
    body = next(m.body for m in mailoutbox if m.to == [email])
    m = re.search(r"token=([^&\s]+)", body)
    assert m, "magic link token expected in email"
    return m.group(1)


def test_magic_link_creates_account_and_signs_in(api_client, mailoutbox, django_capture_on_commit_callbacks):
    email = "new.homeowner@x.com"
    assert not User.objects.filter(email=email).exists()

    with django_capture_on_commit_callbacks(execute=True):
        r = api_client.post("/api/v1/auth/magic-link/", {"email": email}, format="json")
    assert r.status_code == 200
    # BUG-6: the account is NOT created until the token proves inbox ownership.
    assert not User.objects.filter(email=email).exists()

    token = _extract_token(mailoutbox, email)
    verify = api_client.post("/api/v1/auth/magic-link/verify/", {"token": token}, format="json")
    assert verify.status_code == 200
    assert verify.json()["email"] == email
    assert User.objects.filter(email=email).exists()  # created lazily on verify
    # Session established.
    assert api_client.get("/api/v1/auth/me/").status_code == 200


def test_magic_link_invalid_token_rejected(api_client):
    r = api_client.post("/api/v1/auth/magic-link/verify/", {"token": "garbage"}, format="json")
    assert r.status_code == 400
