#!/usr/bin/env bash
# One-time setup for a fresh Ubuntu 22.04/24.04 VM to host the production stack.
# Run as a sudo-capable user:  curl -fsSL <raw>/deploy/bootstrap-vm.sh | bash
# Idempotent — safe to re-run.
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/hemanbrl/home_service.git}"
APP_DIR="${APP_DIR:-/opt/home_service}"

echo "==> Installing Docker Engine + Compose plugin"
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sh
fi
sudo usermod -aG docker "$USER" || true

echo "==> Enabling the firewall (SSH + HTTP + HTTPS only)"
if command -v ufw >/dev/null 2>&1; then
  sudo ufw allow OpenSSH || true
  sudo ufw allow 80/tcp || true
  sudo ufw allow 443/tcp || true
  sudo ufw --force enable || true
fi

echo "==> Cloning the app to ${APP_DIR}"
sudo mkdir -p "$APP_DIR"
sudo chown "$USER":"$USER" "$APP_DIR"
if [ ! -d "${APP_DIR}/.git" ]; then
  git clone "$REPO_URL" "$APP_DIR"
fi

echo "==> Next steps:"
echo "  1. cd ${APP_DIR}"
echo "  2. cp backend/.env.production.example backend/.env.production  # then fill it in"
echo "  3. Point DNS (SITE_DOMAIN) at this host's public IP"
echo "  4. make verify    # audit prod config"
echo "  5. make deploy    # Caddy will issue the TLS cert automatically"
echo "  6. make smoke SITE=https://<your-domain>"
echo "Done. Log out/in once so the docker group applies."
