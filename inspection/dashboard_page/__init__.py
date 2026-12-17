"""Data of the Desk page `inspection-dashboard`: KPI tiles, charts, pipeline, activity and to-do lists by role.

`get_dashboard` returns only the sections the current user's roles call for. A tile carries the list it opens
(doctype + filters) and every chart point carries its own, so each number leads to the documents behind it.
It is drawn by the Desk page `inspection-dashboard` (inspection/page/inspection_dashboard). This module also
installs the banner block that opens the page from the Inspection workspace.
"""

import os

import frappe
from frappe import _
from frappe.utils import add_days, add_months, flt, get_first_day, get_last_day, getdate, now_datetime, today

ALL = {"System Manager", "Administrator"}

# section key -> roles that see it
SECTIONS = {
	"management": {"General Manager"},
	"sales": {"Sales User", "Sales Manager"},
	"technical": {"Technical Manager"},
	"inspector": {"Inspector", "Senior Inspection Engineer"},
	"accounts": {"Accounts User", "Accounts Manager"},
	"quality": {"Quality Manager"},
	"purchasing": {"Purchase User", "Purchase Manager"},
}
# roles that get the Inspection workspace as their first page
HOME_ROLES = set().union(*SECTIONS.values()) | {"Admin Officer", "Internal Auditor"}

# Only inspection documents are counted: the app runs on the company's live site, beside its other business.
# Quotations, sales orders and invoices are inspection ones when they come from an Inspection Request.
INSP = {"inspection_request": ("is", "set")}
INSP_ROUTE = {"inspection_request": ["is", "set"]}


def inspection_payments():
	"""Received payments that settle at least one inspection invoice."""
	return frappe.db.sql_list(
		"""select distinct per.parent from `tabPayment Entry Reference` per
		join `tabSales Invoice` si on si.name = per.reference_name
		where per.reference_doctype = 'Sales Invoice' and per.docstatus = 1 and ifnull(si.inspection_request, '') != ''"""
	) or [""]


PERIODS = {"month": _("This month"), "quarter": _("This quarter"), "year": _("This year"), "30": _("Last 30 days")}

COLORS = {"blue": "#2a78d6", "green": "#0ca30c", "orange": "#eb6834", "red": "#d03b3b", "purple": "#4a3aa7",
		  "teal": "#1baf7a", "yellow": "#fab219", "gray": "#8a8a85"}


# ------------------------------------------------------------------ entry point
@frappe.whitelist()
def get_dashboard(period="month"):
	period = period if period in PERIODS else "month"
	start, end, prev_start = _period(period)
	roles = set(frappe.get_roles())
	everything = bool(ALL & roles)
	ctx = frappe._dict(start=start, end=end, prev_start=prev_start, roles=roles, today=getdate(today()),
					   currency=_currency())
	sections = [_todo(ctx)]
	for key, wanted in SECTIONS.items():
		if everything or wanted & roles:
			section = globals()[f"_{key}"](ctx)
			if section:
				sections.append(section)
	return {
		"greeting": _greeting(),
		"name": frappe.db.get_value("User", frappe.session.user, "first_name") or frappe.session.user,
		"date": frappe.utils.formatdate(today(), "EEEE, d MMMM y"),
		"period": period,
		"periods": PERIODS,
		"period_label": f"{frappe.utils.formatdate(start)} – {frappe.utils.formatdate(end)}",
		"currency": ctx.currency,
		"pipeline": _pipeline() if everything or roles & PIPELINE_ROLES else [],
		"activity": _activity(),
		"sections": [s for s in sections if s and (s.get("tiles") or s.get("charts") or s.get("lists"))],
	}


def _period(period):
	end = getdate(today())
	if period == "30":
		start = add_days(end, -29)
	elif period == "quarter":
		start = getdate(f"{end.year}-{3 * ((end.month - 1) // 3) + 1:02d}-01")
	elif period == "year":
		start = getdate(f"{end.year}-01-01")
	else:
		start = get_first_day(end)
	length = (end - start).days + 1
	return start, end, add_days(start, -length)


def _greeting():
	hour = now_datetime().hour
	return _("Good morning") if hour < 12 else _("Good afternoon") if hour < 17 else _("Good evening")


def _currency():
	company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value(
		"Global Defaults", "default_company")
	return (company and frappe.get_cached_value("Company", company, "default_currency")) or "SAR"


# ------------------------------------------------------------------ across sections
PIPELINE_ROLES = {"General Manager", "Sales User", "Sales Manager", "Technical Manager", "Admin Officer"}


def _pipeline():
	"""How many requests sit at each stage; every stage opens its list."""
	by_status = grouped("Inspection Request", "status", {"status": ("in", PIPELINE)})
	return [{"label": _(s), "value": by_status.get(s, 0),
			 "route": ["List", "Inspection Request", {"status": s}]} for s in PIPELINE]


ACTIVITY = (("Inspection Request", "customer_name", "blue"), ("Inspection Work Order", "customer", "teal"),
			("Inspection Certificate", None, "green"), ("Sales Invoice", "customer_name", "purple"))
ACTIVITY_FILTERS = {"Sales Invoice": INSP}


def _activity(limit=10):
	"""Latest changes to the documents this user may read (get_list applies permissions)."""
	rows = []
	for doctype, title, color in ACTIVITY:
		if not frappe.has_permission(doctype, "read"):
			continue
		fields = ["name", "modified", "docstatus"] + ([title] if title else [])
		for r in frappe.get_list(doctype, filters=ACTIVITY_FILTERS.get(doctype), fields=fields,
								 order_by="modified desc", limit=limit):
			rows.append({"doctype": _(doctype), "title": (title and r.get(title)) or r.name, "name": r.name,
						 "when": str(r.modified), "color": COLORS[color], "route": ["Form", doctype, r.name]})
	return sorted(rows, key=lambda r: r["when"], reverse=True)[:limit]


def month_routes(doctype, date_field, keys, filters):
	"""One list route per month, for the points of a monthly chart."""
	return [["List", doctype, {**filters, date_field: ["between", [f"{k}-01", str(get_last_day(f"{k}-01"))]]}]
			for k in keys]


# ------------------------------------------------------------------ building blocks
def tile(label, value, doctype=None, filters=None, color="blue", icon="file", hint=None, previous=None,
		 currency=None, route=None):
	"""One KPI card. `previous` (same measure in the previous period) adds a trend arrow."""
	out = {"label": label, "value": value, "color": COLORS.get(color, color), "icon": icon, "hint": hint,
		   "currency": currency}
	if route:
		out["route"] = route
	elif doctype:
		out["route"] = ["List", doctype]
		out["filters"] = filters or {}
	if previous is not None:
		out["trend"] = None if not previous else round((flt(value) - flt(previous)) * 100 / flt(previous))
		out["previous"] = previous
	return out


def count(doctype, filters):
	return frappe.db.count(doctype, filters)


def total(doctype, field, filters):
	return flt(frappe.get_all(doctype, filters, [{"SUM": field}], as_list=True)[0][0])


def grouped(doctype, field, filters):
	"""{value of field: number of documents}."""
	return dict(frappe.get_all(doctype, filters, [field, {"COUNT": "*"}], group_by=field, as_list=True))


def between(ctx, prev=False):
	return ("between", (ctx.prev_start, add_days(ctx.start, -1)) if prev else (ctx.start, ctx.end))


def months(n=6):
	"""(labels, keys) of the last n months, oldest first."""
	first = get_first_day(today())
	keys = [add_months(first, -i) for i in range(n - 1, -1, -1)]
	return [frappe.utils.formatdate(k, "MMM yy") for k in keys], [k.strftime("%Y-%m") for k in keys]


def monthly(doctype, date_field, n=6, value=None, filters=None):
	"""{'YYYY-MM': number of documents, or the sum of `value`} for the last n months."""
	first = add_months(get_first_day(today()), -(n - 1))
	where = {date_field: (">=", first), **(filters or {})}
	out = {}
	for day, amount in frappe.get_all(doctype, where, [date_field, value or "name"], as_list=True):
		key = getdate(day).strftime("%Y-%m")
		out[key] = out.get(key, 0) + (flt(amount) if value else 1)
	return out


def my_employee():
	return frappe.db.get_value("Employee", {"user_id": frappe.session.user, "status": "Active"}, "name")


def my_jobs(employee):
	return frappe.get_all("Job Order Inspector", {"employee": employee, "parenttype": "Inspection Work Order"},
						  pluck="parent") or [""]


def item(title, subtitle=None, badge=None, color="gray", doctype=None, name=None, route=None):
	return {"title": title, "subtitle": subtitle, "badge": badge, "color": COLORS.get(color, color),
			"route": route or (["Form", doctype, name] if doctype and name else None)}


# ------------------------------------------------------------------ sections
def _todo(ctx):
	"""What waits for this person right now, whatever the role."""
	from inspection.inspection.page.inspection_approvals.inspection_approvals import get_pending

	try:
		pending = get_pending()
		approvals = len(pending["records"]) + len(pending["others"])
	except frappe.PermissionError:
		approvals = 0
	tiles = [tile(_("Waiting for my approval"), approvals, route=["inspection-approvals"], color="purple",
				  icon="check", hint=_("Open My Approvals"))]
	employee = my_employee()
	if employee:
		jobs = my_jobs(employee)
		tiles.append(tile(_("My jobs today"), count("Inspection Work Order", {
			"name": ("in", jobs), "docstatus": 1, "status": ("in", ("Scheduled", "In Progress")),
			"scheduled_start": ("<", add_days(ctx.today, 1))}), route=["inspector-today"], color="blue",
			icon="calendar", hint=_("Open Inspector Today")))
	todos = frappe.db.count("ToDo", {"allocated_to": frappe.session.user, "status": "Open"})
	tiles.append(tile(_("My open assignments"), todos, "ToDo", {"allocated_to": frappe.session.user,
															   "status": "Open"}, color="orange", icon="list"))
	return {"key": "todo", "title": _("My work"), "tiles": tiles}


def _management(ctx):
	issued = {"docstatus": 1, "document_type": "Certificate"}
	unsafe = {"docstatus": 1, "document_type": "Report"}
	revenue = {**INSP, "docstatus": 1, "is_return": 0}
	gm_step = {"for_inspection": 1, "docstatus": 0, "inspection_approval_status": "GM Approval"}
	tiles = [
		tile(_("Certificates issued"), count("Inspection Certificate", {**issued, "issue_date": between(ctx)}),
			 "Inspection Certificate", {**issued, "issue_date": ["between", [str(ctx.start), str(ctx.end)]]},
			 color="green", icon="award", previous=count("Inspection Certificate",
														 {**issued, "issue_date": between(ctx, True)})),
		tile(_("Unsafe reports"), count("Inspection Certificate", {**unsafe, "issue_date": between(ctx)}),
			 "Inspection Certificate", {**unsafe, "issue_date": ["between", [str(ctx.start), str(ctx.end)]]},
			 color="red", icon="alert", previous=count("Inspection Certificate",
													  {**unsafe, "issue_date": between(ctx, True)})),
		tile(_("Revenue (before VAT)"), total("Sales Invoice", "base_net_total", {**revenue, "posting_date": between(ctx)}),
			 "Sales Invoice", {**INSP_ROUTE, "docstatus": 1, "posting_date": ["between", [str(ctx.start), str(ctx.end)]]},
			 color="blue", icon="money", currency=ctx.currency,
			 previous=total("Sales Invoice", "base_net_total", {**revenue, "posting_date": between(ctx, True)})),
		tile(_("Receivables"), total("Sales Invoice", "outstanding_amount", {**INSP, "docstatus": 1,
																			"outstanding_amount": (">", 0)}),
			 "Sales Invoice", {**INSP_ROUTE, "docstatus": 1, "outstanding_amount": [">", 0]}, color="orange", icon="wallet",
			 currency=ctx.currency),
		tile(_("Purchase requests for my approval"), count("Material Request", gm_step),
			 "Material Request", gm_step, color="purple", icon="cart"),
		tile(_("Capability exceptions to approve"), count("Capability Exception", {"docstatus": 0}),
			 "Capability Exception", {"docstatus": 0}, color="teal", icon="shield"),
	]
	labels, keys = months()
	safe = monthly("Inspection Certificate", "issue_date", filters=issued)
	bad = monthly("Inspection Certificate", "issue_date", filters=unsafe)
	income = monthly("Sales Invoice", "posting_date", value="base_net_total", filters=revenue)
	charts = [
		{"title": _("Certificates and unsafe reports by month"), "type": "bar", "colors": [COLORS["blue"], COLORS["red"]],
		 "links": [month_routes("Inspection Certificate", "issue_date", keys, f) for f in (issued, unsafe)],
		 "data": {"labels": labels, "datasets": [
			 {"name": _("Certificates"), "values": [safe.get(k, 0) for k in keys]},
			 {"name": _("Unsafe reports"), "values": [bad.get(k, 0) for k in keys]}]}},
		{"title": _("Revenue by month (before VAT)"), "type": "line", "colors": [COLORS["blue"]], "currency": ctx.currency,
		 "links": [month_routes("Sales Invoice", "posting_date", keys, {**INSP_ROUTE, "docstatus": 1})],
		 "data": {"labels": labels, "datasets": [{"name": _("Revenue"), "values": [income.get(k, 0) for k in keys]}]}},
	]
	top = frappe.db.sql(
		"""select customer_name, sum(base_net_total) from `tabSales Invoice`
		where docstatus=1 and is_return=0 and ifnull(inspection_request, '') != '' and posting_date between %s and %s
		group by customer_name order by 2 desc limit 5""", (ctx.start, ctx.end))
	lists = [{"title": _("Top clients this period"), "empty": _("No invoices in this period"), "items": [
		item(name, badge=frappe.utils.fmt_money(value, currency=ctx.currency), color="blue",
			 route=["List", "Sales Invoice", {**INSP_ROUTE, "customer_name": name}]) for name, value in top]}]
	return {"key": "management", "title": _("Company overview"), "tiles": tiles, "charts": charts, "lists": lists}


PIPELINE = ("Draft", "Technical Review", "Service Order", "Quoted", "Ordered", "Scheduled", "Certified", "Invoiced")


def _sales(ctx):
	open_quotes = {**INSP, "docstatus": 1, "status": ("in", ("Open", "Replied"))}
	won = {**INSP, "docstatus": 1}
	tiles = [
		tile(_("New requests"), count("Inspection Request", {"status": "Draft", "docstatus": 0}),
			 "Inspection Request", {"status": "Draft", "docstatus": 0}, color="blue", icon="inbox"),
		tile(_("From the client portal"), count("Inspection Request", {"status": "Draft", "request_source": "Portal"}),
			 "Inspection Request", {"status": "Draft", "request_source": "Portal"}, color="teal", icon="globe"),
		tile(_("Waiting for a quotation"), count("Inspection Request", {"status": "Service Order"}),
			 "Inspection Request", {"status": "Service Order"}, color="orange", icon="file"),
		tile(_("Quotations awaiting the client"), total("Quotation", "base_net_total", open_quotes),
			 "Quotation", {**INSP_ROUTE, "docstatus": 1, "status": ["in", ["Open", "Replied"]]}, color="purple", icon="send",
			 currency=ctx.currency, hint=_("{0} quotations").format(count("Quotation", open_quotes))),
		tile(_("Orders won"), total("Sales Order", "base_net_total", {**won, "transaction_date": between(ctx)}),
			 "Sales Order", {**INSP_ROUTE, "docstatus": 1, "transaction_date": ["between", [str(ctx.start), str(ctx.end)]]},
			 color="green", icon="trophy", currency=ctx.currency,
			 previous=total("Sales Order", "base_net_total", {**won, "transaction_date": between(ctx, True)})),
	]
	sources = grouped("Inspection Request", "request_source", {"docstatus": ("<", 2)})
	names = sorted(sources, key=lambda k: -sources[k])
	charts = [{"title": _("Requests by source"), "type": "bar", "colors": [COLORS["blue"]],
			   "links": [[["List", "Inspection Request", {"request_source": k or ["is", "not set"]}] for k in names]],
			   "data": {"labels": [_(k or "Not set") for k in names],
						"datasets": [{"name": _("Requests"), "values": [sources[k] for k in names]}]}}]
	rows = frappe.get_all("Inspection Request", {"docstatus": 0, "status": "Draft"},
						  ["name", "customer_name", "request_source", "request_date"], order_by="creation desc", limit=6)
	lists = [{"title": _("Latest new requests"), "empty": _("No new requests"), "items": [
		item(r.customer_name or r.name, f"{r.name} · {frappe.utils.formatdate(r.request_date)}", _(r.request_source or ""),
			 "teal" if r.request_source == "Portal" else "gray", "Inspection Request", r.name) for r in rows]}]
	return {"key": "sales", "title": _("Sales"), "tiles": tiles, "charts": charts, "lists": lists}


def _instruments():
	base = {"docstatus": 1, "requires_calibration": 1}
	return {
		"due": count("Asset", {**base, "calibration_status": "Due"}),
		"expired": count("Asset", {**base, "calibration_status": "Expired"}),
		"out": count("Asset", {"docstatus": 1, "service_status": "Out of Service"}),
	}


def _technical(ctx):
	now = now_datetime()
	week = add_days(ctx.today, 7)
	inst = _instruments()
	tiles = [
		tile(_("Scope to approve"), count("Inspection Request", {"status": "Technical Review"}),
			 "Inspection Request", {"status": "Technical Review"}, color="orange", icon="clipboard"),
		tile(_("Orders to schedule"), count("Inspection Request", {"status": "Ordered"}),
			 "Inspection Request", {"status": "Ordered"}, color="blue", icon="calendar"),
		tile(_("Jobs in the next 7 days"), count("Inspection Work Order", {
			"docstatus": 1, "status": ("in", ("Scheduled", "In Progress")), "scheduled_start": ("<", week)}),
			 "Inspection Work Order", {"docstatus": 1, "status": ["in", ["Scheduled", "In Progress"]]},
			 color="teal", icon="truck"),
		tile(_("Reports past 48 hours"), count("Inspection Work Order", {
			"docstatus": 1, "status": "Completed", "report_due_by": ("<", now)}),
			 "Inspection Work Order", {"docstatus": 1, "status": "Completed", "report_due_by": ["<", str(now)]},
			 color="red", icon="clock"),
		tile(_("Calibration due"), inst["due"], "Asset", {"calibration_status": "Due"}, color="orange", icon="gauge"),
		tile(_("Calibration expired"), inst["expired"], "Asset", {"calibration_status": "Expired"}, color="red",
			 icon="gauge"),
		tile(_("Out of service"), inst["out"], "Asset", {"service_status": "Out of Service"}, color="gray",
			 icon="tool"),
	]
	load = frappe.db.sql(
		"""select i.employee_name, count(distinct w.name), i.employee from `tabInspection Work Order` w
		join `tabJob Order Inspector` i on i.parent = w.name and i.parenttype = 'Inspection Work Order'
		where w.docstatus = 1 and w.status in ('Scheduled', 'In Progress') and w.scheduled_start < %s
		group by i.employee, i.employee_name order by 2 desc limit 10""", add_days(ctx.today, 14))
	charts = [{"title": _("Jobs per inspector, next 14 days"), "type": "bar", "colors": [COLORS["teal"]],
			   "links": [[["List", "Inspection Work Order", {"name": ["in", frappe.get_all(
				   "Job Order Inspector", {"employee": r[2], "parenttype": "Inspection Work Order"}, pluck="parent")],
				   "docstatus": 1, "status": ["in", ["Scheduled", "In Progress"]]}] for r in load]],
			   "data": {"labels": [r[0] or "-" for r in load], "datasets": [{"name": _("Jobs"),
																		   "values": [r[1] for r in load]}]}}]
	assets = frappe.get_all("Asset", {"docstatus": 1, "requires_calibration": 1,
									  "calibration_status": ("in", ("Due", "Expired"))},
							["name", "asset_name", "calibration_status", "calibration_expiry", "service_status"],
							order_by="calibration_expiry", limit=6)
	lists = [{"title": _("Instruments needing attention"), "empty": _("All instruments are calibrated"), "items": [
		item(a.asset_name, _("Calibration expires {0}").format(frappe.utils.formatdate(a.calibration_expiry)),
			 _(a.calibration_status), "red" if a.calibration_status == "Expired" else "orange", "Asset", a.name)
		for a in assets]}]
	return {"key": "technical", "title": _("Technical"), "tiles": tiles, "charts": charts, "lists": lists}


def _inspector(ctx):
	employee = my_employee()
	if not employee:
		return None
	jobs = my_jobs(employee)
	open_jobs = {"name": ("in", jobs), "docstatus": 1, "status": ("in", ("Scheduled", "In Progress"))}
	tiles = [
		tile(_("Coming up, 7 days"), count("Inspection Work Order", {**open_jobs, "scheduled_start": (
			"between", (add_days(ctx.today, 1), add_days(ctx.today, 8)))}), route=["inspector-today"],
			 color="teal", icon="calendar"),
		tile(_("Checklists in progress"), count("Inspection Record", {"inspector": employee, "docstatus": 0,
																	   "workflow_state": "Draft"}),
			 "Inspection Record", {"inspector": employee, "workflow_state": "Draft"}, color="orange", icon="clipboard"),
		tile(_("My inspections this period"), count("Inspection Record", {
			"inspector": employee, "docstatus": 1, "inspection_date": between(ctx)}),
			 "Inspection Record", {"inspector": employee, "docstatus": 1}, color="green", icon="award",
			 previous=count("Inspection Record", {"inspector": employee, "docstatus": 1,
												  "inspection_date": between(ctx, True)})),
	]
	rows = frappe.get_all("Inspection Work Order", {**open_jobs, "scheduled_start": ("<", add_days(ctx.today, 8))},
						  ["name", "customer", "scheduled_start", "status"], order_by="scheduled_start", limit=6)
	lists = [{"title": _("My next jobs"), "empty": _("No jobs scheduled"), "items": [
		item(frappe.db.get_value("Customer", r.customer, "customer_name") or r.customer,
			 f"{r.name} · {frappe.utils.format_datetime(r.scheduled_start, 'EEE d MMM, HH:mm')}", _(r.status),
			 "blue" if r.status == "In Progress" else "teal", route=["inspector-today"]) for r in rows]}]
	return {"key": "inspector", "title": _("My inspections"), "tiles": tiles, "lists": lists}


def _accounts(ctx):
	unpaid = {**INSP, "docstatus": 1, "outstanding_amount": (">", 0)}
	overdue = {**unpaid, "due_date": ("<", ctx.today)}
	payments = inspection_payments()
	received = {"docstatus": 1, "payment_type": "Receive", "name": ("in", payments)}
	received_route = {"docstatus": 1, "payment_type": "Receive", "name": ["in", payments]}
	tiles = [
		tile(_("Certified, not invoiced"), count("Inspection Request", {"status": "Certified"}),
			 "Inspection Request", {"status": "Certified"}, color="orange", icon="file"),
		tile(_("Unpaid invoices"), total("Sales Invoice", "outstanding_amount", unpaid), "Sales Invoice",
			 {**INSP_ROUTE, "docstatus": 1, "outstanding_amount": [">", 0]}, color="blue", icon="wallet", currency=ctx.currency,
			 hint=_("{0} invoices").format(count("Sales Invoice", unpaid))),
		tile(_("Overdue"), total("Sales Invoice", "outstanding_amount", overdue), "Sales Invoice",
			 {**INSP_ROUTE, "docstatus": 1, "outstanding_amount": [">", 0], "due_date": ["<", str(ctx.today)]}, color="red",
			 icon="alert", currency=ctx.currency, hint=_("{0} invoices").format(count("Sales Invoice", overdue))),
		tile(_("Collected"), total("Payment Entry", "base_received_amount", {**received, "posting_date": between(ctx)}),
			 "Payment Entry", {**received_route, "posting_date": ["between", [str(ctx.start), str(ctx.end)]]}, color="green",
			 icon="money", currency=ctx.currency,
			 previous=total("Payment Entry", "base_received_amount", {**received, "posting_date": between(ctx, True)})),
	]
	labels, keys = months()
	billed = monthly("Sales Invoice", "posting_date", value="base_grand_total", filters={**INSP, "docstatus": 1, "is_return": 0})
	paid = monthly("Payment Entry", "posting_date", value="base_received_amount", filters=received)
	charts = [{"title": _("Invoiced and collected by month"), "type": "bar", "currency": ctx.currency,
			   "colors": [COLORS["blue"], COLORS["teal"]],
			   "links": [month_routes("Sales Invoice", "posting_date", keys, {**INSP_ROUTE, "docstatus": 1}),
						 month_routes("Payment Entry", "posting_date", keys, received_route)],
			   "data": {"labels": labels, "datasets": [
				   {"name": _("Invoiced"), "values": [billed.get(k, 0) for k in keys]},
				   {"name": _("Collected"), "values": [paid.get(k, 0) for k in keys]}]}}]
	rows = frappe.get_all("Sales Invoice", overdue, ["name", "customer_name", "outstanding_amount", "due_date"],
						  order_by="due_date", limit=6)
	lists = [{"title": _("Oldest overdue invoices"), "empty": _("Nothing overdue"), "items": [
		item(r.customer_name, f"{r.name} · {_('due')} {frappe.utils.formatdate(r.due_date)}",
			 frappe.utils.fmt_money(r.outstanding_amount, currency=ctx.currency), "red", "Sales Invoice", r.name)
		for r in rows]}]
	return {"key": "accounts", "title": _("Accounts"), "tiles": tiles, "charts": charts, "lists": lists}


def _quality(ctx):
	soon = add_days(ctx.today, 30)
	inst = _instruments()
	review = frappe.get_all("Capability Review", {"docstatus": 1}, ["name", "valid_until"],
							order_by="review_date desc", limit=1)
	review_due = review[0].valid_until if review else None
	tiles = [
		tile(_("Storage readings out of limits"), count("Storage Condition Log", {
			"within_limits": 0, "reading_time": ("between", (ctx.start, add_days(ctx.end, 1)))}),
			 "Storage Condition Log", {"within_limits": 0}, color="red", icon="thermo"),
		tile(_("Suppliers due for evaluation"), count("Supplier", {"next_evaluation_date": ("<=", soon)}),
			 "Supplier", {"next_evaluation_date": ["<=", str(soon)]}, color="orange", icon="users"),
		tile(_("Instruments not usable"), inst["expired"] + inst["out"], "Asset",
			 {"service_status": "Out of Service"}, color="gray", icon="tool"),
		tile(_("Client certificates expiring in 30 days"), count("Inspection Certificate", {
			"docstatus": 1, "status": "Valid", "valid_until": ("between", (ctx.today, soon))}),
			 "Inspection Certificate", {"docstatus": 1, "status": "Valid",
										"valid_until": ["between", [str(ctx.today), str(soon)]]},
			 color="purple", icon="award"),
		tile(_("Capability review"), frappe.utils.formatdate(review_due) if review_due else _("None yet"),
			 "Capability Review", {}, color="red" if not review_due or getdate(review_due) < ctx.today else "teal",
			 icon="shield", hint=_("valid until") if review_due else _("record the first review")),
	]
	# only suppliers evaluated for inspection work; the company's other suppliers are never evaluated (Pending)
	statuses = grouped("Supplier", "approval_status", {"disabled": 0, "last_evaluation": ("is", "set")})
	order = ("Approved", "Conditional", "Not Approved")
	charts = [{"title": _("Suppliers by approval"), "type": "donut",
			   "colors": [COLORS["green"], COLORS["yellow"], COLORS["red"]],
			   "links": [[["List", "Supplier", {"approval_status": s, "disabled": 0, "last_evaluation": ["is", "set"]}]
						  for s in order]],
			   "data": {"labels": [_(s) for s in order], "datasets": [{"values": [statuses.get(s, 0) for s in order]}]}}]
	return {"key": "quality", "title": _("Quality"), "tiles": tiles, "charts": charts}


def _purchasing(ctx):
	# only inspection purchases (For Inspection); the company's other purchasing is not counted here
	ours = {"for_inspection": 1}
	in_flow = {**ours, "docstatus": 0, "inspection_approval_status": ("in", ("Technical Review", "GM Approval"))}
	to_order = {**ours, "docstatus": 1, "status": ("in", ("Pending", "Partially Ordered"))}
	to_receive = {**ours, "docstatus": 1, "per_received": ("<", 100), "status": ("not in", ("Closed", "Completed"))}
	tiles = [
		tile(_("Purchase requests in approval"), count("Material Request", in_flow), "Material Request",
			 {**ours, "docstatus": 0, "inspection_approval_status": ["in", ["Technical Review", "GM Approval"]]},
			 color="orange", icon="clipboard"),
		tile(_("Approved, not ordered"), count("Material Request", to_order), "Material Request",
			 {**ours, "docstatus": 1, "status": ["in", ["Pending", "Partially Ordered"]]}, color="blue", icon="cart"),
		tile(_("Orders to receive"), count("Purchase Order", to_receive), "Purchase Order",
			 {**ours, "docstatus": 1, "per_received": ["<", 100]}, color="teal", icon="truck"),
		tile(_("Spent this period"), total("Purchase Order", "base_net_total", {**ours, "docstatus": 1,
																				 "transaction_date": between(ctx)}),
			 "Purchase Order", {**ours, "docstatus": 1, "transaction_date": ["between", [str(ctx.start), str(ctx.end)]]},
			 color="purple", icon="money", currency=ctx.currency,
			 previous=total("Purchase Order", "base_net_total", {**ours, "docstatus": 1,
																 "transaction_date": between(ctx, True)})),
	]
	return {"key": "purchasing", "title": _("Purchasing"), "tiles": tiles}


# ------------------------------------------------------------------ install
LINK_BLOCK = "Inspection Dashboard Link"


def install_block():
	"""Create or refresh the banner that opens the dashboard page from the Inspection workspace (code is the
	source), and remove the workspace and block the dashboard used to live in."""
	for doctype in ("Workspace", "Custom HTML Block"):
		if frappe.db.exists(doctype, "Inspection Dashboard"):
			frappe.delete_doc(doctype, "Inspection Dashboard", force=True, ignore_permissions=True)

	here = os.path.dirname(__file__)

	def read(ext):
		with open(os.path.join(here, f"link.{ext}"), encoding="utf-8") as f:
			return f.read()

	values = {"html": read("html"), "script": read("js"), "style": read("css"), "private": 0}
	if frappe.db.exists("Custom HTML Block", LINK_BLOCK):
		doc = frappe.get_doc("Custom HTML Block", LINK_BLOCK)
		if all(doc.get(k) == v for k, v in values.items()):
			return
		doc.update(values)
		doc.save(ignore_permissions=True)
	else:
		frappe.get_doc({"doctype": "Custom HTML Block", "__newname": LINK_BLOCK, **values}).insert(
			ignore_permissions=True, set_name=LINK_BLOCK)


def set_home_workspace(user=None):
	"""Make Inspection the first page after login for staff with an inspection role, unless they chose one."""
	users = [user] if user else frappe.get_all("User", {"enabled": 1, "user_type": "System User",
														"name": ("not in", ("Administrator", "Guest"))}, pluck="name")
	for name in users:
		if frappe.db.get_value("User", name, "default_workspace"):
			continue
		if HOME_ROLES & set(frappe.get_roles(name)):
			frappe.db.set_value("User", name, "default_workspace", "Inspection", update_modified=False)
