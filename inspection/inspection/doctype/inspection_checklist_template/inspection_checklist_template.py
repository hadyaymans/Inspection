import frappe
from frappe import _
from frappe.model.document import Document

from inspection import masters


class InspectionChecklistTemplate(Document):
	def autoname(self):
		masters.set_version(self, "template_code")
		self.name = masters.version_name(self, "template_code")

	def validate(self):
		masters.set_version(self, "template_code")
		masters.require_approved("Inspection Procedure", self.inspection_procedure, "Inspection Procedure")
		for row in self.items:
			if row.result_type == "Measured Value":
				self.fill_limits(row)
			masters.check_limits(row, _("Row {0}").format(row.idx))

	def fill_limits(self, row):
		if row.reference_standard and row.parameter:
			criterion = masters.find_criterion(row.reference_standard, row.parameter, self.equipment_type)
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
		masters.make_current(self, "template_code")

	def on_cancel(self):
		masters.drop_current(self)
