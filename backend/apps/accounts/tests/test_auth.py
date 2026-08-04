import pytest
from django.core.cache import cache

from apps.accounts.models import User

pytestmark = pytest.mark.django_db

PW = "Str0ngPass!9"


@pytest.fixture(autouse=True)
def _isolate_throttle():
    # These tests hit throttled auth endpoints; clear the shared rate-limit cache
    # so they neither trip their own throttle nor bleed counts into other tests.
    cache.clear()
    yield
    cache.clear()


def test_register_lowercases_email_and_signs_in(api_client):
    r = api_client.post(
        "/api/v1/auth/register/",
        {"email": "Mixed.Case@Example.com", "password": PW, "full_name": "M C"},
        format="json",
    )
    assert r.status_code == 201
    assert r.json()["email"] == "mixed.case@example.com"
    assert User.objects.filter(email="mixed.case@example.com").exists()


def test_login_is_case_insensitive(api_client):
    User.objects.create_user(email="jane@example.com", password=PW)
    r = api_client.post(
        "/api/v1/auth/login/",
        {"email": "JANE@Example.com", "password": PW},  # different case than stored
        format="json",
    )
    assert r.status_code == 200
    assert r.json()["email"] == "jane@example.com"


def test_duplicate_registration_is_conflict_not_500(api_client):
    User.objects.create_user(email="dup@example.com", password=PW)
    r = api_client.post(
        "/api/v1/auth/register/",
        {"email": "DUP@example.com", "password": PW, "full_name": "x"},  # same email, diff case
        format="json",
    )
    assert r.status_code == 409  # clean conflict, not an IntegrityError 500
