"""A time-boxed hand-over of one approver role from one user to another."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, today

# Approver roles only: delegation must never hand out administrative roles.
DELEGABLE_ROLES = (
	"General Manager",
	"Technical Manager",
	"Quality Manager",
	"Senior Inspection Engineer",
	"Inspector",
	"Sales Manager",
	"Purchase Manager",
	"Accounts Manager",
	"HR Manager",
)


class ApprovalDelegation(Document):
	def validate(self):
		self.role_granted = 0
		if self.delegator == "Administrator":
			frappe.throw(_("Administrator cannot delegate a role. The delegator must be the real user who holds it."))
		if self.delegator == self.delegate:
			frappe.throw(_("Delegator and delegate must be different users."))
		if getdate(self.to_date) < getdate(self.from_date):
			frappe.throw(_("To Date cannot be before From Date."))
		if self.role not in DELEGABLE_ROLES:
			frappe.throw(_("Role {0} cannot be delegated.").format(self.role))
		if self.role not in frappe.get_roles(self.delegator):
			frappe.throw(_("{0} does not have the role {1}.").format(self.delegator, self.role))
		if is_delegated_role(self.delegator, self.role):
			frappe.throw(_("A delegated role cannot be delegated again."))
		user = frappe.db.get_value("User", self.delegate, ["enabled", "user_type"], as_dict=True)
		if not user.enabled or user.user_type != "System User":
			frappe.throw(_("The delegate must be an enabled system user."))

	def on_submit(self):
		sync_delegated_role(self.delegate, self.role)

	def on_cancel(self):
		sync_delegated_role(self.delegate, self.role)

def is_delegated_role(user, role):
	"""True when the user holds this role only because a delegation granted it."""
	return bool(
		frappe.db.exists("Approval Delegation", {"delegate": user, "role": role, "role_granted": 1})
	)


def active_delegations(user, role):
	return frappe.get_all(
		"Approval Delegation",
		filters={
			"delegate": user,
			"role": role,
			"docstatus": 1,
			"from_date": ("<=", today()),
			"to_date": (">=", today()),
		},
		fields=["name", "delegator"],
	)


def sync_delegated_role(user, role):
	"""Grant the role while a delegation is active; take back only what delegation granted."""
	active = active_delegations(user, role)
	granted = is_delegated_role(user, role)
	has_role = bool(frappe.db.exists("Has Role", {"parenttype": "User", "parent": user, "role": role}))

	if active:
		if has_role and not granted:
			return  # held in the user's own right
		if not has_role:
			_user(user).add_roles(role)
		for delegation in active:
			frappe.db.set_value("Approval Delegation", delegation.name, "role_granted", 1)
	elif granted:
		if has_role:
			_user(user).remove_roles(role)
		for name in frappe.get_all(
			"Approval Delegation", {"delegate": user, "role": role, "role_granted": 1}, pluck="name"
		):
			frappe.db.set_value("Approval Delegation", name, "role_granted", 0)


def sync_all_delegations():
	"""Daily job: start delegations that begin today and end the expired ones."""
	pairs = frappe.get_all(
		"Approval Delegation",
		or_filters={"docstatus": 1, "role_granted": 1},
		fields=["delegate", "role"],
	)
	for user, role in {(p.delegate, p.role) for p in pairs}:
		sync_delegated_role(user, role)


def _user(user):
	doc = frappe.get_doc("User", user)
	doc.flags.ignore_permissions = True
	return doc


def delegation_document_types(name):
	"""Document types a delegation is limited to; empty means every document."""
	return frappe.get_all(
		"Approval Delegation Document Type",
		{"parent": name, "parenttype": "Approval Delegation"},
		pluck="document_type",
	)
