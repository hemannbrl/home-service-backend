#!/usr/bin/env bash
# Run the app with REAL email delivery + a public tunnel, so a homeowner can open
# an emailed intake link from anywhere and self-create their customer profile.
#
# One-time setup:  cp backend/.env.local.example backend/.env.local  (fill Gmail App Password)
# Run:             ./scripts/dev-remote.sh
#
# It starts a cloudflared tunnel to the frontend, then (re)starts the backend and
# frontend wired to that public URL. Ctrl-C stops everything.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"

# --- load SMTP creds (Resend or Gmail) --------------------------------------
if [[ ! -f backend/.env.local ]]; then
  echo "Missing backend/.env.local — copy backend/.env.local.example and fill it." >&2
  exit 1
fi
set -a; source backend/.env.local; set +a
if [[ -z "${EMAIL_HOST_PASSWORD:-}" || "${EMAIL_HOST_PASSWORD}" == re_xxxxxxxxxxxxxxxxxxxxxxxx ]]; then
  echo "Set EMAIL_HOST_PASSWORD in backend/.env.local (Resend API key or Gmail App Password)." >&2
  exit 1
fi
: "${EMAIL_HOST:=smtp.resend.com}"
: "${EMAIL_HOST_USER:=resend}"
: "${DEFAULT_FROM_EMAIL:=onboarding@resend.dev}"

command -v cloudflared >/dev/null || { echo "cloudflared not installed (brew install cloudflared)"; exit 1; }

# --- clean up any prior run -------------------------------------------------
cleanup() { kill $(jobs -p) 2>/dev/null || true; }
trap cleanup EXIT INT TERM
pkill -f "manage.py runserver 0.0.0.0:8001" 2>/dev/null || true
pkill -f "next dev" 2>/dev/null || true
pkill -f "cloudflared tunnel" 2>/dev/null || true
sleep 1

# --- start the tunnel and capture its public URL ----------------------------
echo "Starting tunnel…"
cloudflared tunnel --url http://localhost:3000 > /tmp/hs_tunnel.log 2>&1 &
PUBLIC_URL=""
for _ in $(seq 1 30); do
  PUBLIC_URL=$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' /tmp/hs_tunnel.log | head -1 || true)
  [[ -n "$PUBLIC_URL" ]] && break
  sleep 1
done
[[ -n "$PUBLIC_URL" ]] || { echo "Tunnel URL not found; see /tmp/hs_tunnel.log"; exit 1; }
echo "Public URL: $PUBLIC_URL"

# --- backend: real SMTP + links built from the public URL -------------------
(
  cd "$ROOT/backend"
  source .venv/bin/activate
  export DJANGO_SETTINGS_MODULE=config.settings.local
  export DATABASE_URL="postgres://postgres@localhost:5432/home_service"
  export DJANGO_SECRET_KEY=local-dev CELERY_TASK_ALWAYS_EAGER=true
  export PUBLIC_APP_URL="$PUBLIC_URL"
  export EMAIL_HOST="$EMAIL_HOST" EMAIL_HOST_USER="$EMAIL_HOST_USER" EMAIL_HOST_PASSWORD="$EMAIL_HOST_PASSWORD"
  export DEFAULT_FROM_EMAIL="$DEFAULT_FROM_EMAIL"
  python manage.py runserver 0.0.0.0:8001 > /tmp/hs_backend.log 2>&1
) &

# --- frontend: same-origin relative API through the Next proxy --------------
(
  cd "$ROOT/frontend"
  unset NEXT_PUBLIC_API_URL
  export BACKEND_ORIGIN="http://localhost:8001"
  npm run dev > /tmp/hs_frontend.log 2>&1
) &

sleep 4
echo ""
echo "───────────────────────────────────────────────"
echo " App (you):        http://localhost:3000"
echo " Public (anyone):  $PUBLIC_URL"
echo " Emails send from: $DEFAULT_FROM_EMAIL via $EMAIL_HOST (real delivery)"
echo " Logs: /tmp/hs_backend.log  /tmp/hs_frontend.log  /tmp/hs_tunnel.log"
echo "───────────────────────────────────────────────"
echo "Ctrl-C to stop everything."
wait
