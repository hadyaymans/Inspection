"""Training Effectiveness: did the training change the way the employee works? (ISO/IEC 17020 6.1.8)"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from inspection.inspection.doctype.inspector_qualification.inspector_qualification import attended


class TrainingEffectiveness(Document):
	def validate(self):
		if not attended(self.employee, self.training_event):
			frappe.throw(_("{0} is not marked Present in training event {1}.").format(
				self.employee_name or self.employee, self.training_event))
		end = frappe.db.get_value("Training Event", self.training_event, "end_time")
		if end and getdate(self.evaluation_date) < getdate(end):
			frappe.throw(_("Evaluate the effect after the training ends ({0}).").format(getdate(end)))
		if self.evaluator == self.employee:
			frappe.throw(_("The employee cannot evaluate their own training."))
		if self.result == "Not Effective" and not self.action:
			raise frappe.MandatoryError(_("Say what will be done when the training was not effective (Action)."))
