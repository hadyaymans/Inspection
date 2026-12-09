import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, today

from inspection.inspection.doctype.inspector_competency.inspector_competency import _covers, find_competency


class InspectorAuthorization(Document):
	def validate(self):
		if getdate(self.valid_to) < getdate(self.valid_from):
			frappe.throw(_("Valid To cannot be before Valid From."))
		if not frappe.db.get_value("Employee", self.employee, "is_inspector"):
			frappe.throw(_("{0} is not marked as an inspector.").format(self.employee_name or self.employee))
		for row in self.scope:
			competency = find_competency(
				self.employee, row.equipment_type, row.inspection_method, row.inspection_type, self.valid_from
			)
			if not competency:
				frappe.throw(
					_("Row {0}: no competency valid on {1} covers {2}.").format(
						row.idx, self.valid_from, row.equipment_type
					)
				)
			if getdate(self.valid_to) > getdate(competency.expiry_date):
				frappe.throw(
					_("Row {0}: the authorization cannot outlast competency {1} (expires {2}).").format(
						row.idx, competency.name, competency.expiry_date
					)
				)
			row.competency = competency.name


def is_authorized(employee, equipment_type, inspection_method=None, inspection_type=None, on_date=None):
	"""True when an approved authorization covers this inspection on that date (used by Phase 2)."""
	on_date = getdate(on_date or today())
	rows = frappe.db.sql(
		"""select s.inspection_method, s.inspection_type
		from `tabInspector Authorization Scope` s
		join `tabInspector Authorization` a on a.name = s.parent
		where a.docstatus = 1 and a.employee = %s and s.equipment_type = %s
			and a.valid_from <= %s and a.valid_to >= %s""",
		(employee, equipment_type, on_date, on_date),
		as_dict=True,
	)
	return any(
		_covers(r.inspection_method, inspection_method) and _covers(r.inspection_type, inspection_type)
		for r in rows
	) and bool(find_competency(employee, equipment_type, inspection_method, inspection_type, on_date))
