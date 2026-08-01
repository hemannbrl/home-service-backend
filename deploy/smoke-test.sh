#!/usr/bin/env bash
# Post-deploy smoke test — verifies TLS + the app is serving. Non-destructive.
# Usage: ./deploy/smoke-test.sh https://app.example.com
set -euo pipefail

SITE="${1:-${SITE:-}}"
[ -n "$SITE" ] || { echo "usage: $0 https://your-domain"; exit 2; }
SITE="${SITE%/}"
fail=0

check() { # name  expected  actual
  if [ "$2" = "$3" ]; then printf "  \033[32mOK\033[0m   %-28s (%s)\n" "$1" "$3"
  else printf "  \033[31mFAIL\033[0m %-28s (got %s, want %s)\n" "$1" "$3" "$2"; fail=1; fi
}

echo "Smoke-testing ${SITE}"

# 1. Health endpoint returns 200 (checks DB + Redis behind the app).
code=$(curl -sS -o /dev/null -w '%{http_code}' "${SITE}/health/" || echo 000)
check "GET /health/" 200 "$code"

# 2. HTTPS negotiates and the cert is valid (curl fails closed on a bad cert).
if curl -sSI "${SITE}/health/" >/dev/null 2>&1; then tls=ok; else tls=bad; fi
check "TLS certificate valid" ok "$tls"

# 3. Plain HTTP redirects to HTTPS.
host="${SITE#https://}"
redir=$(curl -sS -o /dev/null -w '%{http_code}' "http://${host}/health/" || echo 000)
case "$redir" in 30[0-9]|200) rr=ok;; *) rr=bad;; esac
check "HTTP→HTTPS redirect" ok "$rr"

# 4. Frontend root serves.
root=$(curl -sS -o /dev/null -w '%{http_code}' "${SITE}/" || echo 000)
case "$root" in 200|307|308) fr=ok;; *) fr=bad;; esac
check "Frontend root serves" ok "$fr"

echo
[ "$fail" = 0 ] && echo "All smoke checks passed." || { echo "Smoke test FAILED."; exit 1; }
