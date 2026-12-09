"""Address customizations: customer sites are Addresses carrying the customer's project code."""

import frappe


def customer_of(address):
	return next((l.link_name for l in address.links if l.link_doctype == "Customer"), None)


def set_project_code(doc, method=None):
	"""The project code always follows the linked customer."""
	customer = customer_of(doc)
	doc.project_code = frappe.db.get_value("Customer", customer, "project_code") if customer else None
