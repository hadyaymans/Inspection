from frappe.model.document import Document

from inspection.masters import check_limits


class ReferenceStandard(Document):
	def validate(self):
		for row in self.acceptance_criteria:
			check_limits(row, row.parameter)
