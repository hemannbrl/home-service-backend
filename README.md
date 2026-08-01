# Home Service Inspection Platform

A full-stack, multi-tenant **inspection platform** — configurable guided inspections,
photo/finding capture, branded PDF reports, e-signatures, payments, and a homeowner
portal — built as a **Django + Next.js modular monolith**.

Built to demonstrate production-grade backend architecture (multi-tenancy, a service
layer, an explicit state machine, a transactional outbox) alongside a typed, modern
React front end and a complete deployment/ops setup.

## Architecture highlights
- **Multi-tenant** — organization scoping enforced at the query layer; tenant isolation
  covered by dedicated tests.
- **Service-layer modular monolith** — 23 domain apps; thin DRF views delegate to a
  service layer, with a read/write split (`selectors` for reads, `services` for writes).
- **Explicit state machine** for the inspection lifecycle
  (`draft → in_progress → submitted → under_review → approved → published`), enforced in
  one place so no view/task/serializer can make an illegal transition.
- **Transactional outbox** — email/SMS side effects fire only *after* the DB commit, via
  domain events, so nothing is sent on a rolled-back transaction.
- **RBAC**, signed & hashed public-link tokens, and HTTPS/HSTS/CSP hardening.
- **Background processing** with Celery on separate queues (notifications, media, PDF).
- **Production tooling** — Docker/Compose, GitHub Actions CI, automatic-TLS edge (Caddy),
  Prometheus metrics + alert rules, non-root images, and nightly database backups.

## Tech stack
- **Backend:** Django + Django REST Framework, PostgreSQL, Celery + Redis
- **Frontend:** Next.js (App Router) + TypeScript, Tailwind, TanStack Query, React Hook
  Form + Zod — installable PWA
- **Integrations:** Stripe (payments), Twilio (SMS), S3 (media), OpenAI (report
  summaries), Playwright (PDF rendering)
- **Infra:** Docker Compose, Caddy (auto-TLS), GitHub Actions

## Layout
```
backend/       Django modular monolith
  apps/        23 domain apps — each: models, api/ (DRF), services/, selectors, tests
  shared/      cross-cutting: tenancy, events (outbox), tokens, storage backends
  config/      settings, celery, urls
frontend/      Next.js app (src/app routes, src/lib, src/components)
deploy/        edge (Caddy), backups, observability, load tests
```
Every backend app follows the same layering:
`models → enums → state_machine/validation → selectors (reads) + services (writes) → api (thin HTTP)`.

## Features
- **Organizations & team** — multi-tenant orgs, role-based permissions, member invites.
- **Templates** — guided builder + starter templates; versioned & published (inspections
  reference the exact template version used, so later edits never mutate history).
- **Scheduling** — calendar/agenda, self-booking, automatic reminders, dispatch.
- **Inspections** — guided execution with autosave, photo upload, findings with severity,
  a review workflow, and optional AI summaries.
- **Reports** — generated HTML + PDF, secure revocable public link, two-way messaging.
- **Quotes & payments** — line-item quotes seeded from findings; Stripe Checkout.
- **E-sign agreements** — pre-inspection agreement signed on a public link.
- **Homeowner portal** — passwordless magic-link sign-in; reports, quotes, and chat.
- **Developer API** — Bearer-token read API + HMAC-signed webhooks.
- **Notifications** — transactional email (SMTP) and pluggable SMS (Twilio).

## Run it locally

Two processes (Django API + Next.js) against local Postgres. The Next dev server proxies
`/api` to the backend, so you only open **http://localhost:3000**.

**Prerequisites:** Python 3.12+, Node 18+, PostgreSQL 14+.

```bash
git clone https://github.com/hemannbrl/home_service.git
cd home_service

createdb home_service
createdb home_service_test

# Backend (API on :8001)
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements/local.txt
export DJANGO_SETTINGS_MODULE=config.settings.local
export DATABASE_URL="postgres://postgres:postgres@localhost:5432/home_service"
export DJANGO_SECRET_KEY=local-dev
export CELERY_TASK_ALWAYS_EAGER=true
python manage.py migrate
python manage.py runserver 0.0.0.0:8001

# Frontend (:3000) — in a second terminal
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000**, register an inspector at `/register`, or a homeowner at
`/portal/register`. Without email config, messages print to the backend console.

## Tests & checks

```bash
# Backend — 144 tests (unit, integration, tenant-isolation)
cd backend && pytest && ruff check .

# Frontend
cd frontend && npm run typecheck && npm run lint && npm test
```

## Deployment
See [`DEPLOYMENT.md`](./DEPLOYMENT.md) and the `deploy/` directory — the app runs as a
Docker Compose stack (web + per-queue Celery workers + Caddy auto-TLS edge + nightly
backups), with a tag-driven GitHub Actions release pipeline.
