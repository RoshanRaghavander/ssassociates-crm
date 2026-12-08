#!/usr/bin/env bash
# Deploy the SS Associates CRM from this Mac: copy the source to the server, then build and restart there.
#   bash ss-associates-frappe-crm/deploy/deploy.sh
set -euo pipefail
HOST=root@200.97.180.48
HERE="$(cd "$(dirname "$0")/.." && pwd)"
ssh "$HOST" mkdir -p /opt/ssassociates-frappe/src
rsync -rlt --delete --exclude '._*' --exclude '.DS_Store' --exclude '__pycache__' --exclude '*.pyc' \
  "$HERE/ss_crm" "$HERE/deploy" "$HOST:/opt/ssassociates-frappe/src/"
# files copied from the exFAT drive arrive as mode 700; the frappe user in the image must be able to read them
ssh "$HOST" 'chmod 700 /opt/ssassociates-frappe; find /opt/ssassociates-frappe/src -type d -exec chmod 755 {} +; find /opt/ssassociates-frappe/src -type f -exec chmod 644 {} +'
ssh "$HOST" bash /opt/ssassociates-frappe/src/deploy/server-deploy.sh
