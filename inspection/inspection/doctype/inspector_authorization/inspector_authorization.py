import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from inspection.masters import find_competency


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
