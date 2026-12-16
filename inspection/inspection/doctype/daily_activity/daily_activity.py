"""Daily Activity (BR-P8): what an employee did on one day, row by row, against the activities of the approved
plans that cover that day (or as unplanned work). The employee sends it for approval; the manager they report
to, or the General Manager, approves it, and its quantities then count in every plan up to the annual one."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate, today

from inspection.inspection.doctype.corrective_action.corrective_action import notify_users
from inspection.inspection.doctype.operational_plan.operational_plan import refresh_plan

ON_BEHALF = {"HR Manager", "HR User", "System Manager"}


def approver_of(employee):
	"""The user who approves an employee's day: the manager they report to, else nobody (the General Manager)."""
	manager = frappe.db.get_value("Employee", employee, "reports_to")
	return frappe.db.get_value("Employee", manager, "user_id") if manager else None


class DailyActivity(Document):
	def before_validate(self):
		if not self.employee:
			self.employee = frappe.db.get_value("Employee", {"user_id": frappe.session.user, "status": "Active"})

	def validate(self):
		if not self.employee:
			frappe.throw(_("Your user is not linked to an employee, so there is no one to log the day for."))
		own = frappe.db.get_value("Employee", self.employee, "user_id")
		if (self.is_new() and own != frappe.session.user and frappe.session.user != "Administrator"
				and not ON_BEHALF & set(frappe.get_roles())):
			frappe.throw(_("Log your own day: {0} logs theirs.").format(self.employee_name or self.employee))
		if getdate(self.activity_date) > getdate(today()):
			frappe.throw(_("A day cannot be logged before it happens."))
		same = frappe.db.get_value("Daily Activity", {"employee": self.employee, "activity_date": self.activity_date,
													  "docstatus": ("<", 2), "name": ("!=", self.name)})
		if same:
			frappe.throw(_("{0} is already logged in {1}: add the rows there.").format(
				frappe.format(self.activity_date, "Date"), same))
		self.approver = approver_of(self.employee)
		for row in self.entries:
			self.check_entry(row)
		self.total_hours = sum(flt(row.hours) for row in self.entries)
		self.total_quantity = sum(flt(row.quantity) for row in self.entries)

	def check_entry(self, row):
		if flt(row.quantity) < 0:
			frappe.throw(_("Row {0}: the quantity cannot be negative.").format(row.idx))
		if not row.operational_plan:
			row.activity_code = None
			if not row.activity:
				frappe.throw(_("Row {0}: describe the unplanned work.").format(row.idx))
			return
		plan = frappe.db.get_value("Operational Plan", row.operational_plan,
								   ["docstatus", "from_date", "to_date", "title"], as_dict=True)
		if plan.docstatus != 1:
			frappe.throw(_("Row {0}: {1} is not an approved plan.").format(row.idx, row.operational_plan))
		if not (getdate(plan.from_date) <= getdate(self.activity_date) <= getdate(plan.to_date)):
			frappe.throw(_("Row {0}: {1} ({2}) does not cover {3}.").format(
				row.idx, row.operational_plan, plan.title, frappe.format(self.activity_date, "Date")))
		planned = frappe.db.get_value("Operational Plan Activity",
									  {"parent": row.operational_plan, "activity_code": row.activity_code},
									  ["activity", "measure"], as_dict=True)
		if not planned:
			frappe.throw(_("Row {0}: choose one of the activities of {1}.").format(row.idx, row.operational_plan))
		if planned.measure != "Daily Activities":
			frappe.throw(_("Row {0}: {1} is measured from the {2} by itself, not from daily logs.").format(
				row.idx, planned.activity, _(planned.measure).lower()))
		row.activity = row.activity or planned.activity

	def on_update(self):
		if self.workflow_state == "Pending Approval" and self.has_value_changed("workflow_state"):
			users = [self.approver] if self.approver else frappe.get_all(
				"Has Role", {"role": "General Manager", "parenttype": "User"}, pluck="parent")
			notify_users(users, _("Daily activity of {0} for {1} awaits your approval").format(
				self.employee_name, frappe.format(self.activity_date, "Date")), self.doctype, self.name)

	def before_submit(self):
		user, roles = frappe.session.user, set(frappe.get_roles())
		if user == frappe.db.get_value("Employee", self.employee, "user_id"):
			frappe.throw(_("You cannot approve your own daily activity."))
		if self.approver and user != self.approver and not {"General Manager", "System Manager"} & roles:
			frappe.throw(_("{0} reports to {1}: only they or the General Manager approve the day.").format(
				self.employee_name, frappe.utils.get_fullname(self.approver)))
		self.approved_by = user

	def on_submit(self):
		self.refresh_plans()

	def on_cancel(self):
		self.refresh_plans()

	def refresh_plans(self):
		for plan in {row.operational_plan for row in self.entries if row.operational_plan}:
			refresh_plan(plan)


@frappe.whitelist()
def plan_activities(plan):
	"""The activities of a plan that daily logs count towards: (code, activity) pairs for the form."""
	frappe.get_doc("Operational Plan", plan).check_permission("read")
	return frappe.get_all("Operational Plan Activity", filters={"parent": plan, "measure": "Daily Activities"},
						  fields=["activity_code", "activity"], order_by="idx")


def covering_plans(doctype, txt, searchfield, start, page_len, filters):
	"""Approved plans that cover the day, the shortest period first."""
	day = filters.get("activity_date") or today()
	return frappe.db.sql(
		"""select name, title from `tabOperational Plan`
		where docstatus = 1 and %(day)s between from_date and to_date and (name like %(txt)s or title like %(txt)s)
		order by datediff(to_date, from_date), name limit %(start)s, %(page_len)s""",
		{"day": day, "txt": f"%{txt}%", "start": start, "page_len": page_len})


covering_plans = frappe.whitelist()(frappe.validate_and_sanitize_search_inputs(covering_plans))
