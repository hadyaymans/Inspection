"""Inspection Sales Analysis (BR-P8): net sales, inspection cost and profit of the submitted invoices by service,
by customer or by month, most profitable (or largest) first, with each one's share. The total is checked against
the invoices themselves. The cost is the one kept on each invoice line when it was submitted (inspection.costing)."""

import frappe
from frappe import _
from frappe.utils import flt, get_first_day, getdate, today

GROUPS = {
	"Service": ("i.item_code", "Item", _("Service")),
	"Customer": ("s.customer", "Customer", _("Customer")),
	"Month": ("date_format(s.posting_date, '%%Y-%%m')", None, _("Month")),
}


def execute(filters=None):
	filters = frappe._dict(filters or {})
	filters.company = filters.company or frappe.defaults.get_user_default("company") or frappe.db.get_single_value(
		"Global Defaults", "default_company")
	filters.from_date = filters.from_date or get_first_day(f"{getdate(today()).year}-01-01")
	filters.to_date = filters.to_date or today()
	group = filters.group_by if filters.get("group_by") in GROUPS else "Service"
	data = rows(filters, group)
	return columns(group), data, None, chart(data, group), summary(filters, data)


def columns(group):
	expression, link, label = GROUPS[group]
	first = {"fieldname": "key", "label": label, "fieldtype": "Link" if link else "Data", "width": 220}
	if link:
		first["options"] = link
	return [
		first,
		{"fieldname": "title", "label": _("Name"), "fieldtype": "Data", "width": 220},
		{"fieldname": "invoices", "label": _("Invoices"), "fieldtype": "Int", "width": 90},
		{"fieldname": "qty", "label": _("Quantity"), "fieldtype": "Float", "width": 90},
		{"fieldname": "net_amount", "label": _("Net Sales"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "share", "label": _("Share %"), "fieldtype": "Percent", "width": 80},
		{"fieldname": "cost", "label": _("Inspection Cost"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "profit", "label": _("Profit"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "margin", "label": _("Margin %"), "fieldtype": "Percent", "width": 90},
	]


def rows(filters, group):
	expression = GROUPS[group][0]
	title = {"Service": "max(i.item_name)", "Customer": "max(s.customer_name)", "Month": "''"}[group]
	order = "`key`" if group == "Month" else ("net_amount desc" if filters.get("order_by") == "Net Sales" else "profit desc")
	data = frappe.db.sql(
		f"""select {expression} as `key`, {title} as title, count(distinct s.name) as invoices, sum(i.qty) as qty,
			sum(i.base_net_amount) as net_amount, sum(i.inspection_cost) as cost,
			sum(i.base_net_amount) - sum(i.inspection_cost) as profit
		from `tabSales Invoice Item` i join `tabSales Invoice` s on s.name = i.parent
		where s.docstatus = 1 and s.company = %(company)s and s.posting_date between %(from_date)s and %(to_date)s
		group by `key` order by {order}""",
		filters, as_dict=True)
	total = sum(flt(r.net_amount) for r in data)
	for r in data:
		r.share = flt(100 * flt(r.net_amount) / total, 1) if total else 0
		r.margin = flt(100 * flt(r.profit) / flt(r.net_amount), 1) if flt(r.net_amount) else 0
	if flt(filters.get("top")) > 0 and group != "Month":
		data = data[: int(filters.top)]
	return data


def invoiced(filters):
	"""The same period straight from the invoice totals, to prove the report matches them."""
	return flt(frappe.db.sql(
		"""select coalesce(sum(base_net_total), 0) from `tabSales Invoice`
		where docstatus = 1 and company = %(company)s and posting_date between %(from_date)s and %(to_date)s""",
		filters)[0][0])


def chart(data, group):
	if not data:
		return None
	shown = data if group == "Month" else data[:10]
	return {
		"data": {"labels": [r.title or r.key for r in shown],
				 "datasets": [{"name": _("Net Sales"), "values": [flt(r.net_amount) for r in shown]},
							  {"name": _("Profit"), "values": [flt(r.profit) for r in shown]}]},
		"type": "bar" if group != "Month" else "line",
		"colors": ["#9aa5b1", "#2f6b3f"],
	}


def summary(filters, data):
	shown = sum(flt(r.net_amount) for r in data)
	total = invoiced(filters)
	cut = flt(filters.get("top")) > 0 and filters.get("group_by") != "Month"
	matches = abs(shown - total) < 0.01
	cards = [{"label": _("Net Sales (invoices)"), "value": total, "datatype": "Currency"}]
	if cut:
		cards.append({"label": _("Shown (top {0})").format(int(filters.top)), "value": shown, "datatype": "Currency"})
	else:
		cards.append({"label": _("Matches the invoices"), "value": _("Yes") if matches else _("No"), "datatype": "Data",
					  "indicator": "green" if matches else "red"})
	if not cut:
		profit = sum(flt(r.profit) for r in data)
		cards.append({"label": _("Profit"), "value": profit, "datatype": "Currency",
					  "indicator": "green" if profit >= 0 else "red"})
		cards.append({"label": _("Margin"), "value": flt(100 * profit / shown, 1) if shown else 0, "datatype": "Percent"})
	return cards
