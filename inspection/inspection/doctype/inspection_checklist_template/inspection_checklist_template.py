import frappe
from frappe import _
from frappe.model.document import Document

from inspection import versioning
from inspection.inspection.doctype.acceptance_criterion.acceptance_criterion import (
	check_limits,
	find_criterion,
)


class InspectionChecklistTemplate(Document):
	def autoname(self):
		versioning.set_version(self, "template_code")
		self.name = versioning.version_name(self, "template_code")

	def validate(self):
		versioning.set_version(self, "template_code")
		versioning.require_approved("Inspection Procedure", self.inspection_procedure, "Inspection Procedure")
		for row in self.items:
			if row.result_type == "Measured Value":
				self.fill_limits(row)
			check_limits(row, _("Row {0}").format(row.idx))

	def fill_limits(self, row):
		if row.reference_standard and row.parameter:
			criterion = find_criterion(row.reference_standard, row.parameter, self.equipment_type)
			if not criterion:
				frappe.throw(
					_("Row {0}: {1} has no acceptance criterion {2} for this equipment type.").format(
						row.idx, row.reference_standard, row.parameter
					)
				)
			row.min_value, row.max_value, row.unit = criterion.min_value, criterion.max_value, criterion.unit
		elif row.min_value is None and row.max_value is None:
			frappe.throw(_("Row {0}: a measured value needs limits or an acceptance criterion.").format(row.idx))

	def on_submit(self):
		versioning.make_current(self, "template_code")

	def on_cancel(self):
		versioning.drop_current(self)


def get_current_template(equipment_type, inspection_method=None):
	"""The approved checklist template a new inspection of this equipment type must use."""
	filters = {"equipment_type": equipment_type, "docstatus": 1, "is_current": 1}
	if inspection_method:
		filters["inspection_method"] = ("in", [inspection_method, "", None])
	names = frappe.get_all(
		"Inspection Checklist Template", filters, pluck="name", order_by="inspection_method desc, version desc"
	)
	return names[0] if names else None
