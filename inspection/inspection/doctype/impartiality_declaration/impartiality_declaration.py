"""Yearly confidentiality and impartiality declaration (ISO/IEC 17020 4.1, 4.2). One per employee and year. Each
relationship declared with a client or subcontractor goes into the relationships register (Inspector Conflict of
Interest), which keeps the inspector off that client's jobs."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, today

STATEMENTS = ("confidentiality", "impartiality", "no_pressure", "will_report")


class ImpartialityDeclaration(Document):
	def before_validate(self):
		if not self.employee:
			self.employee = frappe.db.get_value("Employee", {"user_id": frappe.session.user, "status": "Active"})
		self.year = self.year or getdate(today()).year

	def validate(self):
		if self.has_relationships == "No":
			self.set("relationships", [])
		for row in self.relationships:
			party = row.customer if row.party_type == "Customer" else row.supplier
			if not party:
				frappe.throw(_("Row {0}: pick the {1}.").format(row.idx, _(row.party_type).lower()))
		if self.is_new() or self.has_value_changed("employee"):
			# a new declaration already carries its DEC-year-employee name, so it cannot exclude itself by name
			others = {"employee": self.employee, "year": self.year, "docstatus": ("<", 2)}
			if not self.is_new():
				others["name"] = ("!=", self.name)
			if frappe.db.exists("Impartiality Declaration", others):
				frappe.throw(_("{0} already has a declaration for {1}.").format(self.employee_name or self.employee, self.year))
		user = frappe.session.user
		if (self.user and user != self.user
				and not {"Quality Manager", "HR Manager", "System Manager"} & set(frappe.get_roles(user))):
			frappe.throw(_("Each employee makes their own declaration."), frappe.PermissionError)

	def before_submit(self):
		if not all(self.get(f) for f in STATEMENTS):
			frappe.throw(_("Tick every statement to make the declaration."))
		if self.has_relationships == "Yes" and not self.relationships:
			frappe.throw(_("List the relationships, or answer No."))
		self.declared_on = today()

	def on_submit(self):
		for row in self.relationships:
			frappe.get_doc({
				"doctype": "Inspector Conflict of Interest", "employee": self.employee, "party_type": row.party_type,
				"customer": row.customer, "supplier": row.supplier, "relationship": row.relationship,
				"declared_on": self.declared_on, "reason": row.details or _(row.relationship),
				"declaration": self.name,
			}).insert(ignore_permissions=True)

	def on_cancel(self):
		for name in frappe.get_all("Inspector Conflict of Interest", filters={"declaration": self.name}, pluck="name"):
			frappe.db.set_value("Inspector Conflict of Interest", name, "valid_to", today())


def pending_declaration(user=None):
	"""The year this user still has to declare for, or None."""
	user = user or frappe.session.user
	employee = frappe.db.get_value("Employee", {"user_id": user, "status": "Active"})
	if not employee:
		return None
	year = getdate(today()).year
	if frappe.db.exists("Impartiality Declaration", {"employee": employee, "year": year, "docstatus": 1}):
		return None
	return year


def yearly_reminders():
	"""Daily: every active employee with a login who has not declared for this year gets one notification."""
	from inspection.inspection.doctype.corrective_action.corrective_action import notify_users

	year = getdate(today()).year
	done = set(frappe.get_all("Impartiality Declaration", filters={"year": year, "docstatus": 1}, pluck="employee"))
	users = [e.user_id for e in frappe.get_all("Employee", filters={"status": "Active", "user_id": ("is", "set")},
												fields=["name", "user_id"]) if e.name not in done]
	notify_users(users, _("Please make your {0} confidentiality and impartiality declaration").format(year),
				 "Impartiality Declaration", None)
