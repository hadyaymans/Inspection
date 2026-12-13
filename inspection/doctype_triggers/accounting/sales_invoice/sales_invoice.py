"""Inspection invoices come last: after every job order on the request is reported. On submit each invoice keeps
its inspection cost and profit (see inspection.costing)."""

import frappe
from frappe import _


def validate(doc, method=None):
	if not doc.get("inspection_request"):
		return
	status = frappe.db.get_value("Inspection Request", doc.inspection_request, "status")
	if status not in ("Certified", "Invoiced"):
		frappe.throw(_("Invoice the inspection after its certificates or reports are issued."))


def on_submit(doc, method=None):
	from inspection.costing import set_invoice_cost

	set_invoice_cost(doc)  # every invoice: inspectors, travel and equipment, kept for the profit reports
	if doc.get("inspection_request"):
		frappe.db.set_value(
			"Inspection Request", doc.inspection_request, {"sales_invoice": doc.name, "status": "Invoiced"}
		)
