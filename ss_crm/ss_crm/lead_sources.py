"""Leads from ad platforms and WhatsApp -> CRM Leads.

Endpoints (public, verified by signature or key; the site's config holds every secret):

  Meta lead ads (Facebook + Instagram)   /api/method/ss_crm.lead_sources.meta
  WhatsApp Cloud API (inbound messages)  /api/method/ss_crm.lead_sources.whatsapp
  Google Ads lead form extension          /api/method/ss_crm.lead_sources.google

Site config keys (set with `bench --site crm.ssassociates.info set-config ...`, never in code):

  meta_verify_token, meta_app_secret, meta_page_access_token
  wa_verify_token, wa_app_secret, wa_access_token
  google_lead_key

A missing key fails closed: the endpoint refuses the request.
"""

import hashlib
import hmac
import json
import re
import urllib.parse
import urllib.request

import frappe

GRAPH = "https://graph.facebook.com/v21.0"
STANDARD_FIELDS = {"full_name", "first_name", "last_name", "phone_number", "email"}


# ---------- pure helpers (no database) ----------

def mobile(raw):
	"""Indian numbers are stored as +91XXXXXXXXXX; anything else keeps its country code."""
	digits = re.sub(r"\D", "", str(raw or ""))
	if len(digits) in (10, 12) and digits[-10] in "6789":
		return "+91" + digits[-10:]
	return "+" + digits[:15] if digits else ""


def signature_ok(raw_body, header, secret):
	"""Meta signs the raw body: X-Hub-Signature-256 = sha256=HMAC(app_secret, body)."""
	if not (raw_body is not None and header and secret):
		return False
	expected = "sha256=" + hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
	return hmac.compare_digest(expected, header)


def meta_leadgen_ids(payload):
	"""The webhook only says which lead changed; the lead's details come from the Graph API."""
	out = []
	for entry in payload.get("entry") or []:
		for change in entry.get("changes") or []:
			value = change.get("value") or {}
			if change.get("field") == "leadgen" and value.get("leadgen_id"):
				out.append((str(value["leadgen_id"]), str(value.get("form_id") or "")))
	return out


def meta_lead_from_graph(lead, form_id):
	"""Turn a Graph lead record into (source, name, phone, email, message, page)."""
	source = "Instagram" if lead.get("platform") == "ig" else "Facebook"
	fields = {}
	for item in lead.get("field_data") or []:
		values = item.get("values") or []
		fields[item.get("name", "")] = str(values[0]) if values else ""
	name = fields.get("full_name") or " ".join(
		p for p in (fields.get("first_name"), fields.get("last_name")) if p)
	extra = [f"{k.replace('_', ' ')}: {v}" for k, v in fields.items() if k not in STANDARD_FIELDS and v]
	page = f"{source} lead form {form_id}".strip()
	return source, name, fields.get("phone_number", ""), fields.get("email", ""), "\n".join(extra), page


def whatsapp_messages(payload):
	"""Inbound WhatsApp text messages as dicts; delivery receipts are ignored."""
	out = []
	for entry in payload.get("entry") or []:
		for change in entry.get("changes") or []:
			value = change.get("value") or {}
			names = {c.get("wa_id"): (c.get("profile") or {}).get("name", "") for c in value.get("contacts") or []}
			for msg in value.get("messages") or []:
				out.append({
					"id": msg.get("id", ""),
					"from": msg.get("from", ""),
					"name": names.get(msg.get("from"), ""),
					"text": (msg.get("text") or {}).get("body", "") if msg.get("type") == "text" else f"[{msg.get('type', 'message')}]",
				})
	return out


def google_fields(payload):
	"""Google lead form: user_column_data holds (column_id, string_value) pairs."""
	cols = {c.get("column_id", ""): c.get("string_value", "") for c in payload.get("user_column_data") or []}
	name = cols.get("FULL_NAME") or " ".join(p for p in (cols.get("FIRST_NAME"), cols.get("LAST_NAME")) if p)
	extra = [f"{c.get('column_name') or c.get('column_id')}: {c.get('string_value')}"
	         for c in payload.get("user_column_data") or []
	         if c.get("column_id") not in ("FULL_NAME", "FIRST_NAME", "LAST_NAME", "PHONE_NUMBER", "EMAIL")]
	return name, cols.get("PHONE_NUMBER", ""), cols.get("EMAIL", ""), "\n".join(x for x in extra if x)


def _graph_get(path, token):
	query = urllib.parse.urlencode({"access_token": token})
	with urllib.request.urlopen(f"{GRAPH}/{path}?{query}", timeout=20) as r:
		return json.loads(r.read().decode())


# ---------- Frappe side ----------

def _as_administrator(fn, *args):
	"""Leads are created by the system, so the owner gets an 'assigned to you' alert (same as the website form)."""
	user = frappe.session.user
	frappe.set_user("Administrator")
	try:
		return fn(*args)
	finally:
		frappe.set_user(user)


def _find_by_ref(ref):
	return frappe.db.get_value("CRM Lead", {"ss_external_ref": ref}, "name")


def _find_by_mobile(number):
	return frappe.db.get_value("CRM Lead", {"mobile_no": number}, "name") if number else None


def _new_lead(source, name, phone, email, message, page, ref):
	from ss_crm.api import _owner

	number = mobile(phone)
	first = (name or "").strip()[:60] or (number or "Unknown")
	lead = frappe.get_doc({
		"doctype": "CRM Lead",
		"first_name": first,
		"mobile_no": number,
		"email": (email or "").strip()[:140],
		"source": source if frappe.db.exists("CRM Lead Source", source) else "Other",
		"lead_owner": _owner(),
		"ss_enquiry_type": "Price enquiry",
		"ss_page": page[:120],
		"ss_message": (message or "")[:1000],
		"ss_external_ref": ref,
	})
	lead.insert(ignore_permissions=True)
	frappe.db.commit()
	return lead.name


def _record(source, name, phone, email, message, page, ref):
	"""Create the lead once per external reference (Meta lead id, WhatsApp message id, Google lead id)."""
	if _find_by_ref(ref):
		return "duplicate"
	return _new_lead(source, name, phone, email, message, page, ref)


def _verify_challenge(verify_token):
	"""Meta's subscription check: echo hub.challenge as plain text when the token matches."""
	args = frappe.form_dict
	if args.get("hub.mode") == "subscribe" and verify_token and hmac.compare_digest(
			args.get("hub.verify_token") or "", verify_token):
		frappe.response.update({
			"type": "download",
			"filecontent": args.get("hub.challenge") or "",
			"filename": "challenge.txt",
			"content_type": "text/plain",
			"display_content_as": "inline",
		})
		return True
	frappe.throw("Not allowed", frappe.PermissionError)


def _raw_body():
	return frappe.request.get_data(cache=True) if frappe.request else b""


# ---------- endpoints ----------

@frappe.whitelist(allow_guest=True, methods=["GET", "POST"])
def meta(**data):
	if frappe.request.method == "GET":
		_verify_challenge(frappe.conf.get("meta_verify_token"))
		return None
	raw = _raw_body()
	if not signature_ok(raw, frappe.get_request_header("X-Hub-Signature-256"), frappe.conf.get("meta_app_secret")):
		frappe.throw("Not allowed", frappe.PermissionError)
	token = frappe.conf.get("meta_page_access_token")
	if not token:
		frappe.throw("Meta access token is not set on the site", frappe.ValidationError)

	created = []
	for leadgen_id, form_id in meta_leadgen_ids(json.loads(raw or b"{}")):
		ref = f"meta:{leadgen_id}"
		if _find_by_ref(ref):
			continue
		lead = _graph_get(leadgen_id, token)
		source, name, phone, email, message, page = meta_lead_from_graph(lead, form_id)
		created.append(_as_administrator(_record, source, name, phone, email, message, page, ref))
	return {"ok": True, "created": [c for c in created if c and c != "duplicate"]}


@frappe.whitelist(allow_guest=True, methods=["GET", "POST"])
def whatsapp(**data):
	if frappe.request.method == "GET":
		_verify_challenge(frappe.conf.get("wa_verify_token"))
		return None
	raw = _raw_body()
	if not signature_ok(raw, frappe.get_request_header("X-Hub-Signature-256"), frappe.conf.get("wa_app_secret")):
		frappe.throw("Not allowed", frappe.PermissionError)

	created = []
	for msg in whatsapp_messages(json.loads(raw or b"{}")):
		ref = f"wa:{msg['id']}"
		if _find_by_ref(ref):
			continue
		number = mobile(msg["from"])
		existing = _find_by_mobile(number)
		if existing:
			# a returning WhatsApp contact: keep the conversation on their enquiry
			frappe.get_doc("CRM Lead", existing).add_comment("Comment", f"WhatsApp: {msg['text']}")
			continue
		created.append(_as_administrator(
			_record, "WhatsApp", msg["name"], number, "", msg["text"], "WhatsApp chat", ref))
	return {"ok": True, "created": [c for c in created if c and c != "duplicate"]}


@frappe.whitelist(allow_guest=True, methods=["POST"])
def google(**data):
	key = frappe.conf.get("google_lead_key") or ""
	payload = frappe.request.get_json(silent=True) or {}
	given = str(payload.get("google_key") or "")
	if not key or not hmac.compare_digest(given, key):
		frappe.throw("Not allowed", frappe.PermissionError)
	if payload.get("is_test"):
		return {"ok": True, "skipped": "test lead"}

	ref = f"google:{payload.get('lead_id', '')}"
	if not payload.get("lead_id") or _find_by_ref(ref):
		return {"ok": True, "created": None}
	name, phone, email, message = google_fields(payload)
	created = _as_administrator(_record, "Google Ads", name, phone, email, message,
	                            f"Google Ads form {payload.get('form_id', '')}".strip(), ref)
	return {"ok": True, "created": created if created != "duplicate" else None}
