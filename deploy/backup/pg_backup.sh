#!/usr/bin/env bash
# Nightly Postgres logical backup → S3, with retention pruning.
# Runs in the `backup` compose service on a cron schedule. This is a safety net on
# TOP of the managed database's automated snapshots / PITR — not a replacement.
#
# Required env: DATABASE_URL, BACKUP_S3_BUCKET, AWS_* creds.
# Optional:     BACKUP_S3_PREFIX (default home_service/pg), BACKUP_RETENTION_DAYS (30)
set -euo pipefail

: "${DATABASE_URL:?set DATABASE_URL}"
: "${BACKUP_S3_BUCKET:?set BACKUP_S3_BUCKET}"
PREFIX="${BACKUP_S3_PREFIX:-home_service/pg}"
RETENTION="${BACKUP_RETENTION_DAYS:-30}"

stamp="$(date -u +%Y%m%dT%H%M%SZ)"
file="pg_${stamp}.dump"

echo "[backup] dumping database → ${file}"
# Custom format (-Fc) → compressed, parallel-restorable with pg_restore.
pg_dump "${DATABASE_URL}" -Fc -f "/tmp/${file}"

echo "[backup] uploading → s3://${BACKUP_S3_BUCKET}/${PREFIX}/${file}"
aws s3 cp "/tmp/${file}" "s3://${BACKUP_S3_BUCKET}/${PREFIX}/${file}"
rm -f "/tmp/${file}"

echo "[backup] pruning backups older than ${RETENTION} days"
cutoff="$(date -u -d "${RETENTION} days ago" +%Y%m%dT%H%M%SZ 2>/dev/null \
  || date -u -v-"${RETENTION}"d +%Y%m%dT%H%M%SZ)"
aws s3 ls "s3://${BACKUP_S3_BUCKET}/${PREFIX}/" | while read -r _ _ _ key; do
  [ -z "${key}" ] && continue
  ts="$(echo "${key}" | sed -n 's/^pg_\([0-9TZ]*\)\.dump$/\1/p')"
  [ -z "${ts}" ] && continue
  if [[ "${ts}" < "${cutoff}" ]]; then
    echo "[backup]   deleting old ${key}"
    aws s3 rm "s3://${BACKUP_S3_BUCKET}/${PREFIX}/${key}"
  fi
done

echo "[backup] done."
