"""HSI-5: auth endpoints are rate limited."""
import pytest
from django.conf import settings
from django.core.cache import cache
from django.test import override_settings

pytestmark = pytest.mark.django_db

# Merge with the real config so pagination/exception-handler aren't dropped.
THROTTLED = {
    **settings.REST_FRAMEWORK,
    "DEFAULT_THROTTLE_RATES": {"anon": None, "user": None, "auth": "3/min", "public_report": None},
}


@override_settings(REST_FRAMEWORK=THROTTLED)
def test_login_is_throttled(api_client):
    cache.clear()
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
