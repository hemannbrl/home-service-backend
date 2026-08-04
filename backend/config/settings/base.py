"""Base settings shared across all environments."""
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(
    DJANGO_DEBUG=(bool, False),
)

# Read .env if present; env vars still take precedence.
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY", default="insecure-dev-key-change-me")
DEBUG = env("DJANGO_DEBUG")
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "corsheaders",
    "django_prometheus",
]

# Local apps are registered here as each phase lands.
LOCAL_APPS = [
    "shared",
    "apps.accounts",
    "apps.organizations",
    "apps.customers",
    "apps.properties",
    "apps.inspection_templates",
    "apps.inspections",
    "apps.findings",
    "apps.media",
    "apps.ai_assistance",
    "apps.reports",
    "apps.notifications",
    "apps.quotes",
    "apps.billing",
    "apps.audit",
    "apps.api_access",
    "apps.reviews",
    "apps.service_plans",
    "apps.marketing",
    "apps.invoicing",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    # HSI-35: prometheus request metrics — Before must be first, After must be last.
    "django_prometheus.middleware.PrometheusBeforeMiddleware",
    "shared.middleware.CorrelationIdMiddleware",
    "shared.middleware.SecurityHeadersMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django_prometheus.middleware.PrometheusAfterMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": env.db(
        "DATABASE_URL",
        default="postgres://postgres:postgres@localhost:5432/home_service",
    ),
}
DATABASES["default"]["ATOMIC_REQUESTS"] = False

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "accounts.User"

# Number of trusted reverse proxies in front of the app (e.g. Nginx/LB). Used to
# derive the real client IP from X-Forwarded-For. 0 = don't trust XFF (dev).
TRUSTED_PROXY_COUNT = env.int("TRUSTED_PROXY_COUNT", default=0)

# --- REST framework ---------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.LimitOffsetPagination",
    "PAGE_SIZE": 25,
    "EXCEPTION_HANDLER": "shared.api.custom_exception_handler",
    # HSI-5: baseline anti-abuse throttling across the API, plus a tight scope for
    # auth endpoints. Views may override with their own throttle_classes.
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": env("THROTTLE_ANON", default="120/min"),
        "user": env("THROTTLE_USER", default="2000/min"),
        "auth": env("THROTTLE_AUTH", default="10/min"),
        "public_report": "60/min",
    },
}

# --- Celery -----------------------------------------------------------------
CELERY_BROKER_URL = env("CELERY_BROKER_URL", default="redis://localhost:6379/0")
CELERY_RESULT_BACKEND = env("CELERY_RESULT_BACKEND", default="redis://localhost:6379/1")
CELERY_TASK_ALWAYS_EAGER = env.bool("CELERY_TASK_ALWAYS_EAGER", default=False)
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True
CELERY_TASK_TIME_LIMIT = 60 * 10
CELERY_TASK_DEFAULT_QUEUE = "default"
# Route CPU/memory-heavy work to dedicated queues so it can scale independently.
CELERY_TASK_ROUTES = {
    "apps.media.tasks.*": {"queue": "media"},
    "apps.reports.tasks.*": {"queue": "pdf"},
}
CELERY_BEAT_SCHEDULE = {
    "drain-outbox": {
        "task": "apps.notifications.tasks.drain_outbox",
        "schedule": 60.0,  # safety net; the on-commit nudge handles the fast path
    },
    "requeue-failed-outbox": {
        "task": "apps.notifications.tasks.requeue_failed_outbox",
        "schedule": 60.0 * 30,  # HSI-21: slow recovery of dead-lettered events
    },
    "cleanup-pending-media": {
        "task": "apps.media.tasks.cleanup_pending_media",
        "schedule": 60.0 * 60,  # HSI-22: reap orphaned uploads hourly
    },
    "appointment-reminders": {
        "task": "apps.inspections.tasks.send_appointment_reminders",
        "schedule": 60.0 * 60,  # SCHED-3: hourly reminder sweep for upcoming inspections
    },
    "service-plan-sweep": {
        "task": "apps.service_plans.tasks.process_service_plans",
        "schedule": 60.0 * 60 * 6,  # GROW-2: auto-schedule recurring visits, every 6h
    },
}

# --- Public app URL ---------------------------------------------------------
# Single origin the homeowner's browser reaches (the Next frontend). All the
# links we email — intake, report, quote, invite — are built from this, so a
# public tunnel/domain only needs to be set in ONE place. Must have NO trailing
# slash. Locally this is the SPA on :3000; behind a tunnel set PUBLIC_APP_URL to
# the tunnel URL and every emailed link becomes reachable from anywhere.
PUBLIC_APP_URL = env("PUBLIC_APP_URL", default="http://localhost:3000").rstrip("/")

# --- Email ------------------------------------------------------------------
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="no-reply@homeservice.local")
EMAIL_BACKEND = env(
    "EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend"
)
# SMTP (used when EMAIL_BACKEND points at the smtp backend — e.g. Gmail).
EMAIL_HOST = env("EMAIL_HOST", default="smtp.gmail.com")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")

# --- SMS (Twilio) — PAY-2. Blank = SMS disabled (email still works). ----------
TWILIO_ACCOUNT_SID = env("TWILIO_ACCOUNT_SID", default="")
TWILIO_AUTH_TOKEN = env("TWILIO_AUTH_TOKEN", default="")
TWILIO_FROM_NUMBER = env("TWILIO_FROM_NUMBER", default="")

# --- Invitations (HSI-14/15) ------------------------------------------------
INVITE_TTL_DAYS = env.int("INVITE_TTL_DAYS", default=14)
INVITE_ACCEPT_BASE_URL = env(
    "INVITE_ACCEPT_BASE_URL", default=f"{PUBLIC_APP_URL}/accept-invite"
)

# --- Homeowner intake (FLOW-1) ----------------------------------------------
# 0 = the intake link never expires (stays available until filled once).
INTAKE_TTL_DAYS = env.int("INTAKE_TTL_DAYS", default=0)
INTAKE_BASE_URL = env("INTAKE_BASE_URL", default=f"{PUBLIC_APP_URL}/intake")
PUBLIC_QUOTE_BASE_URL = env("PUBLIC_QUOTE_BASE_URL", default=f"{PUBLIC_APP_URL}/quotes/public")

# --- Homeowner portal -------------------------------------------------------
PORTAL_BASE_URL = env("PORTAL_BASE_URL", default=f"{PUBLIC_APP_URL}/portal")

# --- Object storage / media -------------------------------------------------
STORAGE_BACKEND = env(
    "STORAGE_BACKEND", default="shared.storage.memory.MemoryStorage"
)
AWS_STORAGE_BUCKET_NAME = env("AWS_STORAGE_BUCKET_NAME", default="")
AWS_ACCESS_KEY_ID = env("AWS_ACCESS_KEY_ID", default="")
AWS_SECRET_ACCESS_KEY = env("AWS_SECRET_ACCESS_KEY", default="")
AWS_S3_REGION_NAME = env("AWS_S3_REGION_NAME", default="us-east-1")
AWS_S3_ENDPOINT_URL = env("AWS_S3_ENDPOINT_URL", default="")

# Base URL for the DEBUG-only dev storage endpoints. Empty = relative paths
# (/_dev_media, /_dev_upload), which resolve against whatever origin the browser
# is on and flow through the Next proxy to the backend — so uploaded photos and
# report PDFs are reachable both locally and behind a public tunnel.
MEDIA_DEV_BASE_URL = env("MEDIA_DEV_BASE_URL", default="")
MEDIA_UPLOAD_URL_TTL = env.int("MEDIA_UPLOAD_URL_TTL", default=900)  # seconds
MEDIA_MAX_UPLOAD_BYTES = env.int("MEDIA_MAX_UPLOAD_BYTES", default=25 * 1024 * 1024)
MEDIA_ALLOWED_CONTENT_TYPES = [
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/heic",
    "application/pdf",
]
MEDIA_THUMBNAIL_SIZE = (400, 400)

# --- Billing (Stripe) -------------------------------------------------------
STRIPE_SECRET_KEY = env("STRIPE_SECRET_KEY", default="")
STRIPE_WEBHOOK_SECRET = env("STRIPE_WEBHOOK_SECRET", default="")
STRIPE_SUCCESS_URL = env("STRIPE_SUCCESS_URL", default="http://localhost:3000/billing/success")
STRIPE_CANCEL_URL = env("STRIPE_CANCEL_URL", default="http://localhost:3000/billing/cancel")

# --- Reports ----------------------------------------------------------------
PDF_RENDERER = env("PDF_RENDERER", default="apps.reports.renderers.StubPDFRenderer")
PUBLIC_REPORT_BASE_URL = env("PUBLIC_REPORT_BASE_URL", default=f"{PUBLIC_APP_URL}/reports/public")
PUBLIC_REPORT_TTL_DAYS = env.int("PUBLIC_REPORT_TTL_DAYS", default=180)

# --- AI assistance ----------------------------------------------------------
AI_PROVIDER = env(
    "AI_PROVIDER", default="apps.ai_assistance.providers.fake_provider.FakeProvider"
)
OPENAI_API_KEY = env("OPENAI_API_KEY", default="")
OPENAI_MODEL = env("OPENAI_MODEL", default="gpt-4o-mini")
# Model tiers: "fast" for cheap/low-latency drafting (capture, rewrite, parse),
# "strong" for higher-quality prose/reasoning (report narrative, homeowner Q&A).
OPENAI_MODEL_FAST = env("OPENAI_MODEL_FAST", default=OPENAI_MODEL)
OPENAI_MODEL_STRONG = env("OPENAI_MODEL_STRONG", default="gpt-4o")

# --- CORS -------------------------------------------------------------------
CORS_ALLOWED_ORIGINS = env.list(
    "CORS_ALLOWED_ORIGINS",
    default=["http://localhost:3000"],
)
CORS_ALLOW_CREDENTIALS = True

# --- Cookies ----------------------------------------------------------------
# Browsers scope cookies by host name only, NOT by port — so a stock Django app
# on another localhost port (its default "sessionid"/"csrftoken") would clobber
# ours and break auth in dev. Namespacing the cookie names keeps this app's
# session isolated from any other localhost service.
SESSION_COOKIE_NAME = env("SESSION_COOKIE_NAME", default="hsi_sessionid")
CSRF_COOKIE_NAME = env("CSRF_COOKIE_NAME", default="hsi_csrftoken")

# --- Logging (structured JSON) ---------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "%(levelname)s %(asctime)s %(name)s %(message)s",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {"handlers": ["console"], "level": "INFO"},
}
