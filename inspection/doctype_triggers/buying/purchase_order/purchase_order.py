"""Hooks on ERPNext's Purchase Order: only to approved suppliers, only for approved purchase requests."""

import frappe
from frappe import _

from inspection.doctype_triggers.buying.supplier.supplier import is_approved


def validate(doc, method=None):
	if not is_approved(doc.supplier):
		status = frappe.db.get_value("Supplier", doc.supplier, "approval_status") or "Pending"
		frappe.throw(
			_("{0} is not an approved supplier ({1}). Purchase orders go only to suppliers approved by a "
			  "Supplier Evaluation.").format(doc.supplier_name or doc.supplier, _(status))
		)
	for row in doc.items:
		if not row.material_request:
			frappe.throw(
				_("Row {0}: create the purchase order from an approved Purchase Request (Material Request).").format(
					row.idx
				)
			)
		if frappe.db.get_value("Material Request", row.material_request, "docstatus") != 1:
			frappe.throw(
				_("Row {0}: purchase request {1} is not approved by the General Manager yet.").format(
					row.idx, row.material_request
				)
			)
