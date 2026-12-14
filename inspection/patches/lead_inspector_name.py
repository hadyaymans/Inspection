import frappe


def execute():
	"""Job orders saved before the lead inspector's name was filled in."""
	frappe.db.sql(
		"""update `tabInspection Work Order` wo join `tabEmployee` e on e.name = wo.lead_inspector
		set wo.lead_inspector_name = e.employee_name
		where ifnull(wo.lead_inspector_name, '') = ''"""
	)
