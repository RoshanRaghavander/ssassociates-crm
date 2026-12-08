"""SS Associates real-estate setup for Frappe CRM. Safe to run again.

	bench --site crm.ssassociates.info execute ss_crm.setup.run
"""

import json
import os

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

APP = "SS Associates CRM"
LOGO = "/assets/ss_crm/images/logo-mark.svg"
FAVICON = "/assets/ss_crm/images/favicon.png"
ADMIN_EMAIL = "admin@ssassociates.info"
PROJECTS = "\nBrindhavan City\nIMPA City\nMango Estate\nHouse + land\nFarm lands\nHill-view plots\nPlots with trees\nNot sure yet"

# enquiry (lead) stages, in order: (name, colour, type)
LEAD_STATUSES = [
	("New", "gray", "Open"), ("Called", "orange", "Ongoing"), ("Site visit fixed", "amber", "Ongoing"),
	("Visited site", "blue", "Ongoing"), ("Negotiating", "purple", "Ongoing"), ("Converted", "green", "Won"),
	("Not interested", "red", "Lost"),
]
# booking (deal) stages: (name, colour, type, probability)
DEAL_STATUSES = [
	("Interested", "gray", "Open", 10), ("Site visited", "orange", "Ongoing", 30), ("Price shared", "blue", "Ongoing", 50),
	("Negotiating", "purple", "Ongoing", 70), ("Token paid", "amber", "Ongoing", 90), ("Booked", "green", "Won", 100),
	("Lost", "red", "Lost", 0),
]
SOURCES = ["Website", "WhatsApp", "Phone call", "Walk-in", "Referral", "Existing buyer", "YouTube", "Facebook",
           "Instagram", "Google Ads", "Flyer / newspaper", "Other"]
LOST_REASONS = ["Budget", "Location", "Bought elsewhere", "Not reachable", "Just enquiring", "Other"]


# Frappe CRM's labels, in the words of a plot business. Applied as English "translations", so no CRM code changes.
WORDS = {
	# (lower-case "lead"/"deal" are left out: the database matches labels case-insensitively)
	"Lead": "Enquiry", "Leads": "Enquiries", "Deal": "Booking", "Deals": "Bookings",
	"Organization": "Company", "Organizations": "Companies", "New Organization": "New company",
	"Convert to Deal": "Convert to booking", "Convert to deal": "Convert to booking",
	"Create Lead": "New enquiry", "Create Deal": "New booking", "New Deal": "New booking",
	"Deal Owner": "Booking owner", "Lead owner": "Enquiry owner", "Lead Owner": "Enquiry owner",
	"Leads & Deals": "Enquiries & bookings", "Open leads and deals": "Open enquiries and bookings",
	"Leads and deals created in": "Enquiries and bookings created in", "Leads created in": "Enquiries created in",
	"Deals created in": "Bookings created in", "My leads and deals": "My enquiries and bookings",
	"My leads": "My enquiries", "My deals": "My bookings", "My Open Deals": "My open bookings",
	"No leads yet": "No enquiries yet", "No deals yet": "No bookings yet", "Open lead": "Open enquiry",
	"Open deal": "Open booking", "View leads": "View enquiries", "View deals": "View bookings",
	"Total Leads": "Total enquiries", "Ongoing Deals": "Ongoing bookings", "Won Deals": "Bookings won",
	"Deals won": "Bookings won", "Avg Deal Value": "Avg booking value", "Avg Won Deal Value": "Avg booked value",
	"Avg Ongoing Deal Value": "Avg ongoing booking value", "Deals by Stage": "Bookings by stage",
	"Deals by Ongoing & Won Stage": "Bookings by stage", "Leads by Source": "Enquiries by source",
	"Deals by Source": "Bookings by source", "Deals by Salesperson": "Bookings by salesperson",
	"Deals by Territory": "Bookings by area", "Lost Deal Reasons": "Why bookings were lost",
	"Avg Time to Close a Lead": "Avg time to close an enquiry", "Avg Time to Close a Deal": "Avg time to close a booking",
	"Deal Status": "Booking stage", "Lead ID": "Enquiry ID", "Deal ID": "Booking ID",
	"Largest open deals": "Largest open bookings", "Your biggest open deals by value": "Your biggest open bookings by value",
	"Cannot convert a lost lead to deal": "A lost enquiry can't become a booking",
	"Are you sure you want to convert {0} lead(s) to deal(s)?": "Convert {0} enquiry(s) to booking(s)?",
	"Leads and deals you work on will show up here.": "Enquiries and bookings you work on show up here.",
	"No leads or deals in this period.": "No enquiries or bookings in this period.",
	"Set an Organization": "Set a company", "Add Organization...": "Add company...", "Delete Organization": "Delete company",
}


def default_language(doc, method=None):
	if not doc.get("language"):
		doc.language = frappe.db.get_single_value("System Settings", "language") or "en"


def words():
	for source, target in WORDS.items():
		found = frappe.db.sql(
			"select name from `tabTranslation` where language = 'en' and binary source_text = %s", source)
		name = found[0][0] if found else None
		if name:
			frappe.db.set_value("Translation", name, "translated_text", target)
		else:
			frappe.get_doc({"doctype": "Translation", "language": "en", "source_text": source,
			                "translated_text": target}).insert(ignore_permissions=True)
	for u in frappe.get_all("User", filters={"user_type": "System User", "enabled": 1}, pluck="name"):
		if not frappe.db.get_value("User", u, "language"):
			frappe.db.set_value("User", u, "language", "en")
	frappe.cache.delete_value("lang_user_translations") if hasattr(frappe, "cache") else None


def run():
	settings()
	statuses()
	masters()
	fields()
	layouts()
	admin_user()
	plots()
	words()
	frappe.db.commit()
	frappe.clear_cache()
	print("ss_crm setup done")


def settings():
	ss = frappe.get_single("System Settings")
	ss.app_name = APP
	ss.country = "India"
	ss.time_zone = "Asia/Kolkata"
	ss.currency = "INR"
	ss.date_format = "dd-mm-yyyy"
	ss.number_format = "#,##,###.##"
	ss.language = "en"
	if ss.meta.has_field("login_with_email_link"):
		ss.login_with_email_link = 0      # needs outgoing email; off until an email account is set up
	ss.enable_password_policy = 1
	ss.minimum_password_score = 2
	if ss.meta.has_field("default_app"):
		ss.default_app = "crm"
	ss.setup_complete = 1
	ss.flags.ignore_mandatory = True
	ss.save(ignore_permissions=True)
	if frappe.db.table_exists("Installed Application"):
		frappe.db.sql("update `tabInstalled Application` set is_setup_complete = 1")
	if frappe.db.exists("Currency", "INR"):
		frappe.db.set_value("Currency", "INR", "enabled", 1)

	ws = frappe.get_single("Website Settings")
	ws.app_name = APP
	ws.app_logo = LOGO
	ws.favicon = FAVICON
	ws.disable_signup = 1
	for f, v in (("hide_footer_signup", 1), ("footer_powered", " "), ("show_footer_on_login", 0)):
		if ws.meta.has_field(f):
			ws.set(f, v)
	ws.flags.ignore_mandatory = True
	ws.save(ignore_permissions=True)

	if frappe.db.exists("DocType", "Navbar Settings"):
		ns = frappe.get_single("Navbar Settings")
		ns.app_logo = LOGO
		ns.save(ignore_permissions=True)

	fs = frappe.get_single("FCRM Settings")
	fs.brand_name = "SS Associates"
	# the brand menu: no Frappe help, docs, "About Frappe CRM" or Frappe Cloud items
	for d in fs.get("dropdown_items") or []:
		if d.get("name1") in ("login_to_fc", "help", "documentation", "about"):
			d.hidden = 1
	# a "Plots" link in the CRM's brand menu (top left), to the plot inventory
	if not any(d.label == "Plots" for d in fs.get("dropdown_items") or []):
		fs.append("dropdown_items", {"label": "Plots", "type": "Route", "route": "/desk/plot", "icon": "map",
		                             "open_in_new_window": 0, "is_standard": 0, "hidden": 0})
	fs.brand_logo = LOGO
	fs.favicon = FAVICON
	fs.currency = "INR"
	for f, v in (("setup_completed", 1), ("disable_onboarding", 1)):
		if fs.meta.has_field(f):
			fs.set(f, v)
	fs.flags.ignore_mandatory = True
	fs.save(ignore_permissions=True)


def _sync_statuses(doctype, key, wanted, used_field):
	names = [w[0] for w in wanted]
	for i, row in enumerate(wanted, start=1):
		name, color, kind = row[0], row[1], row[2]
		doc = frappe.get_doc(doctype, name) if frappe.db.exists(doctype, name) else frappe.new_doc(doctype)
		doc.set(key, name)
		doc.color = color
		doc.type = kind
		doc.position = i
		if len(row) > 3 and doc.meta.has_field("probability"):
			doc.probability = row[3]
		doc.save(ignore_permissions=True) if not doc.is_new() else doc.insert(ignore_permissions=True)
	# remove the generic sales stages nobody uses (only when no record is in them)
	parent = "CRM Lead" if doctype == "CRM Lead Status" else "CRM Deal"
	for old in frappe.get_all(doctype, pluck="name"):
		if old not in names and not frappe.db.count(parent, {used_field: old}):
			frappe.delete_doc(doctype, old, ignore_permissions=True, force=True)


def statuses():
	_sync_statuses("CRM Lead Status", "lead_status", LEAD_STATUSES, "status")
	_sync_statuses("CRM Deal Status", "deal_status", DEAL_STATUSES, "status")


def masters():
	for s in SOURCES:
		if not frappe.db.exists("CRM Lead Source", s):
			frappe.get_doc({"doctype": "CRM Lead Source", "source_name": s}).insert(ignore_permissions=True)
	for s in frappe.get_all("CRM Lead Source", pluck="name"):
		if s not in SOURCES and not frappe.db.count("CRM Lead", {"source": s}) and not frappe.db.count("CRM Deal", {"source": s}):
			frappe.delete_doc("CRM Lead Source", s, ignore_permissions=True, force=True)
	for r in LOST_REASONS:
		if not frappe.db.exists("CRM Lost Reason", r):
			frappe.get_doc({"doctype": "CRM Lost Reason", "lost_reason": r}).insert(ignore_permissions=True)
	# Frappe CRM ships software-sales reasons (Poor Fit, Missing Features ...); drop the unused ones
	for r in frappe.get_all("CRM Lost Reason", pluck="name"):
		if r not in LOST_REASONS and not frappe.db.count("CRM Lead", {"lost_reason": r}) and not frappe.db.count("CRM Deal", {"lost_reason": r}):
			frappe.delete_doc("CRM Lost Reason", r, ignore_permissions=True, force=True)


def fields():
	lead = [
		dict(fieldname="ss_section", fieldtype="Section Break", label="Enquiry", insert_after="source"),
		dict(fieldname="ss_enquiry_type", fieldtype="Select", label="Enquiry type", options="\nPrice enquiry\nSite visit",
		     insert_after="ss_section", in_list_view=1, in_standard_filter=1),
		dict(fieldname="ss_project", fieldtype="Select", label="Project", options=PROJECTS, insert_after="ss_enquiry_type",
		     in_list_view=1, in_standard_filter=1),
		dict(fieldname="ss_plot", fieldtype="Link", label="Interested plot", options="Plot", insert_after="ss_project"),
		dict(fieldname="ss_plot_text", fieldtype="Data", label="Plot (from website)", insert_after="ss_plot"),
		dict(fieldname="ss_visit_day", fieldtype="Data", label="Visit day", insert_after="ss_plot_text"),
		dict(fieldname="ss_page", fieldtype="Data", label="Website page", insert_after="ss_visit_day"),
		dict(fieldname="ss_message", fieldtype="Small Text", label="Message", insert_after="ss_page"),
		dict(fieldname="ss_external_ref", fieldtype="Data", label="External reference", insert_after="ss_message",
		     read_only=1),
	]
	deal = [
		dict(fieldname="ss_section", fieldtype="Section Break", label="Plot", insert_after="source"),
		dict(fieldname="ss_project", fieldtype="Select", label="Project", options=PROJECTS, insert_after="ss_section",
		     in_list_view=1, in_standard_filter=1),
		dict(fieldname="ss_plot", fieldtype="Link", label="Plot", options="Plot", insert_after="ss_project"),
	]
	create_custom_fields({"CRM Lead": lead, "CRM Deal": deal}, update=True)


def _layout(dt, kind, layout):
	name = f"{dt}-{kind}"
	doc = frappe.get_doc("CRM Fields Layout", name) if frappe.db.exists("CRM Fields Layout", name) else frappe.new_doc("CRM Fields Layout")
	doc.dt, doc.type, doc.layout = dt, kind, json.dumps(layout)
	doc.save(ignore_permissions=True) if not doc.is_new() else doc.insert(ignore_permissions=True)


def _cols(*groups):
	return [{"name": f"column_{i}", "fields": list(g)} for i, g in enumerate(groups)]


def layouts():
	_layout("CRM Lead", "Quick Entry", [
		{"name": "person_section", "columns": _cols(["first_name", "mobile_no"], ["last_name", "email"])},
		{"name": "enquiry_section", "columns": _cols(["ss_project", "source"], ["ss_plot", "ss_enquiry_type"])},
		{"name": "lead_section", "columns": _cols(["status"], ["lead_owner"])},
	])
	_layout("CRM Lead", "Side Panel", [
		{"label": "Enquiry", "name": "enquiry_section", "opened": True,
		 "columns": _cols(["ss_enquiry_type", "ss_project", "ss_plot", "ss_plot_text", "ss_visit_day", "source", "lead_owner"])},
		{"label": "Person", "name": "person_section", "opened": True,
		 "columns": _cols(["salutation", "first_name", "last_name", "mobile_no", "email"])},
		{"label": "From the website", "name": "website_section", "opened": True, "columns": _cols(["ss_message", "ss_page"])},
	])
	_layout("CRM Lead", "Data Fields", [
		{"label": "Enquiry", "name": "enquiry_section", "opened": True,
		 "columns": _cols(["ss_enquiry_type", "ss_project", "ss_plot"], ["ss_plot_text", "ss_visit_day", "source"], ["lead_owner", "ss_page"])},
		{"label": "Person", "name": "person_section", "opened": True,
		 "columns": _cols(["salutation", "email"], ["first_name", "mobile_no"], ["last_name"])},
		{"label": "Message", "name": "message_section", "opened": True, "columns": _cols(["ss_message"])},
	])
	_layout("CRM Deal", "Side Panel", [
		{"label": "Contacts", "name": "contacts_section", "opened": True, "editable": False, "contacts": []},
		{"label": "Booking", "name": "booking_section", "opened": True,
		 "columns": _cols(["ss_project", "ss_plot", "deal_value", "expected_closure_date", "closed_date", "probability",
		                   "next_step", "source", "deal_owner"])},
	])
	_layout("CRM Deal", "Data Fields", [{"name": "first_tab", "sections": [
		{"label": "Booking", "name": "booking_section", "opened": True,
		 "columns": _cols(["ss_project", "ss_plot", "deal_value"], ["expected_closure_date", "closed_date", "probability"],
		                  ["next_step", "source", "deal_owner"])}]}])


def admin_user():
	if not frappe.db.exists("User", ADMIN_EMAIL):
		frappe.get_doc({
			"doctype": "User", "email": ADMIN_EMAIL, "first_name": "SS Associates", "last_name": "Admin",
			"user_type": "System User", "send_welcome_email": 0, "time_zone": "Asia/Kolkata",
		}).insert(ignore_permissions=True)
	user = frappe.get_doc("User", ADMIN_EMAIL)
	user.add_roles("System Manager", "Sales Manager", "Sales User")
	if user.meta.has_field("default_app"):
		user.default_app = "crm"
		user.save(ignore_permissions=True)


def plots():
	if frappe.db.count("Plot"):
		return
	path = os.path.join(os.path.dirname(__file__), "data", "plots.json")
	for p in json.load(open(path)):
		frappe.get_doc({
			"doctype": "Plot", "project": p["project"], "plot_no": p["plotNo"], "size_sqft": p["size"],
			"facing": p["facing"], "street": p["street"], "status": p["status"],
			"notes": "Sample layout from the website. Replace with the approved DTCP plan.",
		}).insert(ignore_permissions=True)


def set_password_from_env():
	"""Set the SS Associates admin login's password from SS_PASSWORD (passed by server-deploy.sh, never printed)."""
	from frappe.utils.password import update_password
	pw = os.environ.get("SS_PASSWORD") or ""
	if len(pw) < 12:
		raise SystemExit("SS_PASSWORD missing or too short")
	update_password(ADMIN_EMAIL, pw)
	frappe.db.commit()
	print("password set for", ADMIN_EMAIL)
