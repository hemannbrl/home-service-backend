"""Auth hardening: password-strength enforcement and the reset flow."""
import re

import pytest

pytestmark = pytest.mark.django_db


def test_register_rejects_weak_password(api_client):
    resp = api_client.post(
        "/api/v1/auth/register/",
        {"email": "new@x.com", "password": "password"},  # common password
        format="json",
    )
    assert resp.status_code == 400
    assert "password" in resp.json()


def test_password_reset_flow(api_client, make_user, mailoutbox, django_capture_on_commit_callbacks):
    user = make_user(email="reset@x.com")
    user.set_password("OldPass!234")
    user.save()

    with django_capture_on_commit_callbacks(execute=True):
        r = api_client.post("/api/v1/auth/password-reset/", {"email": "reset@x.com"}, format="json")
    assert r.status_code == 200  # non-enumerating
    assert any(m.to == ["reset@x.com"] for m in mailoutbox)

    body = next(m.body for m in mailoutbox if m.to == ["reset@x.com"])
    m = re.search(r"uid=([^&\s]+)&token=([^&\s]+)", body)
    assert m, "reset link with uid/token expected in email"
    uid, token = m.group(1), m.group(2)

    ok = api_client.post(
        "/api/v1/auth/password-reset/confirm/",
        {"uid": uid, "token": token, "password": "BrandNew!987"},
        format="json",
    )
    assert ok.status_code == 200

    user.refresh_from_db()
    assert user.check_password("BrandNew!987")

    # Token is single-use / no longer valid after the password changes.
    reused = api_client.post(
        "/api/v1/auth/password-reset/confirm/",
        {"uid": uid, "token": token, "password": "Another!654"},
        format="json",
    )
    assert reused.status_code == 400


def test_password_reset_unknown_email_is_silent(api_client, mailoutbox, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        r = api_client.post("/api/v1/auth/password-reset/", {"email": "nobody@x.com"}, format="json")
    assert r.status_code == 200
    assert not mailoutbox  # no email, no enumeration
