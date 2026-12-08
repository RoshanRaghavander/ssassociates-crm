app_name = "ss_crm"
app_title = "SS Associates CRM"
app_publisher = "SS Associates"
app_description = "Real-estate setup for Frappe CRM: plots, website enquiries, branding"
app_email = "admin@ssassociates.info"
app_license = "Proprietary"

# crm.ssassociates.info/ goes straight to the CRM (the CRM sends guests to the login page).
website_redirects = [
	{"source": "/", "target": "/crm"},
	{"source": "/app/home", "target": "/crm"},
]

# Setup runs from server-deploy.sh (bench execute ss_crm.setup.run), not at install, so a setup error never blocks site creation.

# Plot-business list and board columns for enquiries (leads) and bookings (deals)
override_doctype_class = {
	"CRM Lead": "ss_crm.overrides.SSLead",
	"CRM Deal": "ss_crm.overrides.SSDeal",
}

# New users get English, so the SS wording (Enquiries, Bookings ...) from ss_crm.setup applies to them too
doc_events = {
	"User": {"before_insert": "ss_crm.setup.default_language"},
}

# Page titles say "SS Associates CRM", not "Frappe CRM"
after_request = ["ss_crm.branding.rebrand_html"]
