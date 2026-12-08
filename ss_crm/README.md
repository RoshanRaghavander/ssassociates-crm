# ss_crm

The SS Associates layer on top of Frappe CRM (crm.ssassociates.info):

- **Plot** doctype: the plot inventory (project, plot no., size, facing, street, status, internal price).
- `ss_crm.api.web_enquiry`: the website's enquiry forms post here, through Caddy (`/api/lead` on ssassociates.info).
- `ss_crm.setup.run`: real-estate stages, sources, lead fields and layouts, branding, the admin login and the plot list. It is safe to run again.
