"""Competency matrix: inspectors down, equipment types across. A = authorized, C = competent only, Q = qualified only."""

import frappe
from frappe import _
from frappe.utils import getdate, today

from inspection.inspection.doctype.inspector_authorization.inspector_authorization import authorized_for_equipment
from inspection.inspection.doctype.inspector_competency.inspector_competency import ANY, find_competency
from inspection.inspection.doctype.inspector_qualification.inspector_qualification import find_qualification


def execute(filters=None):
	filters = frappe._dict(filters or {})
	on_date = getdate(filters.get("date") or today())
	types = frappe.get_all("Equipment Type", pluck="name", order_by="name")
	people = frappe.get_all(
		"Employee", {"is_inspector": 1, "status": "Active"}, ["name", "employee_name", "inspector_category"],
		order_by="employee_name",
	)
	columns = [
		# Data, not Link: a Link lets HRMS user permissions hide other inspectors from this report
		{"fieldname": "employee", "label": _("Inspector"), "fieldtype": "Data", "width": 120},
		{"fieldname": "employee_name", "label": _("Name"), "fieldtype": "Data", "width": 160},
		{"fieldname": "inspector_category", "label": _("Category"), "fieldtype": "Data", "width": 90},
	]
	data = []
	used = set()
	for p in people:
		row = {"employee": p.name, "employee_name": p.employee_name, "inspector_category": p.inspector_category}
		for t in types:
			# the matrix is per equipment type: authorized or competent for any method and inspection type counts
			if authorized_for_equipment(p.name, t, on_date):
				mark = "A"
			elif find_competency(p.name, t, ANY, ANY, on_date):
				mark = "C"
			elif find_qualification(p.name, t, ANY, ANY):
				mark = "Q"
			else:
				continue
			row[frappe.scrub(t)] = mark
			used.add(t)
		data.append(row)
	columns += [{"fieldname": frappe.scrub(t), "label": t, "fieldtype": "Data", "width": 90} for t in types if t in used]
	return columns, data
