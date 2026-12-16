import frappe


def execute():
	"""Fill the new totals of the requests and daily activities saved before they existed."""
	frappe.reload_doc("inspection", "doctype", "inspection_request")
	frappe.reload_doc("inspection", "doctype", "daily_activity")
	for name in frappe.get_all("Inspection Request", pluck="name"):
		doc = frappe.get_doc("Inspection Request", name)
		doc.set_totals()
		doc.db_set({f: doc.get(f) for f in ("total_qty", "total_rate", "total_amount")}, update_modified=False)
	for name in frappe.get_all("Daily Activity", pluck="name"):
		doc = frappe.get_doc("Daily Activity", name)
		total = sum(row.quantity or 0 for row in doc.entries)
		doc.db_set("total_quantity", total, update_modified=False)
