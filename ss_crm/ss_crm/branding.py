"""Frappe CRM's page shell hard-codes "Frappe CRM" (tab title, home-screen name). Swap in the SS Associates name
on the way out, and drop the framework's "Built on" comment and generator tag, so no other brand shows, even in
the page source. (Asset paths like /assets/frappe/... are code, not branding, and stay.)"""
import re

_CREDIT = re.compile(rb"<!-- Built on Frappe[^>]*-->\s*|<meta name=\"generator\" content=\"frappe\">\s*")


def rebrand_html(response=None, request=None):
	try:
		if response is None or getattr(response, "direct_passthrough", False):
			return
		if not (response.content_type or "").startswith("text/html"):
			return
		data = response.get_data()
		new = _CREDIT.sub(b"", data.replace(b"Frappe CRM", b"SS Associates CRM"))
		if new != data:
			response.set_data(new)
	except Exception:
		pass
