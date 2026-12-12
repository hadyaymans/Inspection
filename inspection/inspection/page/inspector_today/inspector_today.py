"""Inspector Today (phase 2b): the inspector's jobs and checklists on one mobile-friendly page.

Every action goes through the same Job Order / Inspection Record methods and workflow as the full forms,
so every phase 2 rule still applies. Inspectors see only their own jobs and never prices.
"""

import json

import frappe
from frappe.model.workflow import apply_workflow
from frappe.utils import add_days, getdate, today

OPEN = ("Scheduled", "In Progress", "Completed")
EDITABLE = ("result", "measured_value", "text_value", "photo", "remarks")


def _sees_all():
	return bool({"Technical Manager", "System Manager"} & set(frappe.get_roles()))


@frappe.whitelist()
def get_jobs(day=None):
	"""Open jobs up to `day` (late ones included) and the next week's, for the current inspector."""
	day = getdate(day or today())
	employee = frappe.db.get_value("Employee", {"user_id": frappe.session.user}, "name")
	if not employee and not _sees_all():
		return {"employee": None, "jobs": []}
	filters = {"docstatus": 1, "status": ("in", OPEN), "scheduled_start": ("<", add_days(day, 8))}
	if employee and not _sees_all():
		filters["name"] = ("in", frappe.get_all(
			"Job Order Inspector", {"employee": employee, "parenttype": "Inspection Work Order"}, pluck="parent"
		) or [""])
	jobs = frappe.get_all(
		"Inspection Work Order", filters,
		["name", "customer", "site_address", "status", "scheduled_start", "scheduled_end",
		 "lead_inspector_name", "preliminary_findings", "site_conditions"],
		order_by="scheduled_start",
	)
	for job in jobs:
		job.customer_name = frappe.db.get_value("Customer", job.customer, "customer_name")
		job.site = frappe.db.get_value("Address", job.site_address, ["address_title", "address_line1", "city"],
									   as_dict=True) if job.site_address else None
		job.is_today = getdate(job.scheduled_start) <= day
		job.equipment = frappe.get_all(
			"Job Order Equipment", {"parent": job.name, "parenttype": "Inspection Work Order"},
			["name", "client_equipment", "equipment_type", "serial_no", "inspection_type", "inspection_record"],
			order_by="idx",
		)
		for row in job.equipment:
			row.record = frappe.db.get_value(
				"Inspection Record", row.inspection_record, ["name", "workflow_state", "result", "docstatus"],
				as_dict=True,
			) if row.inspection_record else None
	return {"employee": employee, "jobs": jobs}


def _job(name):
	job = frappe.get_doc("Inspection Work Order", name)
	job.check_permission("read")
	return job


@frappe.whitelist()
def start_job(job):
	_job(job).start_job()


@frappe.whitelist()
def complete_job(job, site_conditions=None, preliminary_findings=None):
	_job(job).complete_job(site_conditions, preliminary_findings)


@frappe.whitelist()
def open_record(job, row_name):
	"""The checklist for one machine: created from its approved template the first time."""
	return _job(job).make_inspection_record(row_name)


@frappe.whitelist()
def get_record(name):
	record = frappe.get_doc("Inspection Record", name)
	record.check_permission("read")
	return {
		"name": record.name,
		"client_equipment": record.client_equipment,
		"equipment_type": record.equipment_type,
		"serial_no": record.serial_no,
		"workflow_state": record.workflow_state,
		"docstatus": record.docstatus,
		"computed_result": record.computed_result,
		"result": record.result,
		"findings": record.findings,
		"editable": record.docstatus == 0 and record.workflow_state in (None, "", "Draft")
		and frappe.has_permission("Inspection Record", "write", record),
		"items": [
			{f: row.get(f) for f in ("name", "section", "item_text", "result_type", "result", "measured_value",
									 "unit", "min_value", "max_value", "out_of_limits", "text_value",
									 "is_mandatory", "requires_photo", "photo", "remarks")}
			for row in record.items
		],
	}


@frappe.whitelist()
def save_record(name, items, findings=None):
	"""Save what the inspector entered; the result (Safe/Unsafe) is worked out by the record itself."""
	items = json.loads(items) if isinstance(items, str) else items
	record = frappe.get_doc("Inspection Record", name)
	by_name = {row.name: row for row in record.items}
	for entry in items:
		row = by_name.get(entry.get("name"))
		if not row:
			continue
		for field in EDITABLE:
			if field in entry:
				value = entry[field]
				if field == "measured_value":
					value = None if value in ("", None) else float(value)
				row.set(field, value)
	if findings is not None:
		record.findings = findings
	record.save()
	return get_record(name)


@frappe.whitelist()
def send_for_review(name, items=None, findings=None):
	if items is not None:
		save_record(name, items, findings)
	apply_workflow(frappe.get_doc("Inspection Record", name), "Send for Review")
	return get_record(name)
