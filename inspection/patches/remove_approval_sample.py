"""Approval Sample was a Phase 0 trial DocType; real documents now carry the sign-off."""

import frappe

SAMPLE = "Approval Sample"


def execute():
	# A delegation limited to the sample only would cover every document once the row goes: end it.
	for parent in frappe.get_all(
		"Approval Delegation Document Type", {"document_type": SAMPLE}, pluck="parent", distinct=True
	):
		others = frappe.db.count(
			"Approval Delegation Document Type", {"parent": parent, "document_type": ("!=", SAMPLE)}
		)
		frappe.db.delete("Approval Delegation Document Type", {"parent": parent, "document_type": SAMPLE})
		if not others and frappe.db.get_value("Approval Delegation", parent, "docstatus") == 1:
			frappe.get_doc("Approval Delegation", parent).cancel()

	for name in frappe.get_all("Workflow", {"document_type": SAMPLE}, pluck="name"):
		frappe.delete_doc("Workflow", name, force=True, ignore_permissions=True)
	for name in frappe.get_all("Print Format", {"doc_type": SAMPLE}, pluck="name"):
		frappe.delete_doc("Print Format", name, force=True, ignore_permissions=True)
	for doctype in ("Workflow Action", "Version", "Comment"):
		field = "reference_doctype" if doctype != "Version" else "ref_doctype"
		frappe.db.delete(doctype, {field: SAMPLE})
	if frappe.db.exists("DocType", SAMPLE):
		frappe.delete_doc("DocType", SAMPLE, force=True, ignore_permissions=True)
	frappe.db.sql_ddl(f"drop table if exists `tab{SAMPLE}`")
