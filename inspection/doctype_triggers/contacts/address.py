"""Address customizations: customer sites are Addresses listing the customer projects carried out there."""

import frappe
from frappe import _


def customers_of(address):
	return [l.link_name for l in address.links if l.link_doctype == "Customer"]


def customer_projects(customers, active_only=False):
	"""project code -> project name, for the given customers."""
	filters = {"parenttype": "Customer", "parent": ("in", customers or [""])}
	if active_only:
		filters["is_active"] = 1
	rows = frappe.get_all("Customer Project", filters=filters, fields=["project_code", "project_name"], order_by="idx")
	return {r.project_code: r.project_name for r in rows}


def validate_projects(doc, method=None):
	"""Every row is a project of a linked customer, listed once; its name follows the customer."""
	rows = doc.get("projects") or []
	if not rows:
		return
	customers = customers_of(doc)
	if not customers:
		frappe.throw(_("Link this address to a customer before adding projects."))
	projects = customer_projects(customers)
	seen = set()
	for row in rows:
		row.project_code = (row.project_code or "").strip().upper()
		if row.project_code not in projects:
			frappe.throw(
				_("Projects row {0}: {1} is not a project of customer {2}.").format(
					row.idx, row.project_code, ", ".join(customers)
				)
			)
		if row.project_code in seen:
			frappe.throw(_("Projects row {0}: project {1} is listed twice.").format(row.idx, row.project_code))
		seen.add(row.project_code)
		row.project_name = projects[row.project_code]


@frappe.whitelist()
def project_options(txt="", customers=None, **kwargs):
	"""Active project codes of the address's customers, for the pick list."""
	customers = frappe.parse_json(customers or "[]")
	txt = (txt or "").lower()
	return [
		{"value": code, "label": f"{code}: {name}" if name else code}
		for code, name in customer_projects(customers, active_only=True).items()
		if txt in code.lower() or txt in (name or "").lower()
	]
