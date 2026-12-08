import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate


class InspectorCompetency(Document):
	def validate(self):
		if getdate(self.expiry_date) < getdate(self.issue_date):
			frappe.throw(_("Expiry date cannot be before the issue date."))
