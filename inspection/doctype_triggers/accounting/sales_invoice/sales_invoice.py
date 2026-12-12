"""Inspection invoices come last: after every job order on the request is reported."""

import frappe
from frappe import _


def validate(doc, method=None):
	if not doc.get("inspection_request"):
		return
	status = frappe.db.get_value("Inspection Request", doc.inspection_request, "status")
	if status not in ("Certified", "Invoiced"):
		frappe.throw(_("Invoice the inspection after its certificates or reports are issued."))


def on_submit(doc, method=None):
	if doc.get("inspection_request"):
		frappe.db.set_value(
			"Inspection Request", doc.inspection_request, {"sales_invoice": doc.name, "status": "Invoiced"}
		)
