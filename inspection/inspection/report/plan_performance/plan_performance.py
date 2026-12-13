"""Plan Performance (BR-P8): every activity of the approved plans, planned against achieved, with the deviation
and its reason. Activities measured from invoices or certificates are read live, so the report is never stale."""

import frappe
from frappe import _
from frappe.utils import flt, getdate

from inspection.inspection.doctype.operational_plan.operational_plan import achieved, progress_of

LEVEL = {"Annual": 0, "Quarterly": 1, "Monthly": 2, "Half-Monthly": 3, "Weekly": 3}


def execute(filters=None):
	filters = frappe._dict(filters or {})
	data = rows(filters)
	return columns(), data, None, chart(data), summary(data)


def columns():
	return [
		{"fieldname": "operational_plan", "label": _("Plan"), "fieldtype": "Link", "options": "Operational Plan", "width": 120},
		{"fieldname": "plan_title", "label": _("Period"), "fieldtype": "Data", "width": 200},
		{"fieldname": "activity_code", "label": _("Code"), "fieldtype": "Data", "width": 70},
		{"fieldname": "activity", "label": _("Activity"), "fieldtype": "Data", "width": 200},
		{"fieldname": "responsible_name", "label": _("Responsible"), "fieldtype": "Data", "width": 130},
		{"fieldname": "measure", "label": _("Measured By"), "fieldtype": "Data", "width": 120},
		{"fieldname": "target", "label": _("Target"), "fieldtype": "Float", "width": 100},
		{"fieldname": "achieved", "label": _("Achieved"), "fieldtype": "Float", "width": 100},
		{"fieldname": "progress", "label": _("Progress %"), "fieldtype": "Percent", "width": 100},
		{"fieldname": "deviation", "label": _("Deviation"), "fieldtype": "Float", "width": 100},
		{"fieldname": "deviation_reason", "label": _("Reason for Deviation"), "fieldtype": "Data", "width": 220},
	]


def rows(filters):
	conditions = {"docstatus": 1}
	for field in ("plan_type", "department", "company"):
		if filters.get(field):
			conditions[field] = filters[field]
	if filters.get("year"):
		conditions["year"] = int(filters.year)
	if filters.get("operational_plan"):
		conditions["name"] = filters.operational_plan
	plans = frappe.get_all("Operational Plan", filters=conditions, fields=["name"], order_by="from_date, name")
	out = []
	for p in plans:
		plan = frappe.get_doc("Operational Plan", p.name)
		for row in plan.activities:
			if filters.get("measure") and row.measure != filters.measure:
				continue
			value = achieved(plan, row) if row.measure != "Daily Activities" else flt(row.achieved)
			label = row.activity + (f" ({row.service})" if row.service else "")
			out.append({
				"operational_plan": plan.name, "plan_title": plan.title, "plan_type": plan.plan_type,
				"indent": LEVEL[plan.plan_type], "activity_code": row.activity_code, "activity": label,
				"responsible_name": row.responsible_name, "measure": _(row.measure), "target": row.target,
				"achieved": value, "progress": progress_of(value, row.target), "deviation": flt(value - flt(row.target), 2),
				"deviation_reason": row.deviation_reason,
			})
	return out


def chart(data):
	top = [r for r in data if r["plan_type"] == min((r["plan_type"] for r in data), key=LEVEL.get, default=None)][:12]
	if not top:
		return None
	return {
		"data": {
			"labels": [r["activity_code"] for r in top],
			"datasets": [{"name": _("Progress %"), "values": [r["progress"] for r in top]}],
		},
		"type": "bar",
		"colors": ["#2f6b3f"],
	}


def summary(data):
	if not data:
		return []
	done = [min(r["progress"], 100) for r in data]
	behind = sum(1 for r in data if r["progress"] < 100)
	return [
		{"label": _("Activities"), "value": len(data), "datatype": "Int"},
		{"label": _("Average Progress"), "value": flt(sum(done) / len(done), 1), "datatype": "Percent",
		 "indicator": "green" if sum(done) / len(done) >= 90 else "orange"},
		{"label": _("Behind Target"), "value": behind, "datatype": "Int", "indicator": "red" if behind else "green"},
	]
