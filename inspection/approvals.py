"""Server-side sign-off and approval delegation.

Any DocType with a Table field of "Approval Signature" and an active Workflow gets:
- one signature row per workflow transition, written only by the server;
- no submit, cancel or state change outside a transition the user is allowed to make;
- content locked once it has left the first state (send it back to change it);
- delegated roles honoured only inside the delegation's dates and document type.
"""

import frappe
from frappe import _
from frappe.model.workflow import (
	WorkflowPermissionError,
	get_workflow,
	get_workflow_name,
	has_approval_access,
	is_transition_condition_satisfied,
)
from frappe.utils import cint, cstr, now_datetime, today

SIGNATURE_DOCTYPE = "Approval Signature"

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

SYSTEM_KEYS = {
	"name",
	"owner",
	"creation",
	"modified",
	"modified_by",
	"docstatus",
	"idx",
	"parent",
	"parentfield",
	"parenttype",
	"_user_tags",
	"_comments",
	"_assign",
	"_liked_by",
	"_seen",
}


def signature_fieldname(doc):
	return next(
		(df.fieldname for df in doc.meta.get_table_fields() if df.options == SIGNATURE_DOCTYPE), None
	)


def stamp(doc, method=None):
	"""doc_events handler for validate, before_update_after_submit and before_cancel."""
	table = signature_fieldname(doc)
	if not table:
		return

	before = doc.get_doc_before_save()
	# Signature rows belong to the server: whatever the client sent is discarded.
	doc.set(table, [row.as_dict() for row in before.get(table)] if before else [])

	if not get_workflow_name(doc.doctype):
		return

	workflow = get_workflow(doc.doctype)
	state_field = workflow.workflow_state_field
	initial_state = workflow.states[0].state

	if not before:
		if doc.docstatus != 0:
			_refuse(_("A new document must start as a draft."))
		return

	old_state = before.get(state_field) or initial_state
	new_state = doc.get(state_field) or initial_state

	if before.docstatus == 0 and old_state != initial_state and _content_changed(doc, before, workflow, table):
		_refuse(_("This document is signed. Send it back to {0} before changing it.").format(_(initial_state)))

	if old_state == new_state:
		if doc.docstatus != before.docstatus:
			_refuse(_("Use the workflow actions to submit or cancel this document."))
		return

	state = next((s for s in workflow.states if s.state == new_state), None)
	if not state or cint(state.doc_status) != doc.docstatus:
		_refuse(_("Use the workflow actions to submit or cancel this document."))

	transition, on_behalf_of = _authorise(doc, before, workflow, old_state, new_state)
	sent_back = new_state == initial_state
	if sent_back:
		for row in doc.get(table):
			row.is_void = 1

	user = frappe.session.user
	employee = frappe.db.get_value("Employee", {"user_id": user}, ["name", "designation"], as_dict=True)
	doc.append(
		table,
		{
			"step": new_state,
			"action": transition.action,
			"user": user,
			"signer_name": frappe.utils.get_fullname(user),
			"employee": employee.name if employee else None,
			"designation": employee.designation if employee else None,
			"signed_role": transition.allowed,
			"on_behalf_of": on_behalf_of,
			"signature": frappe.db.get_value("User", user, "signature_image"),
			"signed_on": now_datetime(),
			"is_void": 1 if sent_back else 0,
		},
	)


def _authorise(doc, before, workflow, old_state, new_state):
	"""Return (transition, delegator or None), or refuse."""
	user = frappe.session.user
	roles = frappe.get_roles(user)
	reason = _("Workflow State transition not allowed from {0} to {1}").format(_(old_state), _(new_state))

	for transition in workflow.transitions:
		if transition.state != old_state or transition.next_state != new_state:
			continue
		if transition.allowed not in roles or not is_transition_condition_satisfied(transition, before):
			continue

		allowed, on_behalf_of = _role_authority(user, transition.allowed, doc.doctype)
		if not allowed:
			reason = _("Your delegation for {0} does not cover this document today.").format(
				_(transition.allowed)
			)
			continue

		own_document = not has_approval_access(user, before, transition) or (
			on_behalf_of == before.owner and not transition.allow_self_approval
		)
		if own_document:
			reason = _("Self approval is not allowed")
			continue

		return transition, on_behalf_of

	_refuse(reason)


def _role_authority(user, role, doctype):
	"""(may use the role, delegator). A role held in its own right needs no delegation."""
	if not is_delegated_role(user, role):
		return True, None

	for delegation in _active_delegations(user, role):
		if not delegation.document_type or delegation.document_type == doctype:
			return True, delegation.delegator
	return False, None


def _content_changed(doc, before, workflow, signature_table):
	ignored = SYSTEM_KEYS | {workflow.workflow_state_field}
	ignored |= {state.update_field for state in workflow.states if state.update_field}

	def values(row, skip):
		data = row.get_valid_dict(convert_dates_to_str=True)
		return {key: cstr(value) for key, value in data.items() if key not in skip}

	if values(doc, ignored) != values(before, ignored):
		return True

	return any(
		[values(row, SYSTEM_KEYS) for row in doc.get(df.fieldname)]
		!= [values(row, SYSTEM_KEYS) for row in before.get(df.fieldname)]
		for df in doc.meta.get_table_fields()
		if df.fieldname != signature_table
	)


def _refuse(message):
	frappe.throw(message, WorkflowPermissionError)


# Delegation -----------------------------------------------------------------


def is_delegated_role(user, role):
	"""True when the user holds this role only because a delegation granted it."""
	return bool(
		frappe.db.exists("Approval Delegation", {"delegate": user, "role": role, "role_granted": 1})
	)


def _active_delegations(user, role):
	return frappe.get_all(
		"Approval Delegation",
		filters={
			"delegate": user,
			"role": role,
			"docstatus": 1,
			"from_date": ("<=", today()),
			"to_date": (">=", today()),
		},
		fields=["name", "delegator", "document_type"],
	)


def sync_delegated_role(user, role):
	"""Grant the role while a delegation is active; take back only what delegation granted."""
	active = _active_delegations(user, role)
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
