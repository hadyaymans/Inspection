"""Approval Delegation: the single "Only For Document Type" became a multi-select."""

import frappe


def execute():
	if not frappe.db.has_column("Approval Delegation", "document_type"):
		return
	for d in frappe.db.sql(
		"select name, document_type from `tabApproval Delegation` where ifnull(document_type, '') != ''",
		as_dict=True,
	):
		doc = frappe.get_doc("Approval Delegation", d.name)
		if not doc.document_types:
			row = doc.append("document_types", {"document_type": d.document_type})
			row.db_insert()
