# Backup sidecar: pg_dump (from postgres client) + awscli, run on a daily loop.
# For a fleet, prefer a real scheduler (host cron / k8s CronJob) over this loop.
FROM postgres:16-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends awscli ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY pg_backup.sh /usr/local/bin/pg_backup.sh
RUN chmod +x /usr/local/bin/pg_backup.sh

# Run once on start, then every 24h. INTERVAL_SECONDS overrides for testing.
CMD ["sh", "-c", "while true; do /usr/local/bin/pg_backup.sh || echo '[backup] FAILED'; sleep ${INTERVAL_SECONDS:-86400}; done"]
