"""Document Change Request: anyone asks to revise, reissue or withdraw a controlled document; the Quality
Manager (or the General Manager) approves. An approved request is implemented once: a new draft version
(Revision 01/00 -> 01/01, New Issue 01/03 -> 02/00) or the withdrawal of the current version."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.model.workflow import apply_workflow
from frappe.utils import cint


class DocumentChangeRequest(Document):
	editable_after_signing = ("status", "new_version")

	def validate(self):
		status = frappe.db.get_value("Quality Document", self.quality_document, "document_status")
		if status != "Current":
			frappe.throw(_("{0} is {1}: only the current version can be changed.").format(
				self.quality_document, _(status or "Draft")))
		if self.status != "Implemented":
			state = self.workflow_state or "Draft"
			self.status = state if state in ("Draft", "Pending Approval", "Approved", "Rejected") else self.status
		if not self.requested_by:
			self.requested_by = frappe.db.get_value("Employee", {"user_id": self.owner}, "name")


@frappe.whitelist()
def make_new_version(name):
	"""Create the draft of the new version an approved Revision / New Issue request asks for."""
	cr = frappe.get_doc("Document Change Request", name)
	cr.check_permission("read")
	frappe.has_permission("Quality Document", "create", throw=True)
	if cr.docstatus != 1 or cr.status != "Approved":
		frappe.throw(_("Document Change Request {0} is not approved, or was already implemented.").format(name))
	if cr.change_type == "Withdraw":
		frappe.throw(_("This request withdraws the document; use Withdraw Document."))
	existing = frappe.db.get_value("Quality Document", {"change_request": name, "docstatus": ("<", 2)})
	if existing:
		return existing
	current = frappe.get_doc("Quality Document", cr.quality_document)
	new = frappe.copy_doc(current)
	new.doc_code = current.doc_code
	if cr.change_type == "New Issue":
		new.issue_no, new.revision_no = cint(current.issue_no) + 1, 0
	else:
		new.issue_no, new.revision_no = cint(current.issue_no), cint(current.revision_no) + 1
	new.change_request = name
	new.change_summary = cr.reason
	new.distribution = []
	new.approval_signatures = []  # signed rows point at other people's Employee records
	# A fresh draft: nothing of the old version's approval or life carries over.
	new.docstatus = 0
	new.workflow_state = None
	for field in ("approved_on", "next_review_date", "last_reviewed_on", "obsolete_on", "archive_until", "is_current"):
		if new.meta.has_field(field):
			new.set(field, None)
	new.document_status = "Draft"
	new.insert()
	return new.name


@frappe.whitelist()
def withdraw_document(name):
	"""Implement an approved Withdraw request: the Quality Manager withdraws the current version."""
	cr = frappe.get_doc("Document Change Request", name)
	if cr.docstatus != 1 or cr.status != "Approved" or cr.change_type != "Withdraw":
		frappe.throw(_("Document Change Request {0} is not an approved withdrawal.").format(name))
	doc = frappe.get_doc("Quality Document", cr.quality_document)
	apply_workflow(doc, "Withdraw")
	frappe.db.set_value("Document Change Request", name, "status", "Implemented")
	return doc.name
