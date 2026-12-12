"""The General Manager's approval to accept one request for an activity we cannot currently deliver."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime


class CapabilityException(Document):
	def before_submit(self):
		if not ({"General Manager", "System Manager"} & set(frappe.get_roles())):
			frappe.throw(_("Only the General Manager approves a capability exception."), frappe.PermissionError)
		self.approved_by, self.approved_on = frappe.session.user, now_datetime()
