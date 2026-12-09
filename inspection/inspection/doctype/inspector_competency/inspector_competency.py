import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, getdate, today


class InspectorCompetency(Document):
	def validate(self):
		if getdate(self.expiry_date) < getdate(self.issue_date):
			frappe.throw(_("Expiry date cannot be before the issue date."))


def _covers(value, wanted):
	return not value or value == wanted


def find_competency(employee, equipment_type, inspection_method=None, inspection_type=None, on_date=None):
	"""A competency of the employee valid on the date and covering the scope (empty = any)."""
	on_date = getdate(on_date or today())
	for c in frappe.get_all(
		"Inspector Competency",
		filters={"employee": employee, "issue_date": ("<=", on_date), "expiry_date": (">=", on_date)},
		fields=["name", "equipment_type", "inspection_method", "inspection_type", "expiry_date"],
		order_by="expiry_date desc",
	):
		if (
			_covers(c.equipment_type, equipment_type)
			and _covers(c.inspection_method, inspection_method)
			and _covers(c.inspection_type, inspection_type)
		):
			return c
	return None


def competency_expiry_alerts():
	"""Daily: tell the Technical Managers about competencies expiring in the next 30 days."""
	soon = frappe.get_all(
		"Inspector Competency",
		filters={"expiry_date": ("between", [today(), add_months(today(), 1)])},
		fields=["name", "employee_name", "expiry_date"],
	)
	if not soon:
		return
	users = frappe.get_all(
		"Has Role", {"role": "Technical Manager", "parenttype": "User"}, pluck="parent", distinct=True
	)
	for c in soon:
		for user in users:
			subject = _("Competency {0} of {1} expires on {2}").format(c.name, c.employee_name, c.expiry_date)
			if not frappe.db.exists("Notification Log", {"for_user": user, "subject": subject}):
				frappe.get_doc(
					{
						"doctype": "Notification Log",
						"for_user": user,
						"type": "Alert",
						"subject": subject,
						"document_type": "Inspector Competency",
						"document_name": c.name,
					}
				).insert(ignore_permissions=True)
