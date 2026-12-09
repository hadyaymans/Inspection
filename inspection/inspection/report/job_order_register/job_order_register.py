"""Job order register. The Technical Manager sees no prices; Sales, Accounts and the GM see the amounts."""

import frappe
from frappe import _

PRICE_ROLES = {"Sales User", "Sales Manager", "Accounts User", "Accounts Manager", "General Manager", "System Manager"}


def execute(filters=None):
	filters = frappe._dict(filters or {})
	show_prices = bool(PRICE_ROLES & set(frappe.get_roles()))
	columns = [
		{"fieldname": "name", "label": _("Job Order"), "fieldtype": "Link", "options": "Inspection Work Order", "width": 140},
		{"fieldname": "customer", "label": _("Customer"), "fieldtype": "Link", "options": "Customer", "width": 160},
		{"fieldname": "scheduled_start", "label": _("Scheduled"), "fieldtype": "Datetime", "width": 150},
		{"fieldname": "lead_inspector_name", "label": _("Lead Inspector"), "fieldtype": "Data", "width": 140},
		{"fieldname": "equipment_count", "label": _("Equipment"), "fieldtype": "Int", "width": 90},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 100},
		{"fieldname": "report_due_by", "label": _("Report Due"), "fieldtype": "Datetime", "width": 150},
		{"fieldname": "report_status", "label": _("Report"), "fieldtype": "Data", "width": 80},
		{"fieldname": "sales_order", "label": _("Sales Order"), "fieldtype": "Link", "options": "Sales Order", "width": 130},
	]
	if show_prices:
		columns += [
			{"fieldname": "net_total", "label": _("Net Amount"), "fieldtype": "Currency", "width": 120},
			{"fieldname": "grand_total", "label": _("Amount incl. VAT"), "fieldtype": "Currency", "width": 130},
		]
	conditions = {"docstatus": ("<", 2)}
	for key in ("customer", "lead_inspector", "status"):
		if filters.get(key):
			conditions[key] = filters[key]
	if filters.get("from_date"):
		conditions["scheduled_start"] = (">=", filters.from_date)
	rows = frappe.get_list(
		"Inspection Work Order",
		conditions,
		["name", "customer", "scheduled_start", "lead_inspector_name", "status", "report_due_by", "report_status",
		 "sales_order"],
		order_by="scheduled_start desc",
	)
	for row in rows:
		row.equipment_count = frappe.db.count("Job Order Equipment", {"parent": row.name})
		if show_prices and row.sales_order:
			row.net_total, row.grand_total = frappe.db.get_value(
				"Sales Order", row.sales_order, ["net_total", "grand_total"]
			)
	return columns, rows
