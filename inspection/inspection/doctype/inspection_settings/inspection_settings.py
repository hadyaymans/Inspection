"""Company-wide defaults for the inspection workflows."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint


class InspectionSettings(Document):
	def validate(self):
		if cint(self.second_reminder_days) > cint(self.first_reminder_days):
			frappe.throw(_("The second reminder must not be earlier than the first reminder."))
