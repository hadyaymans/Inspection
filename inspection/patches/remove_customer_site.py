"""Customer sites are now Addresses of type Site; Customer Site is removed."""

import frappe


def execute():
	if frappe.db.exists("DocType", "Customer Site"):
		frappe.delete_doc("DocType", "Customer Site", force=True, ignore_missing=True)
	frappe.db.sql_ddl("drop table if exists `tabCustomer Site`")
	if frappe.db.has_column("Client Equipment", "customer_site"):
		frappe.db.sql_ddl("alter table `tabClient Equipment` drop column customer_site")
