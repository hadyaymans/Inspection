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


@frappe.whitelist()
def zatca_integration_status(invoice_id: str, doctype: str):
	"""ksa_compliance asks for the ZATCA status on every refresh of a Sales Invoice or Payment Entry, also while it is
	new and unsaved (name "new-sales-invoice-…"); its permission check then loads a document that does not exist and the
	user sees "Not found". An unsaved document has no ZATCA status yet: answer empty, otherwise ask ksa_compliance."""
	if not frappe.db.exists(doctype, invoice_id):
		frappe.has_permission(doctype, throw=True)
		frappe.response["integration_status"] = ""
		return
	from ksa_compliance.ksa_compliance.doctype.sales_invoice_additional_fields.sales_invoice_additional_fields import (
		get_zatca_integration_status,
	)

	return get_zatca_integration_status(invoice_id, doctype)
