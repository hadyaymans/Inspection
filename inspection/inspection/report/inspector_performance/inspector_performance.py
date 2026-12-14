"""Inspector performance: jobs, inspections, unsafe findings, on-time final reports, turnaround."""

import frappe
from frappe import _
from frappe.utils import add_days, flt, time_diff_in_hours


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		# Data, not Link: a Link lets HRMS user permissions hide other inspectors from this report
		{"fieldname": "employee", "label": _("Inspector"), "fieldtype": "Data", "width": 130},
		{"fieldname": "employee_name", "label": _("Name"), "fieldtype": "Data", "width": 160},
		{"fieldname": "jobs", "label": _("Jobs"), "fieldtype": "Int", "width": 70},
		{"fieldname": "inspections", "label": _("Approved Inspections"), "fieldtype": "Int", "width": 110},
		{"fieldname": "unsafe", "label": _("Unsafe"), "fieldtype": "Int", "width": 70},
		{"fieldname": "overrides", "label": _("Results Changed by TM"), "fieldtype": "Int", "width": 110},
		{"fieldname": "reported", "label": _("Reported Jobs"), "fieldtype": "Int", "width": 90},
		{"fieldname": "on_time_pct", "label": _("On Time %"), "fieldtype": "Percent", "width": 90},
		{"fieldname": "avg_hours", "label": _("Avg Hours Site→Report"), "fieldtype": "Float", "width": 120},
	]
	date_filter = ""
	values = {}
	if filters.get("from_date"):
		date_filter = " and wo.scheduled_start >= %(from_date)s"
		values["from_date"] = filters.from_date
	if filters.get("to_date"):
		date_filter += " and wo.scheduled_start < %(day_after)s"  # the whole To day
		values["day_after"] = add_days(filters.to_date, 1)
	jobs = frappe.db.sql(
		f"""select i.employee, i.employee_name, wo.name, wo.status, wo.report_status, wo.completed_on, wo.reported_on
		from `tabJob Order Inspector` i join `tabInspection Work Order` wo on wo.name = i.parent
		where wo.docstatus = 1 and i.team_role = 'Lead' {date_filter}""",
		values,
		as_dict=True,
	)
	data = {}
	for job in jobs:
		row = data.setdefault(job.employee, frappe._dict(employee=job.employee, employee_name=job.employee_name,
			jobs=0, inspections=0, unsafe=0, overrides=0, reported=0, on_time=0, hours=[]))
		row.jobs += 1
		if job.status == "Reported":
			row.reported += 1
			row.on_time += job.report_status == "On Time"
			if job.completed_on and job.reported_on:
				row.hours.append(time_diff_in_hours(job.reported_on, job.completed_on))
	for rec in frappe.get_all(
		"Inspection Record", {"docstatus": 1}, ["inspector", "result", "computed_result", "work_order"]
	):
		row = data.get(rec.inspector)
		if not row:
			continue
		row.inspections += 1
		row.unsafe += rec.result == "Unsafe"
		row.overrides += rec.result != rec.computed_result
	for row in data.values():
		row.on_time_pct = flt(100.0 * row.on_time / row.reported, 1) if row.reported else None
		row.avg_hours = flt(sum(row.hours) / len(row.hours), 1) if row.hours else None
	return columns, sorted(data.values(), key=lambda r: -r.jobs)
