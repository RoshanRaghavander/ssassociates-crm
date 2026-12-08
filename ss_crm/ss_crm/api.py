"""Website enquiries -> CRM Leads.

The website (ssassociates.info) posts its enquiry forms to /api/lead on its own domain. Caddy forwards only
same-site posts here and adds the X-SS-Lead-Key header from the server (the key is never in the page), so a
direct call to this method without the key is refused. Payload keys are the ones the website already sends.
"""

import hmac
import re

import frappe
from frappe.rate_limiter import rate_limit

PROJECTS = (
	"Brindhavan City", "IMPA City", "Mango Estate", "House + land", "Farm lands",
	"Hill-view plots", "Plots with trees", "Not sure yet",
)


def _text(value, limit):
	value = re.sub(r"\s+", " ", str(value or "")).strip()
	return value[:limit]


def _owner():
	"""Who new website enquiries go to: the first active Sales Manager (the SS Associates admin login)."""
	users = frappe.get_all(
		"Has Role",
		filters={"role": "Sales Manager", "parenttype": "User", "parent": ["not in", ["Administrator", "Guest"]]},
		pluck="parent",
	)
	for user in sorted(set(users)):
		if frappe.db.get_value("User", user, "enabled"):
			return user
	return None


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=30, seconds=60 * 60)
def web_enquiry(**data):
	expected = frappe.conf.get("ss_lead_key") or ""
	given = frappe.get_request_header("X-SS-Lead-Key") or ""
	if not expected or not hmac.compare_digest(given, expected):
		frappe.throw("Not allowed", frappe.PermissionError)

	first = _text(data.get("firstName"), 60)
	last = _text(data.get("lastName"), 60)
	digits = re.sub(r"\D", "", str(data.get("phoneNumber") or ""))
	if not (first or last) or len(digits) < 10:
		frappe.throw("A name and a 10-digit mobile number are needed.")
	mobile = "+91" + digits[-10:] if len(digits) in (10, 12) and digits[-10] in "6789" else "+" + digits[:15]

	project = data.get("cProject") if data.get("cProject") in PROJECTS else ""
	kind = "Site visit" if data.get("cEnquiryType") == "Site visit" else "Price enquiry"
	plot_text = _text(data.get("cPlot"), 120)
	plot = None
	m = re.match(r"\s*(\d+)", plot_text)
	if project and m:
		plot = frappe.db.get_value("Plot", {"project": project, "plot_no": int(m.group(1))}, "name")

	session_user = frappe.session.user
	frappe.set_user("Administrator")          # created by the system, so the owner gets an "assigned to you" alert
	try:
		lead = frappe.get_doc({
			"doctype": "CRM Lead",
			"first_name": first or last,
			"last_name": last if first else "",
			"mobile_no": mobile,
			"source": "Website" if frappe.db.exists("CRM Lead Source", "Website") else None,
			"lead_owner": _owner(),
			"ss_enquiry_type": kind,
			"ss_project": project,
			"ss_plot": plot,
			"ss_plot_text": plot_text,
			"ss_visit_day": _text(data.get("cVisitDay"), 60),
			"ss_page": _text(data.get("cPage"), 120),
			"ss_message": _text(data.get("description"), 1000),
		})
		lead.insert(ignore_permissions=True)
		frappe.db.commit()
	finally:
		frappe.set_user(session_user)
	return {"ok": True}
