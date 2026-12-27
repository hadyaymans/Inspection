import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, getdate, today


class InspectorCompetency(Document):
	def validate(self):
		# the same type picked twice is kept once
		self.inspection_type = list({row.inspection_type: row for row in self.inspection_type}.values())
		for idx, row in enumerate(self.inspection_type, 1):
			row.idx = idx
		if getdate(self.expiry_date) < getdate(self.issue_date):
			frappe.throw(_("Expiry date cannot be before the issue date."))


# pass as the wanted method or type to ask "for any of them", e.g. in the competency matrix
ANY = "*"


def _covers(value, wanted):
	return wanted == ANY or not value or value == wanted


def split_types(value):
	"""The inspection types of a record ("INI, PER") as a list; empty means any type."""
	return list(dict.fromkeys(t.strip() for t in (value or "").split(",") if t.strip()))


def competency_types(competency):
	"""The inspection types picked on a competency, as split_types reads them."""
	return ", ".join(frappe.get_all(
		"Competency Inspection Type", {"parent": competency, "parenttype": "Inspector Competency"},
		pluck="inspection_type", order_by="idx",
	))


def covers_type(value, wanted):
	types = split_types(value)
	return wanted == ANY or not types or wanted in types


def clean_types(value, row=None):
	"""The picked types without repeats, refusing codes that are not an Inspection Type."""
	types = split_types(value)
	unknown = [t for t in types if not frappe.db.exists("Inspection Type", t)]
	if unknown:
		prefix = _("Row {0}: ").format(row) if row else ""
		frappe.throw(prefix + _("unknown inspection type {0}.").format(", ".join(unknown)))
	return ", ".join(types)


def find_competency(employee, equipment_type, inspection_method=None, inspection_type=None, on_date=None):
	"""A competency of the employee valid on the date and covering the scope (empty = any)."""
	on_date = getdate(on_date or today())
	for c in frappe.get_all(
		"Inspector Competency",
		filters={"employee": employee, "issue_date": ("<=", on_date), "expiry_date": (">=", on_date)},
		fields=["name", "equipment_type", "inspection_method", "expiry_date"],
		order_by="expiry_date desc",
	):
		if (
			_covers(c.equipment_type, equipment_type)
			and _covers(c.inspection_method, inspection_method)
			and covers_type(competency_types(c.name), inspection_type)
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
