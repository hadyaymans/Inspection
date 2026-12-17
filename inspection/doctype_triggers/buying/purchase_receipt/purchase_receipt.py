"""Hooks on ERPNext's Purchase Receipt. What arrives for an inspection purchase (For Inspection) is evaluated
before the receipt is submitted. Other receipts are left as in standard ERPNext."""

import frappe
from frappe import _


def validate(doc, method=None):
	"""A receipt against an inspection purchase order stays an inspection receipt, even if the tick is removed."""
	orders = {row.purchase_order for row in doc.items if row.get("purchase_order")}
	if orders and frappe.db.exists("Purchase Order", {"name": ("in", list(orders)), "for_inspection": 1}):
		doc.for_inspection = 1


def before_submit(doc, method=None):
	if doc.is_return or not doc.get("for_inspection"):
		return
	if not doc.receipt_evaluation:
		frappe.throw(_("Evaluate what was received (Receipt Evaluation) before submitting."))
	if doc.receipt_evaluation != "Accepted" and not (doc.receipt_evaluation_notes or "").strip():
		frappe.throw(_("Write the evaluation notes for a receipt {0}.").format(_(doc.receipt_evaluation)))
