"""Account settings: update profile, change/set password."""
import pytest

pytestmark = pytest.mark.django_db


def test_update_name(api_client, make_user):
    user = make_user(email="u@x.com", full_name="Old Name")
    api_client.force_authenticate(user)
    r = api_client.patch("/api/v1/auth/profile/", {"full_name": "New Name"}, format="json")
    assert r.status_code == 200
    user.refresh_from_db()
    assert user.full_name == "New Name"


def test_change_email_requires_current_password(api_client, make_user):
    user = make_user(email="u2@x.com")
    user.set_password("Right!2345")
    user.save()
    api_client.force_authenticate(user)

    bad = api_client.patch("/api/v1/auth/profile/", {"email": "moved@x.com", "current_password": "wrong"}, format="json")
    assert bad.status_code == 400

    ok = api_client.patch("/api/v1/auth/profile/", {"email": "moved@x.com", "current_password": "Right!2345"}, format="json")
    assert ok.status_code == 200
    user.refresh_from_db()
    assert user.email == "moved@x.com"


def test_change_password_flow(api_client, make_user):
    user = make_user(email="pw@x.com")
    user.set_password("Current!234")
    user.save()
    api_client.force_authenticate(user)

    bad = api_client.post("/api/v1/auth/change-password/", {"current_password": "nope", "new_password": "Brand!New9"}, format="json")
    assert bad.status_code == 400

    ok = api_client.post("/api/v1/auth/change-password/", {"current_password": "Current!234", "new_password": "Brand!New9"}, format="json")
    assert ok.status_code == 200
    user.refresh_from_db()
    assert user.check_password("Brand!New9")


def test_passwordless_account_can_set_first_password(api_client, make_user):
    user = make_user(email="magic@x.com")
    user.set_unusable_password()
    user.save()
    api_client.force_authenticate(user)
    ok = api_client.post("/api/v1/auth/change-password/", {"new_password": "First!Pass9"}, format="json")
    assert ok.status_code == 200
    user.refresh_from_db()
    assert user.check_password("First!Pass9")
