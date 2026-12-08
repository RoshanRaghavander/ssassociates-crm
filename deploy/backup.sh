#!/usr/bin/env bash
# Nightly backup of the SS Associates CRM: database, uploaded files (public and private) and site config.
# Runs from /etc/cron.d/ssassociates-frappe-backup at 02:30 IST (21:00 UTC). Kept 14 days in
# /opt/ssassociates-frappe/backups/<UTC date-time>/ on this server (root only).
#   bash /opt/ssassociates-frappe/src/deploy/backup.sh        # run one now
# Restore (on a fresh stack): copy a backup folder into the backend container, then
#   bench --site crm.ssassociates.info restore <...-database.sql.gz> --with-public-files <...-files.tar> \
#     --with-private-files <...-private-files.tar>
set -euo pipefail
ROOT=/opt/ssassociates-frappe
SITE=crm.ssassociates.info
DEST=$ROOT/backups
KEEP_DAYS=14
STAMP=$(date -u +%Y%m%d-%H%M)
INSIDE=/home/frappe/frappe-bench/sites/$SITE/private/backups/ss-$STAMP
DC=(docker compose -p ssassociates-frappe -f "$ROOT/src/deploy/compose.yaml" --env-file "$ROOT/secrets.env")

umask 077
mkdir -p "$DEST"
chmod 700 "$DEST"
echo "== $(date -u '+%F %T UTC') backing up $SITE"
"${DC[@]}" exec -T backend bench --site "$SITE" backup --with-files --backup-path "$INSIDE" >/dev/null
C=$("${DC[@]}" ps -q backend)
docker cp "$C:$INSIDE" "$DEST/$STAMP" >/dev/null
"${DC[@]}" exec -T backend rm -rf "$INSIDE"

DB=$(ls "$DEST/$STAMP"/*-database.sql.gz)
gzip -t "$DB"
for t in "$DEST/$STAMP"/*.tar; do tar -tf "$t" >/dev/null; done
du -sh "$DEST/$STAMP" | awk '{print "   saved " $1 " in " $2}'

find "$DEST" -mindepth 1 -maxdepth 1 -type d -mtime +$KEEP_DAYS -exec rm -rf {} +
echo "   backups kept: $(find "$DEST" -mindepth 1 -maxdepth 1 -type d | wc -l)"
