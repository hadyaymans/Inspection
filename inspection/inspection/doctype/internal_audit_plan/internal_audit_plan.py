"""Internal Audit Plan (ISO/IEC 17020 8.6): one plan a year. Each row is one audit: the department, the date and the
auditor. An auditor never audits their own department. Approving the plan notifies every auditor and auditee."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, today

from inspection.inspection.doctype.corrective_action.corrective_action import notify_users


def check_independence(auditor, department, auditee=None, label=""):
	"""The auditor may not audit their own department, nor be the person audited."""
	if auditee and auditor == auditee:
		frappe.throw(_("{0}The auditor cannot audit themselves.").format(label))
	own = frappe.db.get_value("Employee", auditor, "department")
	if own and own == department:
		name = frappe.db.get_value("Employee", auditor, "employee_name")
		frappe.throw(
			_("{0}{1} works in {2} and may not audit it: an auditor does not audit their own work.").format(
				label, name, department
			)
		)


class InternalAuditPlan(Document):
	def validate(self):
		self.title = _("Internal Audit Plan {0}").format(self.year)
		for row in self.items:
			if getdate(row.planned_date).year != int(self.year):
				frappe.throw(_("Row {0}: the planned date must fall in {1}.").format(row.idx, self.year))
			check_independence(row.auditor, row.department, row.auditee, _("Row {0}: ").format(row.idx))
		done = [r for r in self.items if r.status == "Done"]
		self.completed = round(100 * len(done) / len(self.items), 1) if self.items else 0

	def before_update_after_submit(self):
		self.validate()

	def on_submit(self):
		for row in self.items:
			users = [frappe.db.get_value("Employee", e, "user_id") for e in (row.auditor, row.auditee) if e]
			subject = _("Internal audit of {0} on {1} (auditor {2})").format(
				row.department, frappe.format(row.planned_date, "Date"), row.auditor_name
			)
			notify_users(users, subject, self.doctype, self.name)
			row.db_set("status", "Notified")
		self.db_set("notified_on", today())


@frappe.whitelist()
def make_audit(plan, row):
	"""Start the audit of one row of the plan, with the standard's clauses as the checklist."""
	doc = frappe.get_doc("Internal Audit Plan", plan)
	doc.check_permission("read")
	item = next((r for r in doc.items if r.name == row), None)
	if not item:
		frappe.throw(_("Row not found."))
	started = item.internal_audit or frappe.db.get_value(
		"Internal Audit", {"audit_plan": plan, "plan_item": row, "docstatus": ("<", 2)})
	if started:
		return started
	audit = frappe.get_doc({
		"doctype": "Internal Audit", "audit_plan": plan, "plan_item": row, "department": item.department,
		"audited_process": item.audited_process, "auditor": item.auditor, "auditee": item.auditee, "audit_date": item.planned_date,
		"iso_standard": doc.iso_standard,
	})
	audit.get_clauses(item.iso_clauses)
	audit.insert()
	item.db_set("internal_audit", audit.name)
	return audit.name
