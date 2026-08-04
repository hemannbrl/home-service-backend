"""HSI-5: auth endpoints are rate limited."""
import pytest
from django.core.cache import cache

from apps.accounts.api.views import AuthThrottle

pytestmark = pytest.mark.django_db


def test_login_is_throttled(api_client, monkeypatch):
    # Force a low rate directly on the throttle class. This is immune to test
    # ordering — DRF caches parsed throttle rates from settings, so an earlier test
    # that hits an auth endpoint can otherwise leave the real rate in effect and
    # defeat an override_settings here.
    cache.clear()
    monkeypatch.setattr(AuthThrottle, "THROTTLE_RATES", {"auth": "3/min"})

    codes = []
    for _ in range(5):
        r = api_client.post(
            "/api/v1/auth/login/",
            {"email": "nope@example.com", "password": "wrong"},
            format="json",
        )
        codes.append(r.status_code)
    # First 3 allowed (401 invalid creds), then throttled (429).
    assert 429 in codes
    assert codes.count(429) >= 1
