"""Customer customizations."""

import frappe


def push_project_code(doc, method=None):
	"""A changed project code is copied to every address of the customer."""
	if not doc.has_value_changed("project_code"):
		return
	addresses = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Address", "link_doctype": "Customer", "link_name": doc.name},
		pluck="parent",
	)
	for address in addresses:
		frappe.db.set_value("Address", address, "project_code", doc.project_code, update_modified=False)
