# Home-Service Inspection Platform

A multi-tenant SaaS where field inspectors build reusable templates, run guided
inspections (photos + findings), generate branded PDF reports, turn findings into
priced quotes, collect payments and e-signatures, and share everything with
homeowners through a self-service portal.

Built as a **Django + DRF** modular monolith behind a **Next.js (App Router)**
TypeScript frontend, on PostgreSQL, Celery, and Redis.

> This repository is a portfolio build — a working product used to demonstrate
> backend architecture, API design, and full-stack delivery.

---

## Screenshots

| Inspection workspace | Dashboard |
| --- | --- |
| ![Inspection workspace](docs/screenshots/01-workspace.png) | ![Dashboard](docs/screenshots/02-dashboard.png) |
| **Conversion analytics** | **Client-facing report** |
| ![Analytics](docs/screenshots/03-analytics.png) | ![Report](docs/screenshots/04-report.png) |

<details>
<summary>More screens</summary>

| Inspections | Quotes | Templates |
| --- | --- | --- |
| ![Inspections](docs/screenshots/05-inspections.png) | ![Quote](docs/screenshots/07-quote.png) | ![Templates](docs/screenshots/06-templates.png) |

</details>

---

## Engineering highlights

The parts worth reading the code for:

- **Multi-tenant isolation** — every domain row is organization-scoped and enforced
  at the query layer (selectors), not left to individual views, so a missing filter
  can't leak another tenant's data.
- **Service / selector layering** — DRF views stay thin; all writes go through
  `services/` (transactional, side-effect-aware) and all reads through selectors.
  Business rules live in one place and are unit-tested without HTTP.
- **Inspection state machine** — inspections move through explicit states
  (draft → in progress → submitted → reviewed → sent) with transitions guarded in the
  service layer, including a **server-enforced review gate** that blocks sending a
  report to a client until it has been generated and reviewed.
- **Reliable side effects** — report delivery, quotes, and webhooks run through a
  **transactional outbox + Celery**, so an email or downstream event is never lost to
  a mid-request crash and is retried idempotently.
- **Report pipeline** — `generate → render PDF (Playwright, retried) → finalize send`,
  with a durable, idempotent send tail and a stub renderer for local dev (no Chromium
  needed).
- **Same-origin auth** — Django session auth with CSRF over a Next.js proxy, namespaced
  cookies (no collisions with other local apps), throttled credential endpoints, and
  non-enumerating login / reset / magic-link flows.
- **Production shape** — hardened non-root container image, Prometheus metrics, Docker
  Compose for prod/staging, and CI that runs backend + frontend tests, secret scanning,
  filesystem vulnerability scanning, and a dependency audit.

## Architecture

```
Browser ── Next.js (App Router, TS) ──/api proxy──▶ Django + DRF ──▶ PostgreSQL
                                                        │
                                                        ├─▶ Celery ──▶ Redis   (async: PDF render, email, webhooks)
                                                        └─▶ transactional outbox (reliable side effects)
```

Request flow: views validate and delegate to a **service** (writes) or **selector**
(reads); services emit domain events into an outbox; a Celery worker drains the outbox
and performs side effects (rendering PDFs, sending email, firing webhooks) with retries.

## Tech stack

- **Backend:** Django, Django REST Framework, PostgreSQL, Celery, Redis
- **Frontend:** Next.js (App Router), TypeScript, Tailwind, TanStack Query, React Hook Form + Zod
- **Integrations:** Stripe, Twilio, S3, OpenAI, Playwright (PDF)
- **Infra:** Docker Compose (prod/staging), hardened container, Prometheus metrics, GitHub Actions CI

## Running locally

Requires Python 3.12+, Node 18+, PostgreSQL 14+.

```bash
git clone https://github.com/hemannbrl/home_service.git
cd home_service
createdb home_service && createdb home_service_test
```

**Backend (API on :8001)**

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements/local.txt

export DJANGO_SETTINGS_MODULE=config.settings.local
export DATABASE_URL="postgres://postgres:postgres@localhost:5432/home_service"
export DJANGO_SECRET_KEY=local-dev
export CELERY_TASK_ALWAYS_EAGER=true

python manage.py migrate
python manage.py runserver 0.0.0.0:8001
```

**Frontend (:3000)**

```bash
cd frontend
npm install
npm run dev
```

The Next dev server proxies `/api` to the backend — open **http://localhost:3000**.
Register an inspector at `/register` (or a homeowner at `/portal/register`). Without SMTP
configured, outgoing email is printed to the backend console. To load realistic demo
data, create an organization then run `python manage.py seed_demo --org <org-id>`.

## Project structure

```
backend/
  apps/        domain apps (inspections, reports, quotes, billing, ...)
               each app: models, api/ (DRF views + serializers), services/, selectors, tests
  shared/      tenancy, events/outbox, tokens, storage backends, observability
  config/      settings, celery, urls
frontend/
  src/app/     routes (App Router) + /api proxy
  src/lib/     api client, endpoints, types
  src/components/
```

Backend convention: views are thin and delegate to `services/` (writes) and `selectors`
(reads); org scoping is enforced at the query layer.

## Testing & CI

```bash
# backend
cd backend && pytest && ruff check .

# frontend
cd frontend && npm run typecheck && npm run lint && npm test
```

GitHub Actions runs the backend and frontend suites plus secret scanning, filesystem
vulnerability scanning, and a dependency audit on every push.

## Configuration

Local defaults work out of the box. See `backend/.env.example` for all settings and
`backend/.env.production.example` for the production set (Stripe, Twilio, S3, email, etc.).
No secrets are committed; real `.env` files are gitignored.
