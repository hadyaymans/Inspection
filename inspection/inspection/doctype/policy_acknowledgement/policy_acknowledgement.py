"""Who has read and understood which version of a policy. Every current Quality Document of type Policy is shown to
each employee at login until they acknowledge it; a new version asks again."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime


class PolicyAcknowledgement(Document):
	pass


def pending_policies(user=None):
	"""Current policies this user has not acknowledged in their current version."""
	user = user or frappe.session.user
	if not frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}):
		return []
	policies = frappe.get_all(
		"Quality Document",
		filters={"document_type": "Policy", "document_status": "Current", "docstatus": 1},
		fields=["name", "title", "issue_revision", "doc_code", "purpose", "content", "file"],
	)
	return [p for p in policies if not frappe.db.exists("Policy Acknowledgement", {"quality_document": p.name, "user": user})]


@frappe.whitelist()
def acknowledge(policy):
	"""The logged-in employee has read and understood this policy."""
	user = frappe.session.user
	doc = frappe.get_doc("Quality Document", policy)
	if doc.document_type != "Policy" or doc.document_status != "Current":
		frappe.throw(_("{0} is not a current policy.").format(policy))
	employee = frappe.db.get_value("Employee", {"user_id": user}, ["name", "employee_name"], as_dict=True)
	if not employee:
		frappe.throw(_("Only employees acknowledge policies."))
	existing = frappe.db.exists("Policy Acknowledgement", {"quality_document": policy, "user": user})
	if existing:
		return existing
	ack = frappe.get_doc({
		"doctype": "Policy Acknowledgement", "quality_document": policy, "issue_revision": doc.issue_revision,
		"user": user, "employee": employee.name, "employee_name": employee.employee_name,
		"acknowledged_on": now_datetime(),
	})
	ack.insert(ignore_permissions=True)
	frappe.db.set_value("Policy Acknowledgement", ack.name, "owner", user)
	return ack.name


def extend_bootinfo(bootinfo):
	"""What the login dialog must ask of this user: unread policies and the yearly declaration."""
	from inspection.inspection.doctype.impartiality_declaration.impartiality_declaration import pending_declaration

	if frappe.session.user in ("Administrator", "Guest"):
		return
	try:
		bootinfo.inspection_pending = {
			"policies": pending_policies(),
			"declaration_year": pending_declaration(),
		}
	except Exception:
		# a missing table during install must never stop a login
		frappe.log_error("inspection extend_bootinfo")
