"""Public check of a certificate from its QR code. Shows only what the certificate itself shows."""

import frappe

no_cache = 1


def get_context(context):
	key = frappe.form_dict.get("key")
	context.no_breadcrumbs = True
	context.certificate = None
	if key and len(key) == 20:
		context.certificate = frappe.db.get_value(
			"Inspection Certificate",
			{"verification_key": key, "docstatus": 1},
			["name", "document_type", "status", "result", "customer_name", "equipment_type", "serial_no",
			 "inspection_date", "issue_date", "valid_until", "superseded_by"],
			as_dict=True,
		)
	return context
