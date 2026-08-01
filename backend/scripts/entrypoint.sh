#!/usr/bin/env bash
set -euo pipefail

# Wait for the database before doing anything that needs it.
if [ -n "${DATABASE_URL:-}" ]; then
  echo "Waiting for database..."
  python - <<'PY'
import os, time, sys
import psycopg
from urllib.parse import urlparse

url = os.environ["DATABASE_URL"]
for attempt in range(30):
    try:
        with psycopg.connect(url, connect_timeout=2):
            print("Database is ready.")
            sys.exit(0)
    except Exception as exc:  # noqa: BLE001
        print(f"  db not ready ({attempt+1}/30): {exc}")
        time.sleep(2)
print("Database never became ready.", file=sys.stderr)
sys.exit(1)
PY
fi

# Run migrations only for the web/worker roles, not one-off commands.
if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
  python manage.py migrate --noinput
fi

exec "$@"
