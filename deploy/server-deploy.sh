#!/usr/bin/env bash
# Build the SS Associates CRM image and (re)start the stack on the server.
#   bash /opt/ssassociates-frappe/src/deploy/server-deploy.sh
# First run: creates secrets.env (root only), starts everything, creates crm.ssassociates.info with Frappe CRM and
# ss_crm, and sets the admin@ssassociates.info password. Later runs: rebuild, recreate changed containers, migrate.
# Every run re-applies the real-estate setup (ss_crm.setup.run, safe to repeat) and the website lead key.
set -euo pipefail
ROOT=/opt/ssassociates-frappe
SRC=$ROOT/src
SITE=crm.ssassociates.info
DC=(docker compose -p ssassociates-frappe -f "$SRC/deploy/compose.yaml" --env-file "$ROOT/secrets.env")

if [ ! -f "$ROOT/secrets.env" ]; then
  umask 077
  gen() { openssl rand -base64 48 | tr -dc 'A-Za-z0-9' | cut -c1-"$1"; }
  { echo "DB_PASSWORD=$(openssl rand -hex 24)"; echo "ADMIN_PASSWORD=$(gen 24)"; echo "USER_PASSWORD=$(gen 20)";
    echo "LEAD_KEY=$(openssl rand -hex 24)"; } > "$ROOT/secrets.env"
  echo "Created $ROOT/secrets.env (root only)."
fi
set -a; . "$ROOT/secrets.env"; set +a

TAG=$(date +%Y%m%d-%H%M)
echo "== building ssassociates-frappe:$TAG"
docker build -t ssassociates-frappe:latest -t "ssassociates-frappe:$TAG" -f "$SRC/deploy/Containerfile" "$SRC"

echo "== starting the stack"
"${DC[@]}" up -d --remove-orphans

if ! "${DC[@]}" exec -T backend test -f "sites/$SITE/site_config.json"; then
  echo "== creating $SITE"
  "${DC[@]}" exec -T backend bench new-site "$SITE" \
    --mariadb-user-host-login-scope='%' --db-root-password "$DB_PASSWORD" \
    --admin-password "$ADMIN_PASSWORD" --install-app crm --install-app ss_crm
  "${DC[@]}" exec -T backend bench --site "$SITE" set-config host_name "https://$SITE"
  "${DC[@]}" exec -T backend bench --site "$SITE" enable-scheduler
  "${DC[@]}" exec -T backend bench use "$SITE"
  FIRST=1
else
  echo "== migrating $SITE"
  "${DC[@]}" exec -T backend bench --site "$SITE" migrate
  FIRST=0
fi
"${DC[@]}" exec -T backend bench --site "$SITE" set-config ss_lead_key "$LEAD_KEY" >/dev/null
"${DC[@]}" exec -T backend bench --site "$SITE" set-config --parse scheduler_interval 60
echo "== real-estate setup"
"${DC[@]}" exec -T backend bench --site "$SITE" execute ss_crm.setup.run
if [ "$FIRST" = 1 ]; then
  "${DC[@]}" exec -T -e SS_PASSWORD="$USER_PASSWORD" backend bench --site "$SITE" execute ss_crm.setup.set_password_from_env
fi
"${DC[@]}" exec -T backend bench --site "$SITE" clear-cache
"${DC[@]}" exec -T backend bench --site "$SITE" clear-website-cache
install -m 644 "$SRC/deploy/ssassociates-frappe-backup.cron" /etc/cron.d/ssassociates-frappe-backup
"${DC[@]}" ps --format "table {{.Service}}\t{{.Status}}"
echo "== done: ssassociates-frappe:$TAG"
