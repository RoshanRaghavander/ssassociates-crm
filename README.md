# SS Associates CRM

Frappe CRM (v16) with the `ss_crm` app, which runs crm.ssassociates.info.

- `ss_crm/`: the app. Website enquiries (`api.py`), lead sources from Meta, WhatsApp and Google Ads (`lead_sources.py`), and the real-estate setup (`setup.py`).
- `deploy/`: the image (`Containerfile`), the stack (`compose.yaml`), and the deploy scripts.

Deploy on the server: copy `ss_crm/` and `deploy/` to `/opt/ssassociates-frappe/src/`, then run `bash /opt/ssassociates-frappe/src/deploy/server-deploy.sh`.

Secrets are never in this repo. They live in `/opt/ssassociates-frappe/secrets.env` and in the site config (`bench set-config`).
