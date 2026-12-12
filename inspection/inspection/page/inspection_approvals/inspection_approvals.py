"""My Approvals (phase 2b): review and approve inspection records without opening them.

The page shows what the current user can act on now, with the summary a reviewer needs (failed checks,
out-of-limit measurements, a changed result). Actions go through the normal workflow, so the rule that the
inspector, the reviewer and the approver are three different people still holds.
"""

import frappe
from frappe import _
from frappe.model.workflow import apply_workflow, get_transitions

from inspection.inspection.doctype.inspection_record.inspection_record import FAILING

# Other app documents that wait for someone's sign-off; listed with a link to the form.
OTHER_DOCTYPES = (
	"Inspection Request",
	"Inspection Change Request",
	"Inspection Checklist Template",
	"Inspection Procedure",
	"Inspector Authorization",
)
START_STATES = ("Draft", "", None)


def _actions(doc):
	return [t.action for t in get_transitions(doc)]


@frappe.whitelist()
def get_pending():
	records = []
	for name in frappe.get_all(
		"Inspection Record",
		{"docstatus": 0, "workflow_state": ("in", ("Inspected", "Reviewed"))},
		pluck="name",
		order_by="modified",
	):
		doc = frappe.get_doc("Inspection Record", name)
		actions = _actions(doc)
		if not actions or frappe.db.get_value("Employee", doc.inspector, "user_id") == frappe.session.user:
			continue
		bad = [
			{
				"item_text": row.item_text,
				"result": row.result,
				"measured_value": row.measured_value,
				"unit": row.unit,
				"limits": [row.min_value, row.max_value],
				"out_of_limits": row.out_of_limits,
				"remarks": row.remarks,
				"photo": row.photo,
			}
			for row in doc.items
			if row.out_of_limits or row.result in FAILING
		]
		records.append(
			{
				"name": doc.name,
				"workflow_state": doc.workflow_state,
				"customer": frappe.db.get_value("Customer", doc.customer, "customer_name") or doc.customer,
				"client_equipment": doc.client_equipment,
				"equipment_type": doc.equipment_type,
				"serial_no": doc.serial_no,
				"inspection_type": doc.inspection_type,
				"inspection_date": doc.inspection_date,
				"inspector": frappe.db.get_value("Employee", doc.inspector, "employee_name"),
				"work_order": doc.work_order,
				"computed_result": doc.computed_result,
				"result": doc.result,
				"override_reason": doc.override_reason,
				"certificate_period": doc.certificate_period,
				"findings": doc.findings,
				"checks": len(doc.items),
				"failing": bad,
				"actions": actions,
			}
		)

	others = []
	for doctype in OTHER_DOCTYPES:
		if not frappe.has_permission(doctype, "read"):
			continue
		for row in frappe.get_all(
			doctype, {"docstatus": ("<", 2), "workflow_state": ("not in", START_STATES)},
			["name", "workflow_state", "docstatus"], order_by="modified", limit=100,
		):
			if row.docstatus == 1 and doctype != "Inspection Request":
				continue
			actions = [a for a in _actions(frappe.get_doc(doctype, row.name)) if a not in ("Cancel", "Withdraw")]
			if actions:
				others.append({"doctype": doctype, "name": row.name, "workflow_state": row.workflow_state,
							   "actions": actions})
	return {"records": records, "others": others}


@frappe.whitelist()
def act(name, action):
	if action not in _actions(frappe.get_doc("Inspection Record", name)):
		frappe.throw(_("You cannot do {0} on {1} now.").format(_(action), name))
	doc = apply_workflow(frappe.get_doc("Inspection Record", name), action)
	return {"name": doc.name, "workflow_state": doc.workflow_state, "certificate": doc.get("certificate")}
