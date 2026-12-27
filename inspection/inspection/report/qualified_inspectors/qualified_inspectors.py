"""Qualified inspectors list (ISO/IEC 17020 6.1): who may inspect what, until when, on a given date."""

import frappe
from frappe import _
from frappe.utils import date_diff, getdate, today

from inspection.inspection.doctype.inspector_authorization.inspector_authorization import on_leave, split_types
from inspection.inspection.doctype.inspector_competency.inspector_competency import find_competency


def execute(filters=None):
	filters = frappe._dict(filters or {})
	on_date = getdate(filters.get("date") or today())
	columns = [
		# Data, not Link: a Link lets HRMS user permissions hide other inspectors from this report
		{"fieldname": "employee", "label": _("Inspector"), "fieldtype": "Data", "width": 120},
		{"fieldname": "employee_name", "label": _("Name"), "fieldtype": "Data", "width": 160},
		{"fieldname": "inspector_category", "label": _("Category"), "fieldtype": "Link", "options": "Inspector Category", "width": 90},
		{"fieldname": "equipment_type", "label": _("Equipment Type"), "fieldtype": "Link", "options": "Equipment Type", "width": 130},
		{"fieldname": "inspection_method", "label": _("Method"), "fieldtype": "Link", "options": "Inspection Method", "width": 110},
		{"fieldname": "inspection_type", "label": _("Type"), "fieldtype": "Data", "width": 120},
		{"fieldname": "authorization", "label": _("Authorization"), "fieldtype": "Link", "options": "Inspector Authorization", "width": 140},
		{"fieldname": "valid_to", "label": _("Authorized Until"), "fieldtype": "Date", "width": 110},
		{"fieldname": "competency", "label": _("Competency"), "fieldtype": "Link", "options": "Inspector Competency", "width": 140},
		{"fieldname": "competency_expiry", "label": _("Competency Expiry"), "fieldtype": "Date", "width": 110},
		{"fieldname": "days_left", "label": _("Days Left"), "fieldtype": "Int", "width": 80},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 130},
	]
	conditions = ""
	if filters.get("equipment_type"):
		conditions += " and s.equipment_type = %(equipment_type)s"
	if not filters.get("show_expired"):
		conditions += " and a.valid_from <= %(d)s and a.valid_to >= %(d)s"
	rows = frappe.db.sql(
		f"""select a.employee, a.employee_name, a.inspector_category, a.name as authorization, a.valid_to,
			s.equipment_type, s.inspection_method, s.inspection_type, e.status as employee_status
		from `tabInspector Authorization` a
		join `tabInspector Authorization Scope` s on s.parent = a.name
		join `tabEmployee` e on e.name = a.employee
		where a.docstatus = 1 {conditions}
		order by a.employee_name, s.equipment_type""",
		{"d": on_date, "equipment_type": filters.get("equipment_type")},
		as_dict=True,
	)
	for r in rows:
		found = [
			find_competency(r.employee, r.equipment_type, r.inspection_method, t, on_date)
			for t in split_types(r.inspection_type) or [None]
		]
		# every type must still be covered; show the competency that expires first
		competency = min(found, key=lambda c: getdate(c.expiry_date)) if all(found) else None
		r.competency = competency.name if competency else None
		r.competency_expiry = competency.expiry_date if competency else None
		ends = [d for d in (r.valid_to, r.competency_expiry) if d]
		r.days_left = date_diff(min(ends), on_date) if ends else None
		if r.employee_status != "Active":
			r.status = _("Left")
		elif getdate(r.valid_to) < on_date or not competency:
			r.status = _("Expired")
		elif on_leave(r.employee, on_date):
			r.status = _("On Leave")
		elif r.days_left is not None and r.days_left <= 30:
			r.status = _("Expires Soon")
		else:
			r.status = _("Qualified")
	return columns, rows
