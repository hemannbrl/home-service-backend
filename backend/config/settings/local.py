"""Local development settings."""
import os

from .base import *  # noqa: F401,F403
from .base import INSTALLED_APPS, MIDDLEWARE, PUBLIC_APP_URL, env

DEBUG = True
ALLOWED_HOSTS = ["*"]

# The SPA runs on a different port (cross-origin), so its origin must be trusted
# for Django/DRF CSRF verification on authenticated writes. When a public tunnel
# is used, add its origin via PUBLIC_APP_URL so authenticated writes still pass.
CSRF_TRUSTED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8001",
]
if PUBLIC_APP_URL not in CSRF_TRUSTED_ORIGINS:
    CSRF_TRUSTED_ORIGINS.append(PUBLIC_APP_URL)

INSTALLED_APPS += ["debug_toolbar"]
MIDDLEWARE.insert(0, "debug_toolbar.middleware.DebugToolbarMiddleware")

INTERNAL_IPS = ["127.0.0.1"]

# Real delivery in dev: as soon as Gmail SMTP credentials are present, send for
# real; otherwise keep printing to the console so nothing breaks without setup.
if env("EMAIL_HOST_USER", default="") and env("EMAIL_HOST_PASSWORD", default=""):
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
else:
    EMAIL_BACKEND = os.environ.get(
        "EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
    )

# Dev-only: allow the storage upload endpoint to receive large photo bodies
# (production uploads go directly to S3, never through the app).
DATA_UPLOAD_MAX_MEMORY_SIZE = 30 * 1024 * 1024

# Persist uploads/report PDFs to disk so they survive auto-reload/restart (the
# in-memory backend wipes everything on each reload, breaking local testing).
STORAGE_BACKEND = "shared.storage.disk.DiskStorage"
DEV_STORAGE_ROOT = env("DEV_STORAGE_ROOT", default="/tmp/hs_media")

# Show the debug toolbar only when explicitly requested to keep API responses clean.
def show_toolbar(request):
    return DEBUG and request.headers.get("X-Debug-Toolbar") == "1"


DEBUG_TOOLBAR_CONFIG = {"SHOW_TOOLBAR_CALLBACK": show_toolbar}
