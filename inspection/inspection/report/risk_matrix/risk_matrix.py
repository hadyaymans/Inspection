"""Risk matrix 3 x 3: how many open risks (or opportunities) sit in each likelihood / impact cell, and which."""

import frappe
from frappe import _
from frappe.utils import cint

LIKELIHOOD = {1: _("Unlikely"), 2: _("Possible"), 3: _("Likely")}
IMPACT = {3: _("Major"), 2: _("Moderate"), 1: _("Minor")}


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [{"fieldname": "impact", "label": _("Impact / Likelihood"), "fieldtype": "Data", "width": 160}]
	for n, label in LIKELIHOOD.items():
		columns.append({"fieldname": f"l{n}", "label": f"{n} {label}", "fieldtype": "Data", "width": 260})
	conditions = {"status": ("!=", "Closed") if not filters.get("include_closed") else ("is", "set")}
	for key in ("register_type", "category", "department"):
		if filters.get(key):
			conditions[key] = filters[key]
	risks = frappe.get_all("Risk", filters=conditions, fields=["name", "title", "likelihood", "impact", "level"])
	data = []
	for i, label in IMPACT.items():
		row = {"impact": f"{i} {label}"}
		for n in LIKELIHOOD:
			cell = [r for r in risks if cint(r.likelihood) == n and cint(r.impact) == i]
			row[f"l{n}"] = f"{len(cell)}: " + ", ".join(r.name for r in cell) if cell else ""
			row[f"score_{n}"] = n * i
		data.append(row)
	chart = {
		"data": {"labels": [_("Low"), _("Medium"), _("High")],
				 "datasets": [{"name": _("Open"), "values": [sum(1 for r in risks if r.level == lv) for lv in ("Low", "Medium", "High")]}]},
		"type": "bar", "colors": ["#e24c4c"],
	}
	return columns, data, None, chart
