"""Quotations raised from an Inspection Request: VAT and validity are required; the request follows them."""

import frappe
from frappe import _


def validate(doc, method=None):
	if not doc.get("inspection_request"):
		return
	if not doc.valid_till:
		frappe.throw(_("An inspection quotation needs a validity date."))
	if not doc.taxes:
		frappe.throw(_("An inspection quotation must carry VAT."))
	request = frappe.db.get_value("Inspection Request", doc.inspection_request, ["customer", "docstatus"], as_dict=True)
	if request.docstatus != 1 or doc.party_name != request.customer:
		frappe.throw(_("The quotation must be for the approved service order's customer."))


def on_submit(doc, method=None):
	if doc.get("inspection_request"):
		frappe.db.set_value("Inspection Request", doc.inspection_request, {"quotation": doc.name, "status": "Quoted"})
