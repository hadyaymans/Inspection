"""Quality Document: a controlled document of the management system (ISO/IEC 17020 8.3).

- The code is given on first save: <type prefix>-<department short code>-<serial>, e.g. QP-QM-001.
- Issue / revision start at 01/00. A later version of the same code is made only from an approved
  Document Change Request: a Revision gives 01/01, a New Issue 02/00.
- Prepared, reviewed and approved by three different people (Approval Signature + workflow).
- On approval the version becomes current; the earlier one is superseded and its copies withdrawn.
- Withdrawing the current version makes it obsolete: copies withdrawn, kept in the archive for
  Inspection Settings › Archive Obsolete Documents (5 years by default).
- Only the current version may be distributed.
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, add_years, cint, getdate, today

TYPE_PREFIX = {
	"Quality Manual": "QM",
	"Policy": "POL",
	"Procedure": "QP",
	"Work Instruction": "WI",
	"Form": "QF",
	"External Document": "EXT",
}
SIGN_STEPS = ("Prepared", "Reviewed", "Approved")


def settings(field, default):
	return cint(frappe.db.get_single_value("Inspection Settings", field)) or default


class QualityDocument(Document):
	def before_cancel(self):
		# A withdraw request and staff acknowledgements stay submitted and keep pointing at the version
		# they concern. Frappe reads this with doc.get(), so it must be set on the instance.
		self.ignore_linked_doctypes = ("Document Change Request", "Policy Acknowledgement")

	def autoname(self):
		self.set_code()
		self.set_issue_revision()
		self.name = f"{self.doc_code}-{cint(self.issue_no):02d}-{cint(self.revision_no):02d}"

	def validate(self):
		self.set_code()
		self.check_change_request()
		self.set_issue_revision()
		if self.docstatus == 0:
			self.document_status = "Draft"
			self.is_current = 0
		if self.get("distribution") and self.document_status != "Current":
			frappe.throw(_("Only the current, approved version can be distributed."))

	def before_update_after_submit(self):
		before = self.get_doc_before_save()
		old_rows = {r.name for r in before.distribution} if before else set()
		new_rows = [r for r in self.distribution if r.name not in old_rows]
		if new_rows and self.document_status != "Current":
			frappe.throw(
				_("{0} is {1}: it cannot be distributed. Distribute the current version instead.").format(
					self.name, _(self.document_status)
				)
			)
		for row in new_rows:
			row.received_on = None
			row.withdrawn_on = None

	def before_save(self):
		check_distinct_signers(self)

	def before_submit(self):
		check_distinct_signers(self)

	def on_submit(self):
		superseded = frappe.get_all(
			"Quality Document",
			{"doc_code": self.doc_code, "name": ("!=", self.name), "docstatus": 1, "document_status": "Current"},
			pluck="name",
		)
		for name in superseded:
			retire(frappe.get_doc("Quality Document", name), "Superseded")
		months = cint(self.review_frequency_months) or settings("document_review_months", 12)
		self.db_set({
			"document_status": "Current",
			"is_current": 1,
			"approved_on": today(),
			"next_review_date": add_months(today(), months),
		})
		if self.change_request:
			frappe.db.set_value("Document Change Request", self.change_request,
								{"status": "Implemented", "new_version": self.name})

	def on_cancel(self):
		retire(self, "Obsolete")

	# ------------------------------------------------------------------ helpers
	def set_code(self):
		if self.doc_code:
			return
		prefix = TYPE_PREFIX.get(self.document_type, "DOC")
		dept = frappe.db.get_value("Department", self.department, "short_code") if self.department else None
		stem = f"{prefix}-{dept}-" if dept else f"{prefix}-"
		codes = frappe.get_all("Quality Document", {"doc_code": ("like", stem + "%")}, pluck="doc_code")
		serials = [cint(c[len(stem):]) for c in codes if c[len(stem):].isdigit()]
		self.doc_code = f"{stem}{max(serials, default=0) + 1:03d}"

	def set_issue_revision(self):
		if not self.issue_no:
			self.issue_no = 1
		self.revision_no = cint(self.revision_no)
		self.issue_revision = f"{cint(self.issue_no):02d}/{self.revision_no:02d}"

	def check_change_request(self):
		"""A second version of a code needs an approved change request that has not been used yet."""
		others = frappe.get_all(
			"Quality Document", {"doc_code": self.doc_code, "name": ("!=", self.name or ""), "docstatus": ("<", 2)},
			pluck="name",
		)
		if not others:
			return
		if not self.change_request:
			frappe.throw(_("{0} already exists. A new version needs an approved Document Change Request.").format(
				self.doc_code))
		cr = frappe.db.get_value("Document Change Request", self.change_request,
								 ["docstatus", "status", "doc_code", "change_type", "new_version"], as_dict=True)
		if not cr or cr.docstatus != 1 or cr.status not in ("Approved", "Implemented"):
			frappe.throw(_("Document Change Request {0} is not approved.").format(self.change_request))
		if cr.doc_code != self.doc_code or cr.change_type == "Withdraw":
			frappe.throw(_("Document Change Request {0} does not ask for a new version of {1}.").format(
				self.change_request, self.doc_code))
		used = cr.new_version or frappe.db.get_value("Quality Document", {
			"change_request": self.change_request, "name": ("!=", self.name or ""), "docstatus": ("<", 2)})
		if used and used != self.name:
			frappe.throw(_("Document Change Request {0} was already used for {1}.").format(
				self.change_request, used))


def retire(doc, status):
	"""Supersede or withdraw a version: copies withdrawn, archive date set."""
	years = settings("obsolete_archive_years", 5)
	for row in doc.distribution:
		if not row.withdrawn_on:
			row.db_set("withdrawn_on", today())
	doc.db_set({
		"document_status": status,
		"is_current": 0,
		"obsolete_on": today(),
		"archive_until": add_years(today(), years),
	})


def check_distinct_signers(doc):
	"""Preparer, reviewer and approver are three different people."""
	signers = {}
	for row in doc.get("approval_signatures") or []:
		if row.is_void or row.step not in SIGN_STEPS:
			continue
		for step, user in signers.items():
			if user == row.user and step != row.step:
				frappe.throw(
					_("{0} already signed this document as {1}: {2} must be someone else.").format(
						frappe.utils.get_fullname(row.user), _(step), _(row.step)
					)
				)
		signers[row.step] = row.user


@frappe.whitelist()
def acknowledge_receipt(name, row):
	"""The holder (or the Quality Manager) confirms the copy was received."""
	doc = frappe.get_doc("Quality Document", name)
	copy = next((r for r in doc.distribution if r.name == row), None)
	if not copy:
		frappe.throw(_("No such copy on {0}.").format(name))
	holder_user = frappe.db.get_value("Employee", copy.holder, "user_id")
	if frappe.session.user != holder_user and "Quality Manager" not in frappe.get_roles():
		frappe.throw(_("Only {0} or the Quality Manager can confirm this copy.").format(copy.holder_name),
					 frappe.PermissionError)
	if copy.withdrawn_on:
		frappe.throw(_("This copy was withdrawn on {0}.").format(copy.withdrawn_on))
	copy.db_set("received_on", today())
	return copy.received_on


@frappe.whitelist()
def mark_reviewed(name, note=None):
	"""Periodic review: the document is still fit for use. Changes go through a change request."""
	if "Quality Manager" not in frappe.get_roles() and frappe.session.user != "Administrator":
		frappe.throw(_("Only the Quality Manager records the periodic review."), frappe.PermissionError)
	doc = frappe.get_doc("Quality Document", name)
	if doc.document_status != "Current":
		frappe.throw(_("Only the current version is reviewed."))
	months = cint(doc.review_frequency_months) or settings("document_review_months", 12)
	doc.db_set({"last_reviewed_on": today(), "next_review_date": add_months(today(), months)})
	doc.add_comment("Info", _("Periodic review: still valid. {0}").format(note or ""))
	return doc.next_review_date


def review_reminders():
	"""Daily: tell the Quality Managers about documents due for review within the notice period."""
	from inspection.inspection.doctype.corrective_action.corrective_action import notify_role

	days = settings("review_notice_days", 30)
	due = frappe.get_all(
		"Quality Document",
		{"docstatus": 1, "document_status": "Current", "next_review_date": ("<=", frappe.utils.add_days(today(), days))},
		["name", "title", "next_review_date"],
	)
	for d in due:
		late = getdate(d.next_review_date) < getdate(today())
		subject = (_("Review of {0} ({1}) is overdue since {2}") if late else _("Review of {0} ({1}) is due on {2}")).format(
			d.name, d.title, d.next_review_date)
		notify_role("Quality Manager", subject, "Quality Document", d.name)
