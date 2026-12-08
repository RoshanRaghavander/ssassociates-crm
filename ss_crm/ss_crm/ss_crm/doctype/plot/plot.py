import frappe
from frappe.model.document import Document


class Plot(Document):
	"""One plot in a layout, named like "Brindhavan City · Plot 07" so names sort in order."""

	def autoname(self):
		self.name = f"{self.project} · Plot {int(self.plot_no or 0):02d}"

	def validate(self):
		if not self.plot_no or int(self.plot_no) < 1:
			frappe.throw("Plot no. must be 1 or more.")
