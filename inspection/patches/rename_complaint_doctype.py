import frappe


def execute():
	"""Complaint was renamed Inspection Complaint: move the DocType, its table, links and records over.

	Only this app's own Complaint (module Inspection) is renamed; another app's Complaint (Healthcare) is left alone.
	"""
	if (
		frappe.db.get_value("DocType", "Complaint", "module") == "Inspection"
		and not frappe.db.exists("DocType", "Inspection Complaint")
	):
		frappe.rename_doc("DocType", "Complaint", "Inspection Complaint", force=True)
