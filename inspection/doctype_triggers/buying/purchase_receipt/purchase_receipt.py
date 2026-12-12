"""Hooks on ERPNext's Purchase Receipt: what arrived is evaluated before the receipt is submitted."""

import frappe
from frappe import _


def before_submit(doc, method=None):
	if doc.is_return:
		return
	if not doc.receipt_evaluation:
		frappe.throw(_("Evaluate what was received (Receipt Evaluation) before submitting."))
	if doc.receipt_evaluation != "Accepted" and not (doc.receipt_evaluation_notes or "").strip():
		frappe.throw(_("Write the evaluation notes for a receipt {0}.").format(_(doc.receipt_evaluation)))
