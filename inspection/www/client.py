"""Client portal page (/client). Sign-in required; the customer comes from the signed-in user only."""

import datetime

import frappe
from frappe import _
from frappe.utils import cint, formatdate

from inspection import portal

no_cache = 1
TABS = ("certificates", "equipment", "requests", "new", "reports", "documents")


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=/client"
		raise frappe.Redirect
	context.no_breadcrumbs = True
	context.show_sidebar = False
	context.title = _("Client Portal")
	context.customer = portal.customer_of()
	if not context.customer:
		context.not_linked = True
		return context

	args = frappe.form_dict
	context.tab = args.get("tab") if args.get("tab") in TABS else "certificates"
	context.args = frappe._dict({k: (args.get(k) or "") for k in
								 ("search", "status", "expiring", "project", "kind", "days", "equipment", "done", "lpo")})
	context.customer_name = frappe.db.get_value("Customer", context.customer, "customer_name")
	context.projects = frappe.get_all(
		"Customer Project", filters={"parent": context.customer, "parenttype": "Customer", "is_active": 1},
		fields=["project_code", "project_name"], order_by="idx")
	all_certs = portal.certificates(context.customer)
	context.counts = frappe._dict(
		valid=sum(1 for c in all_certs if c.status == "Valid"),
		amber=sum(1 for c in all_certs if c.flag == "amber"),
		red=sum(1 for c in all_certs if c.flag == "red"),
		unsafe=sum(1 for c in all_certs if c.status == "Unsafe"),
		expired=sum(1 for c in all_certs if c.status == "Expired"),
	)
	# "notifications": what is new or needs action, shown on every tab
	recent = frappe.utils.add_days(frappe.utils.today(), -14)
	context.alerts = [c for c in all_certs if str(c.issue_date) >= recent][:5]
	context.csrf_token = frappe.sessions.get_csrf_token()

	a = context.args
	if context.tab == "certificates":
		context.rows = portal.certificates(context.customer, a.search, a.status, a.expiring, a.project)
	elif context.tab in ("equipment", "new"):
		context.equipment = portal.equipment(context.customer)
		context.sites = portal.sites_of(context.customer)
		context.equipment_types = frappe.get_all("Equipment Type", fields=["name", "type_name"], order_by="type_name")
	elif context.tab == "requests":
		context.requests = portal.requests(context.customer)
	elif context.tab == "reports":
		context.reports = portal.REPORTS
		context.kind = a.kind if a.kind in portal.REPORTS else "followup"
		context.equipment = portal.equipment(context.customer)
		context.columns, rows = portal.report(
			context.customer, context.kind, cint(a.days) or 60, a.project or None, a.equipment or None)
		context.report_rows = [
			[formatdate(v) if isinstance(v, datetime.date) else v for v in row] for row in rows
		]
	elif context.tab == "documents":
		from inspection.inspection.doctype.client_document.client_document import visible_to

		context.documents = visible_to(context.customer)
	return context
