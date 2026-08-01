# Deployment & Operations Runbook

## Topology

```
CDN / WAF
    ↓
Load balancer  ──────────────┐
    ↓                        │
Nginx  →  Next.js (web)      │
    ↓                        │
Django (gunicorn) web pods   │
    ↓                        │
PostgreSQL primary  →  read replica (later)
Redis (broker + cache)
Object storage (S3)

Celery workers (separate deployments):
  - general   -Q default    (notifications, outbox drain)
  - media     -Q media       --concurrency 2
  - pdf       -Q pdf         --concurrency 1   (Chromium; CPU/memory heavy)
  - beat                     (outbox drain + failed-requeue + media cleanup +
                              appointment reminders + recurring service-plan sweep)
```

PDF jobs run on their own queue/deployment because headless Chromium is
resource-intensive and should scale independently of web and media work.

## Environment

Backend reads config from environment (see `backend/.env.example`). Required in
production:

- `DJANGO_SETTINGS_MODULE=config.settings.production`
- `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`
- `DATABASE_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`
- `STORAGE_BACKEND=shared.storage.s3.S3Storage` + `AWS_*`
- `AI_PROVIDER=apps.ai_assistance.providers.openai_provider.OpenAIProvider` + `OPENAI_API_KEY`
- `PDF_RENDERER=apps.reports.renderers.PlaywrightPDFRenderer`
- `EMAIL_BACKEND` (SMTP) + provider creds — `EMAIL_HOST`, `EMAIL_HOST_USER`,
  `EMAIL_HOST_PASSWORD` (Resend, SES, Postmark, etc.), `DEFAULT_FROM_EMAIL`
- `PUBLIC_APP_URL` (SPA origin; all emailed links derive from it) and optionally
  `PORTAL_BASE_URL` / `PUBLIC_REPORT_BASE_URL` / `PUBLIC_QUOTE_BASE_URL`
- `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` (subscription **and** job payments)
- `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER` (optional SMS)
- `SENTRY_DSN` (optional)

## Release steps

1. Build backend and frontend images.
2. On the PDF worker image, install the browser: `playwright install --with-deps chromium`.
3. Run migrations once: `python manage.py migrate` (the entrypoint does this for web/worker roles).
4. Seed/refresh plans: applied automatically by the `billing` data migration.
5. Roll web pods, then workers.

## Health & observability

- Readiness: `GET /health/` checks the **database and Redis broker**; returns 503
  when either is unreachable so the LB drains the instance.
- Metrics: `GET /metrics/` exposes Prometheus request/latency/DB metrics
  (`django-prometheus`). Scrape it for request latency and error-rate dashboards.
- Logs: structured JSON in production, carrying the `request_id` correlation id.
- Errors: Sentry (set `SENTRY_DSN`).
- Not yet instrumented (backlog): Celery queue depth, PDF-render duration, and
  AI latency/cost — add task-level exporters when those dashboards are needed.

## Security checklist (enforced in `config/settings/production.py`)

- HTTPS redirect, HSTS, secure + httponly cookies, CSRF trusted origins
- Strict CSP on `/api/` responses, nosniff/referrer/frame headers
- Private object storage with signed URLs; opaque tenant-scoped keys
- Stripe webhook signature verification; public report tokens stored hashed
- Tenant isolation enforced at the query layer (see `tests/tenant_isolation/`)

## Testing

```bash
cd backend && pytest                # unit + integration + tenant-isolation
```

- `tests/tenant_isolation/` — cross-tenant read/write/token/media isolation
- `tests/integration/` — full template→inspection→report→public-portal flow
- Per-app tests — services, state machine, money math, entitlements, outbox, AI

## Load testing focus

- Concurrent photo uploads (media queue throughput)
- PDF generation queue depth under burst publishes
- Public report page traffic (portal + signed asset access)
- Search across many inspections; large inspection templates

Runnable k6 scripts for these live in `deploy/load-tests/`.

## Deploy artifacts (in this repo)

Target: **Docker Compose on a VM**, TLS at the edge via Caddy. Everything needed to
stand it up is checked in:

| Path | Purpose |
|---|---|
| `docker-compose.prod.yml` | Prod stack: web + per-queue workers + beat + Caddy edge + backup |
| `docker-compose.staging.yml` | Overlay for a scaled-down staging mirror |
| `deploy/edge/Caddyfile` | Automatic-HTTPS reverse proxy (Let's Encrypt, auto-renew) |
| `backend/.env.production.example` | Full prod env template (copy → `.env.production`) |
| `.github/workflows/release.yml` | Tag → build+push images to GHCR → SSH deploy (approval-gated) |
| `.github/workflows/security.yml` | gitleaks (blocking) + Trivy + dependency audit |
| `deploy/backup/` | Nightly `pg_dump` → S3 sidecar (`pg_backup.sh` + image) |
| `deploy/observability/prometheus-alerts.yml` | Alert rules (5xx, latency, queue, task failures, cert expiry) |
| `shared/observability/celery_metrics.py` | Prometheus metrics for Celery workers (`CELERY_METRICS_PORT`) |
| `deploy/load-tests/` | k6 load tests for the hotspots above |
| `deploy/RUNBOOK.md` | Zero-downtime deploys, rollback, restore drill, incidents |

> `nginx/nginx.conf` remains for reference / running behind a separate L7 LB; the
> default prod edge is now Caddy. `/metrics/` is intentionally **not** routed through
> the public edge — scrape it on the internal network only.
