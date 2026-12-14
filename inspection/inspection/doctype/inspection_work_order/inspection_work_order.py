"""Job order: who inspects what, when, with which test equipment. Scheduled by the Technical Manager.

Submit = scheduled. Refused when an inspector is not authorized, already booked, has a declared
conflict with the customer, or repaired, maintained or sold the equipment (type C); or when a test instrument
is out of service, out of calibration, or restricted to authorized users none of the inspectors is.
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, get_datetime, getdate, now_datetime, today

from inspection.inspection.doctype.inspection_checklist_template.inspection_checklist_template import (
	get_current_template,
	template_method,
)
from inspection.inspection.doctype.inspector_authorization.inspector_authorization import (
	is_authorized,
	on_leave,
	suggest_replacements,
)
from inspection.inspection.doctype.inspector_conflict_of_interest.inspector_conflict_of_interest import (
	has_conflict,
)
from inspection.inspection.doctype.access_authorization.access_authorization import is_authorized_for_asset
from inspection.working_hours import add_working_hours

ACTIVE = ("Scheduled", "In Progress", "Completed")


class InspectionWorkOrder(Document):
	def validate(self):
		self.validate_request()
		self.validate_schedule()
		self.set_lead_inspector()
		self.set_templates()
		if self.docstatus == 0:
			self.status = "Draft"

	def before_submit(self):
		lead_days = frappe.get_cached_doc("Inspection Settings").min_scheduling_lead_days or 0
		if getdate(self.scheduled_start) < getdate(add_days(today(), lead_days)):
			frappe.throw(_("Jobs are scheduled at least {0} day(s) ahead.").format(lead_days))
		self.validate_inspectors()
		self.validate_test_equipment()
		self.status = "Scheduled"

	def on_submit(self):
		from inspection.inspection.doctype.inspection_request.inspection_request import set_status

		set_status(self.inspection_request, "Scheduled")

	def before_cancel(self):
		if self.status not in ("Scheduled",):
			frappe.throw(_("Only a job that has not started can be cancelled."))

	def on_cancel(self):
		self.db_set("status", "Cancelled")

	# ---------------------------------------------------------------- checks
	def validate_request(self):
		request = frappe.db.get_value(
			"Inspection Request", self.inspection_request, ["customer", "docstatus", "sales_order"], as_dict=True
		)
		if not request or request.docstatus != 1:
			frappe.throw(_("The service order (Inspection Request) must be approved first."))
		if not request.sales_order:
			frappe.throw(_("Schedule the job after the customer's purchase order is recorded as a Sales Order."))
		self.customer = request.customer
		for row in self.equipment:
			owner = frappe.db.get_value("Client Equipment", row.client_equipment, "customer")
			if owner != self.customer:
				frappe.throw(_("Row {0}: {1} belongs to another customer.").format(row.idx, row.client_equipment))

	def validate_schedule(self):
		if get_datetime(self.scheduled_end) <= get_datetime(self.scheduled_start):
			frappe.throw(_("Scheduled end must be after scheduled start."))

	def set_lead_inspector(self):
		leads = [row for row in self.inspectors if row.team_role == "Lead"]
		if len(leads) != 1:
			frappe.throw(_("Name exactly one lead inspector."))
		employees = [row.employee for row in self.inspectors]
		if len(set(employees)) != len(employees):
			frappe.throw(_("An inspector is listed twice."))
		self.lead_inspector = leads[0].employee
		self.lead_inspector_name = frappe.db.get_value("Employee", self.lead_inspector, "employee_name")

	def set_templates(self):
		for row in self.equipment:
			row.equipment_type = frappe.db.get_value("Client Equipment", row.client_equipment, "equipment_type")
			row.checklist_template = get_current_template(row.equipment_type, row.inspection_method)
			if not row.checklist_template:
				frappe.throw(
					_("Row {0}: no approved checklist template for {1}.").format(row.idx, row.equipment_type)
				)
			row.inspection_method = row.inspection_method or template_method(row.checklist_template)

	def validate_inspectors(self):
		on_date = getdate(self.scheduled_start)
		for inspector in self.inspectors:
			label = inspector.employee_name or inspector.employee
			emp = frappe.db.get_value("Employee", inspector.employee, ["status", "relieving_date"], as_dict=True)
			if emp.status != "Active" or (emp.relieving_date and getdate(emp.relieving_date) <= getdate(self.scheduled_end)):
				frappe.throw(_("{0} is no longer active (left or relieved) on the job dates.").format(label))
			leave = on_leave(inspector.employee, self.scheduled_start, self.scheduled_end)
			if leave:
				frappe.throw(_("{0} is on approved leave ({1}) during this job.").format(label, leave))
			conflict = has_conflict(inspector.employee, self.customer, on_date)
			if conflict:
				others = suggest_replacements(self.customer, on_date, {r.equipment_type for r in self.equipment},
											  exclude=[i.employee for i in self.inspectors])
				hint = (_(" Available instead: {0}.").format(", ".join(others)) if others
						else _(" No other authorized inspector is free that day."))
				frappe.throw(_("{0} has a declared relationship with this customer ({1}) and may not inspect for them.").format(
					label, conflict) + hint)
			for row in self.equipment:
				if not is_authorized(
					inspector.employee, row.equipment_type, row.inspection_method, row.inspection_type, on_date
				):
					frappe.throw(
						_("{0} is not authorized for {1} / {2} on {3}.").format(
							label, row.equipment_type, row.inspection_type, on_date
						)
					)
			for row in self.equipment:
				worked = worked_on(inspector.employee, row.client_equipment)
				if worked:
					frappe.throw(
						_("{0} did {1} work on {2} on {3}. Whoever repaired, maintained or sold a client's equipment "
						  "may not inspect it (independence, type C).").format(
							label, _(worked.work_kind).lower(), row.client_equipment, worked.work_date
						)
					)
			clash = booked_elsewhere(inspector.employee, self.scheduled_start, self.scheduled_end, self.name)
			if clash:
				frappe.throw(_("{0} is already booked on job order {1} at that time.").format(label, clash))

	def validate_test_equipment(self):
		job_end = getdate(self.scheduled_end)
		for row in self.test_equipment:
			asset = frappe.db.get_value(
				"Asset",
				row.asset,
				["asset_name", "service_status", "requires_calibration", "calibration_expiry", "docstatus",
				 "restricted_use"],
				as_dict=True,
			)
			if asset.restricted_use and not any(
				is_authorized_for_asset(i.employee, row.asset, self.scheduled_start) for i in self.inspectors
			):
				frappe.throw(
					_("{0} is for authorized users only, and no inspector on this job holds an Access "
					  "Authorization for it.").format(asset.asset_name)
				)
			if asset.service_status == "Out of Service":
				frappe.throw(_("{0} is out of service.").format(asset.asset_name))
			if asset.requires_calibration and (
				not asset.calibration_expiry or getdate(asset.calibration_expiry) < job_end
			):
				frappe.throw(
					_("{0}: calibration expires {1}, before the job ends.").format(
						asset.asset_name, asset.calibration_expiry or _("(not set)")
					)
				)
			row.calibration_expiry = asset.calibration_expiry
		self.validate_required_equipment()

	def validate_required_equipment(self):
		"""Each instrument category a row's method requires must be on the job."""
		attached = {frappe.db.get_value("Asset", row.asset, "asset_category") for row in self.test_equipment}
		for method in sorted({row.inspection_method for row in self.equipment if row.inspection_method}):
			required = frappe.get_all(
				"Inspection Method Asset Category", {"parent": method, "parenttype": "Inspection Method"},
				pluck="asset_category", order_by="idx",
			)
			missing = [category for category in required if category not in attached]
			if missing:
				frappe.throw(
					_("Inspection Method {0} needs test equipment of: {1}.").format(method, ", ".join(missing))
				)

	# ---------------------------------------------------------------- field work
	def check_team_member(self):
		if "Technical Manager" in frappe.get_roles() or frappe.session.user == "Administrator":
			return
		users = {row.user_id for row in self.inspectors}
		if frappe.session.user not in users:
			frappe.throw(_("Only the inspectors on this job can record the site work."), frappe.PermissionError)

	@frappe.whitelist()
	def start_job(self):
		self.check_team_member()
		if self.docstatus != 1 or self.status != "Scheduled":
			frappe.throw(_("Only a scheduled job can be started."))
		self.db_set({"status": "In Progress", "started_on": now_datetime()})

	@frappe.whitelist()
	def complete_job(self, site_conditions=None, preliminary_findings=None):
		"""The inspector closes the site visit; the final-report clock starts here."""
		self.check_team_member()
		if self.status != "In Progress":
			frappe.throw(_("Start the job before completing it."))
		if not (preliminary_findings or self.preliminary_findings):
			frappe.throw(_("Write the preliminary site findings before leaving the site."))
		completed = now_datetime()
		hours = frappe.get_cached_doc("Inspection Settings").report_sla_hours or 48
		self.db_set(
			{
				"status": "Completed",
				"completed_on": completed,
				"report_due_by": add_working_hours(completed, hours),
				"site_conditions": site_conditions or self.site_conditions,
				"preliminary_findings": preliminary_findings or self.preliminary_findings,
			}
		)

	@frappe.whitelist()
	def make_inspection_record(self, row_name):
		"""The checklist for one piece of equipment, pre-filled from its approved template."""
		self.check_team_member()
		if self.status not in ("In Progress", "Completed"):
			frappe.throw(_("Start the job before recording inspections."))
		row = next((r for r in self.equipment if r.name == row_name), None)
		if not row:
			frappe.throw(_("Equipment row not found."))
		if row.inspection_record and frappe.db.get_value("Inspection Record", row.inspection_record, "docstatus") != 2:
			return row.inspection_record
		inspector = frappe.db.get_value("Employee", {"user_id": frappe.session.user}, "name") or self.lead_inspector
		record = frappe.get_doc(
			{
				"doctype": "Inspection Record",
				"work_order": self.name,
				"client_equipment": row.client_equipment,
				"inspector": inspector,
				"inspection_date": today(),
			}
		)
		record.insert()
		return record.name

	def update_reported(self):
		"""Called when an inspection record is approved: the job is reported once every row is."""
		self.reload()
		records = [row.inspection_record for row in self.equipment]
		if not all(records) or any(
			frappe.db.get_value("Inspection Record", r, "docstatus") != 1 for r in records
		):
			return
		reported = now_datetime()
		late = self.report_due_by and reported > get_datetime(self.report_due_by)
		self.db_set({"status": "Reported", "reported_on": reported, "report_status": "Late" if late else "On Time"})
		others = frappe.get_all(
			"Inspection Work Order",
			{"inspection_request": self.inspection_request, "docstatus": 1, "status": ("!=", "Reported")},
		)
		if not others:
			from inspection.inspection.doctype.inspection_request.inspection_request import set_status

			set_status(self.inspection_request, "Certified")


# A user whose only inspection role is Inspector sees the jobs, and their records, that they are on.
SEES_ALL_JOBS = {
	"System Manager", "Technical Manager", "General Manager", "Senior Inspection Engineer", "Quality Manager",
	"Internal Auditor", "Sales User", "Sales Manager", "Accounts User", "Accounts Manager",
}


def own_jobs_only(user):
	roles = set(frappe.get_roles(user))
	return "Inspector" in roles and not roles & SEES_ALL_JOBS


def own_jobs_sql(user):
	return (
		"select parent from `tabJob Order Inspector` where parenttype = 'Inspection Work Order' "
		f"and user_id = {frappe.db.escape(user)}"
	)


def is_on_job(user, job):
	return bool(frappe.db.exists(
		"Job Order Inspector", {"parent": job, "parenttype": "Inspection Work Order", "user_id": user}
	))


def get_permission_query_conditions(user=None, doctype=None):
	user = user or frappe.session.user
	if own_jobs_only(user):
		return f"`tabInspection Work Order`.name in ({own_jobs_sql(user)})"


def has_permission(doc, ptype=None, user=None, debug=False):
	user = user or frappe.session.user
	return not own_jobs_only(user) or doc.is_new() or is_on_job(user, doc.name)


def worked_on(employee, client_equipment):
	"""The employee's repair, maintenance or sale of this client equipment (type C independence), or None."""
	rows = frappe.get_all(
		"Client Equipment Work Record",
		filters={"parent": client_equipment, "parenttype": "Client Equipment", "employee": employee},
		fields=["work_kind", "work_date"],
		order_by="work_date desc",
		limit=1,
	)
	return rows[0] if rows else None


def booked_elsewhere(employee, start, end, exclude=None):
	"""A scheduled or running job order of this inspector that overlaps [start, end)."""
	rows = frappe.db.sql(
		"""select wo.name from `tabInspection Work Order` wo
		join `tabJob Order Inspector` i on i.parent = wo.name and i.parenttype = 'Inspection Work Order'
		where i.employee = %(employee)s and wo.docstatus = 1 and wo.status in %(active)s
			and wo.name != %(exclude)s
			and wo.scheduled_start < %(end)s and wo.scheduled_end > %(start)s
		limit 1""",
		{"employee": employee, "start": start, "end": end, "exclude": exclude or "", "active": ACTIVE},
	)
	return rows[0][0] if rows else None


def flag_late_reports():
	"""Hourly: completed jobs past their report deadline are marked late and the Technical Manager is told."""
	for job in frappe.get_all(
		"Inspection Work Order",
		{"docstatus": 1, "status": "Completed", "report_status": ("in", ("", None)),
		 "report_due_by": ("<", now_datetime())},
		["name", "customer"],
	):
		frappe.db.set_value("Inspection Work Order", job.name, "report_status", "Late")
		for user in _users_with_role("Technical Manager"):
			frappe.get_doc(
				{
					"doctype": "Notification Log",
					"for_user": user,
					"type": "Alert",
					"document_type": "Inspection Work Order",
					"document_name": job.name,
					"subject": _("Final report overdue for job order {0} ({1})").format(job.name, job.customer),
				}
			).insert(ignore_permissions=True)


def _users_with_role(role):
	return frappe.get_all(
		"Has Role",
		{"role": role, "parenttype": "User", "parent": ("not in", ("Administrator", "Guest"))},
		pluck="parent",
		distinct=True,
	)


@frappe.whitelist()
def get_events(start, end, filters=None):
	"""Calendar: one event per job order, titled with the lead inspector."""
	from frappe.desk.calendar import get_event_conditions

	conditions = get_event_conditions("Inspection Work Order", filters)
	return frappe.db.sql(
		f"""select name, scheduled_start, scheduled_end, lead_inspector_name, customer, status, docstatus
		from `tabInspection Work Order`
		where scheduled_start <= %(end)s and scheduled_end >= %(start)s and docstatus < 2 {conditions}""",
		{"start": start, "end": end},
		as_dict=True,
	)
