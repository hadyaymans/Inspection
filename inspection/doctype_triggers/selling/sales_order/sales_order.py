"""Sales Orders for inspections: only with the customer's purchase order (LPO) on file."""

import frappe
from frappe import _


def validate(doc, method=None):
	if not doc.get("inspection_request"):
		return
	if not doc.po_no or not doc.po_date:
		frappe.throw(_("Enter the customer's purchase order (LPO) number and date."))


def on_submit(doc, method=None):
	if doc.get("inspection_request"):
		uploaded = frappe.db.get_value("Inspection Request", doc.inspection_request, "lpo_status")
		frappe.db.set_value(
			"Inspection Request", doc.inspection_request,
			{
				"sales_order": doc.name, "po_no": doc.po_no, "status": "Ordered",
				# set by the system: Portal when the client's upload was waiting for review, else typed by staff
				"lpo_status": "Accepted", "lpo_source": "Portal" if uploaded == "Pending Review" else "Manual",
				"lpo_return_reason": None, "lpo_confirmed_by": frappe.session.user,
				"lpo_confirmed_on": frappe.utils.now_datetime(),
			},
		)


def on_cancel(doc, method=None):
	if doc.get("inspection_request"):
		frappe.db.set_value(
			"Inspection Request", doc.inspection_request,
			{"sales_order": None, "po_no": None, "status": "Quoted", "lpo_status": "", "lpo_source": "",
			 "lpo_confirmed_by": None, "lpo_confirmed_on": None},
		)
