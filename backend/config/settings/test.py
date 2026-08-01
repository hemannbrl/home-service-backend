"""Settings used by the test suite."""
from .base import *  # noqa: F401,F403
from .base import REST_FRAMEWORK

DEBUG = False
CELERY_TASK_ALWAYS_EAGER = True

# Disable throttling by default in tests to avoid cross-test cache interference.
# Rates set to None make even view-level throttles no-ops. Individual throttle
# tests opt back in with @override_settings.
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_THROTTLE_CLASSES": [],
    "DEFAULT_THROTTLE_RATES": {"anon": None, "user": None, "auth": None, "public_report": None},
}

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Allow the suite to run against sqlite when no Postgres is configured.
import environ  # noqa: E402

_env = environ.Env()
DATABASES = {
    "default": _env.db(
        "TEST_DATABASE_URL",
        default="postgres://postgres:postgres@localhost:5432/home_service_test",
    ),
}
