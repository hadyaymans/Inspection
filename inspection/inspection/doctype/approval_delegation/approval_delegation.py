"""A time-boxed hand-over of one approver role from one user to another."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from inspection import approvals


class ApprovalDelegation(Document):
	def validate(self):
		self.role_granted = 0
		if self.delegator == self.delegate:
			frappe.throw(_("Delegator and delegate must be different users."))
		if getdate(self.to_date) < getdate(self.from_date):
			frappe.throw(_("To Date cannot be before From Date."))
		if self.role not in approvals.DELEGABLE_ROLES:
			frappe.throw(_("Role {0} cannot be delegated.").format(self.role))
		if self.role not in frappe.get_roles(self.delegator):
			frappe.throw(_("{0} does not have the role {1}.").format(self.delegator, self.role))
		if approvals.is_delegated_role(self.delegator, self.role):
			frappe.throw(_("A delegated role cannot be delegated again."))
		user = frappe.db.get_value("User", self.delegate, ["enabled", "user_type"], as_dict=True)
		if not user.enabled or user.user_type != "System User":
			frappe.throw(_("The delegate must be an enabled system user."))

	def on_submit(self):
		approvals.sync_delegated_role(self.delegate, self.role)

	def on_cancel(self):
		approvals.sync_delegated_role(self.delegate, self.role)
