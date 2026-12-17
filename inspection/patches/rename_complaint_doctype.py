import frappe


def execute():
	"""Complaint was renamed Inspection Complaint: move the DocType, its table, links and records over."""
	if frappe.db.exists("DocType", "Complaint") and not frappe.db.exists("DocType", "Inspection Complaint"):
		frappe.rename_doc("DocType", "Complaint", "Inspection Complaint", force=True)
