"""Hooks on ERPNext's Supplier: approval comes only from a submitted Supplier Evaluation."""

import frappe
from frappe import _
from frappe.utils import today

APPROVED = ("Approved", "Conditional")


def is_approved(supplier):
	return frappe.db.get_value("Supplier", supplier, "approval_status") in APPROVED


def evaluation_reminders():
	"""Daily: tell the Quality Manager about approved suppliers whose annual evaluation is overdue."""
	from inspection.inspection.doctype.inspection_work_order.inspection_work_order import _users_with_role

	overdue = frappe.get_all(
		"Supplier",
		filters={"approval_status": ("in", APPROVED), "next_evaluation_date": ("<", today()), "disabled": 0},
		fields=["name", "supplier_name", "next_evaluation_date"],
	)
	for supplier in overdue:
		subject = _("Annual evaluation overdue for supplier {0} (due {1})").format(
			supplier.supplier_name, supplier.next_evaluation_date
		)
		for user in _users_with_role("Quality Manager"):
			if not frappe.db.exists("Notification Log", {"for_user": user, "subject": subject}):
				frappe.get_doc(
					{"doctype": "Notification Log", "for_user": user, "type": "Alert", "document_type": "Supplier",
					 "document_name": supplier.name, "subject": subject}
				).insert(ignore_permissions=True)
