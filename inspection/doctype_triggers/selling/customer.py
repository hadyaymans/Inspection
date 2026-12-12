"""Customer customizations: the customer's projects (Projects table, Customer Project rows)."""

import frappe
from frappe import _


def validate(doc, method=None):
	"""Codes are trimmed and upper-cased, unique across all customers, and kept while a site uses them."""
	seen = set()
	for row in doc.get("projects") or []:
		row.project_code = " ".join((row.project_code or "").split()).upper()
		row.project_name = " ".join((row.project_name or "").split())
		if not row.project_code:
			frappe.throw(_("Projects row {0}: Project Code is required.").format(row.idx))
		if row.project_code in seen:
			frappe.throw(_("Projects row {0}: project code {1} is used twice.").format(row.idx, row.project_code))
		seen.add(row.project_code)
		owner = frappe.db.get_value(
			"Customer Project",
			{"project_code": row.project_code, "parenttype": "Customer", "parent": ("!=", doc.name)},
			"parent",
		)
		if owner:
			frappe.throw(
				_("Projects row {0}: project code {1} belongs to customer {2}.").format(row.idx, row.project_code, owner)
			)

	if doc.is_new():
		return
	removed = set(frappe.get_all("Customer Project", filters={"parent": doc.name, "parenttype": "Customer"}, pluck="project_code"))
	removed -= seen
	in_use = frappe.get_all(
		"Address Project",
		filters={"parenttype": "Address", "parent": ("in", addresses_of(doc.name) or [""]), "project_code": ("in", list(removed) or [""])},
		fields=["parent", "project_code"],
	)
	if in_use:
		frappe.throw(
			_("Project code {0} is still used by site {1}; remove it from the site first.").format(
				in_use[0].project_code, in_use[0].parent
			)
		)


def on_update(doc, method=None):
	"""A changed project name is copied to the customer's sites."""
	addresses = addresses_of(doc.name)
	if not addresses:
		return
	for row in doc.get("projects") or []:
		frappe.db.set_value(
			"Address Project",
			{"parenttype": "Address", "parent": ("in", addresses), "project_code": row.project_code},
			"project_name",
			row.project_name,
			update_modified=False,
		)


def addresses_of(customer):
	return frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Address", "link_doctype": "Customer", "link_name": customer},
		pluck="parent",
	)
