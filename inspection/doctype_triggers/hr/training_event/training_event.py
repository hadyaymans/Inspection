"""Training Event (HRMS): link approved Training Requests, mark them Attended, and follow the annual plan."""

import frappe
from frappe.utils import getdate


def on_update(doc, method=None):
	for row in doc.employees:
		for name in frappe.get_all(
			"Training Request",
			{"employee": row.employee, "training_program": doc.training_program, "docstatus": 1,
			 "status": ("in", ("Approved", "Attended")), "training_event": ("in", ("", None, doc.name))},
			pluck="name",
		):
			values = {"training_event": doc.name}
			if doc.event_status == "Completed" and row.attendance == "Present":
				values["status"] = "Attended"
			frappe.db.set_value("Training Request", name, values)
	if doc.start_time:
		from inspection.inspection.doctype.training_plan.training_plan import refresh_plans

		refresh_plans(getdate(doc.start_time).year)
