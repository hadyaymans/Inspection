"""Inspection record: the checklist for one piece of equipment on a job order.

Draft (inspector) -> Inspected -> Reviewed -> Approved. The reviewer, the approver and the inspector are three
different people. A measurement outside its limits, a failed check or condition D makes the result Unsafe;
only the Technical Manager can change the result, with a written reason. Approval issues the certificate
(Safe) or the report (Unsafe).
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate

from inspection.inspection.doctype.inspection_work_order.inspection_work_order import (
	is_on_job,
	own_jobs_only,
	own_jobs_sql,
)

FAILING = {"Fail", "D"}


class InspectionRecord(Document):
	editable_after_signing = ("result", "override_reason", "computed_result")

	def validate(self):
		self.validate_job()
		if not self.items:
			self.load_template()
		self.check_items()
		self.set_result()
		self.check_signers()

	def validate_job(self):
		job = frappe.get_doc("Inspection Work Order", self.work_order)
		if job.docstatus != 1 or job.status not in ("In Progress", "Completed", "Reported"):
			frappe.throw(_("Job order {0} has not started.").format(self.work_order))
		row = next((r for r in job.equipment if r.client_equipment == self.client_equipment), None)
		if not row:
			frappe.throw(_("{0} is not on job order {1}.").format(self.client_equipment, self.work_order))
		if self.inspector not in {i.employee for i in job.inspectors}:
			frappe.throw(_("The inspector must be on the job order team."))
		other = frappe.db.get_value(
			"Inspection Record",
			{"work_order": self.work_order, "client_equipment": self.client_equipment, "docstatus": ("<", 2),
			 "name": ("!=", self.name)},
		)
		if other:
			frappe.throw(_("{0} already has inspection record {1} on this job.").format(self.client_equipment, other))
		self.customer = job.customer
		self.inspection_type = row.inspection_type
		self.inspection_method = row.inspection_method
		self.checklist_template = self.checklist_template or row.checklist_template

	def load_template(self):
		template = frappe.get_doc("Inspection Checklist Template", self.checklist_template)
		self.set("items", [])
		for item in template.items:
			self.append(
				"items",
				{
					"section": " / ".join(filter(None, [item.section, item.sub_section])),
					"item_text": item.item_text,
					"result_type": item.result_type,
					"min_value": item.min_value,
					"max_value": item.max_value,
					"unit": item.unit,
					"is_mandatory": item.is_mandatory,
					"requires_photo": item.requires_photo,
				},
			)
		if not self.certificate_period:
			self.certificate_period = frappe.db.get_value(
				"Equipment Type", self.equipment_type, "default_certificate_period"
			) or frappe.get_cached_doc("Inspection Settings").default_certificate_period

	def check_items(self):
		leaving_draft = self.get("workflow_state") not in (None, "", "Draft")
		for row in self.items:
			row.out_of_limits = 0
			if row.result_type == "Measured Value" and row.measured_value is not None and row.result != "N/A":
				value = flt(row.measured_value)
				low = row.min_value if row.min_value is not None else None
				high = row.max_value if row.max_value is not None else None
				row.out_of_limits = int(
					(low is not None and value < flt(low)) or (high is not None and value > flt(high))
				)
			if not leaving_draft:
				continue
			missing = (
				(row.result_type == "Measured Value" and row.measured_value is None and row.result != "N/A")
				or (row.result_type == "Text" and not row.text_value)
				or (row.result_type not in ("Measured Value", "Text") and not row.result)
			)
			if row.is_mandatory and missing:
				frappe.throw(_("Check {0} ({1}) is mandatory.").format(row.idx, row.item_text))
			if row.requires_photo and not row.photo and row.result != "N/A":
				frappe.throw(_("Check {0} ({1}) needs a photo.").format(row.idx, row.item_text))

	def set_result(self):
		unsafe = any(row.out_of_limits or row.result in FAILING for row in self.items)
		self.computed_result = "Unsafe" if unsafe else "Safe"
		before = self.get_doc_before_save()
		follows_checks = before and self.result == before.result and before.result == before.computed_result
		if not self.result or follows_checks:
			self.result = self.computed_result
		if self.result != self.computed_result:
			changed = not before or before.result != self.result or before.computed_result != self.computed_result
			if changed and "Technical Manager" not in frappe.get_roles() and frappe.session.user != "Administrator":
				frappe.throw(_("Only the Technical Manager can change the result the checks give."))
			if not (self.override_reason or "").strip():
				frappe.throw(_("Write the reason for changing the result from {0} to {1}.").format(
					_(self.computed_result), _(self.result)))
		else:
			self.override_reason = None

	def check_signers(self):
		"""Inspector, reviewer and approver are three different people."""
		before = self.get_doc_before_save()
		new_state = self.get("workflow_state")
		if not before or before.get("workflow_state") == new_state or new_state not in ("Reviewed", "Approved"):
			return
		user = frappe.session.user
		inspector_user = frappe.db.get_value("Employee", self.inspector, "user_id")
		if user == inspector_user:
			frappe.throw(_("The inspector cannot review or approve their own inspection."))
		if new_state == "Approved":
			reviewers = {
				row.user for row in before.approval_signatures if row.step == "Reviewed" and not row.is_void
			}
			if user in reviewers:
				frappe.throw(_("The approver must be a different person from the reviewer."))

	def on_submit(self):
		from inspection.inspection.doctype.inspection_certificate.inspection_certificate import issue

		certificate = issue(self)
		self.db_set("certificate", certificate.name)
		frappe.db.set_value("Job Order Equipment", self._job_row_name(), "inspection_record", self.name)
		frappe.get_doc("Inspection Work Order", self.work_order).update_reported()

	def on_cancel(self):
		"""Withdrawing an approved record withdraws its certificate; the amended record reissues it."""
		self.ignore_linked_doctypes = ("Inspection Certificate", "Inspection Work Order")
		if self.certificate:
			frappe.db.set_value("Inspection Certificate", self.certificate, "status", "Withdrawn")

	def _job_row_name(self):
		return frappe.db.get_value(
			"Job Order Equipment",
			{"parent": self.work_order, "parenttype": "Inspection Work Order", "client_equipment": self.client_equipment},
		)

	def after_insert(self):
		frappe.db.set_value("Job Order Equipment", self._job_row_name(), "inspection_record", self.name)


def get_permission_query_conditions(user=None, doctype=None):
	user = user or frappe.session.user
	if own_jobs_only(user):
		return f"`tabInspection Record`.work_order in ({own_jobs_sql(user)})"


def has_permission(doc, ptype=None, user=None, debug=False):
	user = user or frappe.session.user
	return not own_jobs_only(user) or not doc.work_order or is_on_job(user, doc.work_order)
