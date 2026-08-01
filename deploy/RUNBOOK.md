# Operations Runbook

Incident, rollback, migration, and data-lifecycle procedures. Pairs with the
architecture/topology in `../DEPLOYMENT.md`.

## Zero-downtime deploys

Deploys are driven by a semver tag (`.github/workflows/release.yml`): build → push
to GHCR → SSH deploy. To keep them zero-downtime:

1. **Backward-compatible migrations only (expand → contract).** Never rename/drop a
   column in the same release that stops writing to it. Ship additive changes first
   (add nullable column, backfill, deploy code that reads it), then remove the old
   path in a *later* release. This lets old and new pods run simultaneously mid-roll.
2. Migrations run once via the backend entrypoint (`RUN_MIGRATIONS=true`); workers
   run with `RUN_MIGRATIONS=false`. Web rolls first, then workers.
3. The edge only routes traffic to `/health/`-passing instances (503 drains the box).

## Rollback

Images are immutable and tagged by version, so rollback = redeploy the previous tag:

```bash
ssh $SSH_USER@$SSH_HOST
cd /opt/home_service
export TAG=v1.2.3            # the last-known-good version
docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d
```

- **Code rollback is instant.** **Schema rollback is not** — that's why migrations
  must be expand/contract. If a bad migration shipped, roll *forward* with a fix
  migration; only restore from backup as a last resort.

## Backup & restore drill

Nightly `pg_dump` → S3 runs in the `backup` service (`deploy/backup/pg_backup.sh`),
on top of the managed DB's automated snapshots/PITR. **Test restores quarterly:**

```bash
# 1. pull the latest dump
aws s3 cp "s3://$BACKUP_S3_BUCKET/home_service/pg/pg_<stamp>.dump" ./restore.dump
# 2. restore into a SCRATCH database (never prod)
createdb home_service_restore
pg_restore --no-owner --clean --if-exists -d home_service_restore ./restore.dump
# 3. sanity-check row counts / recent records, then drop the scratch DB
```

Record the wall-clock restore time — that's your real RTO.

## Common incidents

| Symptom | First checks |
|---|---|
| Site 5xx / down | `GET /health/` (db+redis reachable?); `docker compose logs backend`; Sentry |
| Emails not arriving | Activity log in-app; provider dashboard; SPF/DKIM/DMARC; outbox drain worker |
| PDFs stuck / slow | `pdf` queue depth; pdf-worker logs (Chromium OOM?); scale pdf-worker |
| Payments failing | Stripe dashboard; webhook signing secret; `stripe` webhook delivery logs |
| Queue backlog | `redis_exporter` list length; scale the relevant `-Q` worker |

## Data lifecycle & privacy

The platform stores homeowner PII, e-signatures, and captured signer IPs. Operators must:

- **Deletion:** org deletion is supported in-app; honor GDPR/CCPA deletion requests
  within the statutory window and purge S3 media + backups on the retention schedule.
- **Retention:** define + document retention for inspections/reports, audit logs, and
  DB backups (`BACKUP_RETENTION_DAYS`); don't keep PII longer than needed.
- **Access:** `/admin/` and `/metrics/` must not be publicly reachable without auth /
  IP allowlist; audit-log access to sensitive actions (already recorded by `audit`).

## On-call

- Define SLOs (e.g. 99.9% availability, p95 < 1.5s) and an error budget.
- Alertmanager (rules in `deploy/observability/prometheus-alerts.yml`) → pager/Slack.
- Keep this runbook + the go-live checklist linked from the on-call handbook.
