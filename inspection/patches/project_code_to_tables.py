"""Customer and Address: the single Project Code field becomes a Projects table."""

import frappe


def execute():
	for doctype, child in (("Customer", "Customer Project"), ("Address", "Address Project")):
		if not frappe.db.has_column(doctype, "project_code"):
			continue
		rows = frappe.db.sql(
			f"select name, project_code from `tab{doctype}` where ifnull(project_code, '') != ''", as_dict=True
		)
		for row in rows:
			code = row.project_code.strip().upper()
			if frappe.db.exists(child, {"parenttype": doctype, "parent": row.name, "project_code": code}):
				continue
			frappe.get_doc(
				{
					"doctype": child,
					"parenttype": doctype,
					"parentfield": "projects",
					"parent": row.name,
					"idx": 1,
					"project_code": code,
					**({"is_active": 1} if doctype == "Customer" else {}),
				}
			).db_insert()
		frappe.delete_doc("Custom Field", f"{doctype}-project_code", ignore_missing=True, force=True)
		frappe.db.sql_ddl(f"alter table `tab{doctype}` drop column `project_code`")
		frappe.clear_cache(doctype=doctype)

	# a site's project name follows its customer's project
	frappe.db.sql(
		"""update `tabAddress Project` ap
		join `tabCustomer Project` cp on cp.project_code = ap.project_code and cp.parenttype = 'Customer'
		set ap.project_name = cp.project_name"""
	)
