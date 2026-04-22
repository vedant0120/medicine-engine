#!/usr/bin/env bash
set -euo pipefail

# Daily database backup to Cloudflare R2 (or local)
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/tmp/medcompare-backups"
BACKUP_FILE="medcompare_${TIMESTAMP}.sql.gz"

mkdir -p "$BACKUP_DIR"

echo "Starting backup at $(date)..."

# Dump database
docker exec medicine-db pg_dump -U medicine medicine_db | gzip > "${BACKUP_DIR}/${BACKUP_FILE}"

echo "Backup created: ${BACKUP_DIR}/${BACKUP_FILE} ($(du -h "${BACKUP_DIR}/${BACKUP_FILE}" | cut -f1))"

# Upload to R2 if rclone is configured
if command -v rclone &> /dev/null && rclone listremotes | grep -q "r2:"; then
    rclone copy "${BACKUP_DIR}/${BACKUP_FILE}" r2:medcompare-backups/daily/
    echo "Uploaded to R2"
fi

# Clean up local backups older than 7 days
find "$BACKUP_DIR" -name "medcompare_*.sql.gz" -mtime +7 -delete

echo "Backup complete at $(date)"
