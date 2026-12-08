"""List and board columns for a plot business: who, how to reach them, which project and plot, stage, source.
Only the default columns change; Frappe CRM's lead and deal behaviour is inherited as is."""

from crm.fcrm.doctype.crm_deal.crm_deal import CRMDeal
from crm.fcrm.doctype.crm_lead.crm_lead import CRMLead


class SSLead(CRMLead):
	@staticmethod
	def default_list_data():
		columns = [
			{"label": "Full Name", "type": "Data", "key": "lead_name", "width": "12rem"},
			{"label": "Mobile No.", "type": "Data", "key": "mobile_no", "width": "10rem"},
			{"label": "Project", "type": "Select", "key": "ss_project", "width": "9rem"},
			{"label": "Interested plot", "type": "Link", "key": "ss_plot", "options": "Plot", "width": "12rem"},
			{"label": "Status", "type": "Link", "options": "CRM Lead Status", "key": "status", "width": "8rem"},
			{"label": "Source", "type": "Link", "options": "CRM Lead Source", "key": "source", "width": "8rem"},
			{"label": "Assigned To", "type": "Text", "key": "_assign", "width": "10rem"},
			{"label": "Last Modified", "type": "Datetime", "key": "modified", "width": "8rem"},
		]
		rows = ["name", "lead_name", "status", "mobile_no", "email", "lead_owner", "first_name", "organization",
		        "ss_project", "ss_plot", "ss_enquiry_type", "source", "sla_status", "response_by",
		        "first_response_time", "first_responded_on", "modified", "_assign", "image"]
		return {"columns": columns, "rows": rows}

	@staticmethod
	def default_kanban_settings():
		return {"column_field": "status", "title_field": "lead_name",
		        "kanban_fields": '["mobile_no", "ss_project", "ss_plot", "_assign", "modified"]'}


class SSDeal(CRMDeal):
	@staticmethod
	def default_list_data():
		columns = [
			{"label": "Name", "type": "Data", "key": "lead_name", "width": "12rem"},
			{"label": "Mobile No.", "type": "Data", "key": "mobile_no", "width": "10rem"},
			{"label": "Project", "type": "Select", "key": "ss_project", "width": "9rem"},
			{"label": "Plot", "type": "Link", "key": "ss_plot", "options": "Plot", "width": "12rem"},
			{"label": "Status", "type": "Link", "options": "CRM Deal Status", "key": "status", "width": "8rem"},
			{"label": "Deal value", "type": "Currency", "key": "deal_value", "width": "9rem"},
			{"label": "Assigned To", "type": "Text", "key": "_assign", "width": "10rem"},
			{"label": "Last Modified", "type": "Datetime", "key": "modified", "width": "8rem"},
		]
		rows = ["name", "lead_name", "organization", "status", "email", "currency", "mobile_no", "deal_owner",
		        "ss_project", "ss_plot", "deal_value", "expected_closure_date", "sla_status", "response_by",
		        "first_response_time", "first_responded_on", "modified", "_assign"]
		return {"columns": columns, "rows": rows}

	@staticmethod
	def default_kanban_settings():
		return {"column_field": "status", "title_field": "lead_name",
		        "kanban_fields": '["mobile_no", "ss_project", "ss_plot", "deal_value", "_assign"]'}
