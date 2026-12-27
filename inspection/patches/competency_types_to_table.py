"""Inspector Competency's inspection_type became a Table MultiSelect: copy the codes typed in the old column."""

import frappe

from inspection.inspection.doctype.inspector_competency.inspector_competency import split_types


def execute():
	if not frappe.db.has_column("Inspector Competency", "inspection_type"):
		return
	for name, value, docstatus in frappe.db.sql(
		"""select name, inspection_type, docstatus from `tabInspector Competency`
		where ifnull(inspection_type, '') != ''"""
	):
		if frappe.db.exists("Competency Inspection Type", {"parent": name}):
			continue
		for idx, code in enumerate(split_types(value), 1):
			if frappe.db.exists("Inspection Type", code):
				frappe.get_doc({
					"doctype": "Competency Inspection Type", "parent": name, "parenttype": "Inspector Competency",
					"parentfield": "inspection_type", "idx": idx, "docstatus": docstatus, "inspection_type": code,
				}).db_insert()
