"""Hooks on ERPNext's Material Request: the approval of inspection purchase requests.

Only requests with "For Inspection" ticked go through it: Draft -> Technical Review (Technical Manager) ->
GM Approval (General Manager) -> Approved (submitted) or Rejected. Any other request saves and submits as in
standard ERPNext. The step is kept in inspection_approval_status, which only `apply_action` changes: it loads
the saved request, checks the user's role and saves it with a flag. A value sent by the client is refused.
"""

import frappe
from frappe import _

DRAFT, REVIEW, GM, APPROVED, REJECTED = "Draft", "Technical Review", "GM Approval", "Approved", "Rejected"

# action -> (from steps, to step, roles allowed)
ACTIONS = {
	"Send for Technical Review": ((DRAFT,), REVIEW, ("Purchase User", "Technical Manager")),
	"Technically Approve": ((REVIEW,), GM, ("Technical Manager",)),
	"Approve": ((GM,), APPROVED, ("General Manager",)),
	"Reject": ((GM,), REJECTED, ("General Manager",)),
	"Send Back": ((REVIEW, REJECTED), DRAFT, None),
}
# Send Back: the Technical Manager from Technical Review, the General Manager from Rejected
SEND_BACK_ROLE = {REVIEW: "Technical Manager", REJECTED: "General Manager"}


def _by_server(doc):
	return bool(doc.flags.get("inspection_approval"))


def validate(doc, method=None):
	if _by_server(doc):
		return
	before = doc.get_doc_before_save()
	old_step = (before.get("inspection_approval_status") or "") if before else ""
	if before and before.get("for_inspection") and old_step not in ("", DRAFT):
		frappe.throw(
			_("Purchase request {0} is in {1}. It cannot be changed until it is sent back to Draft.").format(
				doc.name, _(old_step)
			)
		)
	if (doc.get("inspection_approval_status") or "") not in ("", DRAFT, old_step):
		frappe.throw(_("The inspection approval step is changed only by its buttons."))
	# here the request is new or in Draft: the step follows the tick
	doc.inspection_approval_status = DRAFT if doc.get("for_inspection") else ""


def before_submit(doc, method=None):
	if doc.get("for_inspection") and doc.get("inspection_approval_status") != APPROVED:
		frappe.throw(
			_("Purchase request {0} is for inspection: the General Manager must approve it before it is submitted.").format(
				doc.name
			)
		)


def allowed_actions(doc, user=None):
	if not doc.get("for_inspection") or doc.docstatus != 0:
		return []
	roles = set(frappe.get_roles(user))
	step = doc.get("inspection_approval_status") or DRAFT
	out = []
	for action, (sources, _target, action_roles) in ACTIONS.items():
		if step not in sources:
			continue
		if action_roles is None:
			action_roles = (SEND_BACK_ROLE[step],)
		if roles & set(action_roles):
			out.append(action)
	return out


@frappe.whitelist()
def get_actions(name):
	doc = frappe.get_doc("Material Request", name)
	doc.check_permission("read")
	return allowed_actions(doc)


@frappe.whitelist(methods=["POST"])
def apply_action(name, action):
	"""Move a saved inspection purchase request one step. Works on the stored request, never on client data."""
	doc = frappe.get_doc("Material Request", name)
	doc.check_permission("write")
	if action not in allowed_actions(doc):
		frappe.throw(
			_("You cannot do {0} on purchase request {1} now.").format(_(action), name), frappe.PermissionError
		)
	_sources, target, _roles = ACTIONS[action]
	doc.inspection_approval_status = target
	doc.flags.inspection_approval = True
	if target == APPROVED:
		doc.check_permission("submit")
		doc.submit()
	else:
		doc.save()
	return doc.inspection_approval_status
