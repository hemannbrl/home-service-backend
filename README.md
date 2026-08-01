# home_service

Multi-tenant inspection platform. Inspectors build templates, run guided inspections
(photos, findings), generate PDF reports, send quotes, collect payments and
e-signatures, and share results with homeowners through a portal.

Django + DRF API and a Next.js frontend, run as two processes against PostgreSQL.

## Stack

- **Backend:** Django, Django REST Framework, PostgreSQL, Celery, Redis
- **Frontend:** Next.js (App Router), TypeScript, Tailwind, TanStack Query
- **Integrations:** Stripe, Twilio, S3, OpenAI, Playwright (PDF)

## Requirements

- Python 3.12+
- Node 18+
- PostgreSQL 14+

## Setup

```bash
git clone https://github.com/hemannbrl/home_service.git
cd home_service

createdb home_service
createdb home_service_test
```

### Backend (API on :8001)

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

### Frontend (:3000)

```bash
cd frontend
npm install
npm run dev
```

The Next dev server proxies `/api` to the backend, so open **http://localhost:3000**.
Register an inspector at `/register` or a homeowner at `/portal/register`. Without SMTP
config, outgoing email is printed to the backend console.

## Project structure

```
backend/
  apps/        domain apps (inspections, reports, quotes, billing, ...)
               each app: models, api/ (DRF views + serializers), services/, selectors, tests
  shared/      tenancy, events, tokens, storage backends
  config/      settings, celery, urls
frontend/
  src/app/     routes (App Router)
  src/lib/     api client, endpoints, types
  src/components/
```

Backend convention: views are thin and delegate to `services/` (writes) and `selectors`
(reads); org scoping is enforced at the query layer.

## Tests

```bash
# backend
cd backend
pytest
ruff check .

# frontend
cd frontend
npm run typecheck
npm run lint
npm test
```

## Configuration

Local defaults work out of the box. See `backend/.env.example` for all settings and
`backend/.env.production.example` for the production set (Stripe, Twilio, S3, email, etc.).
