"""For every active employee with a login: the yearly declaration, the relationships registered, and which current
policies they have not yet acknowledged."""

import frappe
from frappe import _
from frappe.utils import cint, getdate, today


def execute(filters=None):
	filters = frappe._dict(filters or {})
	year = cint(filters.get("year")) or getdate(today()).year
	columns = [
		{"fieldname": "employee", "label": _("Employee"), "fieldtype": "Link", "options": "Employee", "width": 140},
		{"fieldname": "employee_name", "label": _("Name"), "fieldtype": "Data", "width": 180},
		{"fieldname": "department", "label": _("Department"), "fieldtype": "Link", "options": "Department", "width": 140},
		{"fieldname": "declaration", "label": _("Declaration {0}").format(year), "fieldtype": "Link",
		 "options": "Impartiality Declaration", "width": 170},
		{"fieldname": "relationships", "label": _("Relationships"), "fieldtype": "Int", "width": 110},
		{"fieldname": "unread", "label": _("Policies Not Acknowledged"), "fieldtype": "Data", "width": 260},
	]
	conditions = {"status": "Active", "user_id": ("is", "set")}
	if filters.get("department"):
		conditions["department"] = filters.department
	policies = frappe.get_all("Quality Document", filters={"document_type": "Policy", "document_status": "Current", "docstatus": 1},
							  fields=["name", "doc_code"])
	data = []
	for e in frappe.get_all("Employee", filters=conditions, fields=["name", "employee_name", "department", "user_id"],
							order_by="employee_name"):
		declaration = frappe.db.get_value("Impartiality Declaration", {"employee": e.name, "year": year, "docstatus": 1})
		unread = [p.doc_code for p in policies
				  if not frappe.db.exists("Policy Acknowledgement", {"quality_document": p.name, "user": e.user_id})]
		row = {"employee": e.name, "employee_name": e.employee_name, "department": e.department,
			   "declaration": declaration,
			   "relationships": frappe.db.count("Inspector Conflict of Interest", {"employee": e.name}),
			   "unread": ", ".join(unread)}
		if filters.get("pending_only") and declaration and not unread:
			continue
		data.append(row)
	return columns, data
