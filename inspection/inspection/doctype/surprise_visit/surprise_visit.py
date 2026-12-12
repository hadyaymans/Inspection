"""Surprise Visit (ISO/IEC 17020 6.1.8, 6.1.9): an unannounced look at an inspector at work. The visitor may not be
the inspector visited. An unsatisfactory visit needs findings and can raise a nonconformity."""

import frappe
from frappe import _
from frappe.model.document import Document

CHECKS = ("follows_procedure", "equipment_ok", "safety_ok", "records_ok", "conduct_ok")


class SurpriseVisit(Document):
	def before_validate(self):
		if self.job_order and not self.inspector:
			self.inspector = frappe.db.get_value("Inspection Work Order", self.job_order, "lead_inspector")

	def validate(self):
		if self.visited_by == self.inspector:
			frappe.throw(_("An inspector cannot visit themselves: someone else does the surprise visit."))
		if self.job_order:
			team = frappe.get_all("Job Order Inspector", filters={"parent": self.job_order}, pluck="employee")
			if self.inspector not in team:
				frappe.throw(_("{0} is not on job order {1}.").format(self.inspector_name or self.inspector, self.job_order))
		if any(self.get(c) == "No" for c in CHECKS) and self.result == "Satisfactory":
			frappe.throw(_("A check answered No cannot give a Satisfactory result."))
		if self.result in ("Needs Improvement", "Unsatisfactory") and not self.findings:
			frappe.throw(_("Write the findings."))

	@frappe.whitelist()
	def raise_nonconformity(self):
		self.check_permission("write")
		if self.nonconformity:
			return self.nonconformity
		if self.result != "Unsatisfactory":
			frappe.throw(_("Only an unsatisfactory visit raises a nonconformity."))
		ncr = frappe.get_doc({
			"doctype": "Nonconformity Report",
			"title": _("Surprise visit {0}: {1}").format(self.name, self.inspector_name),
			"source": "Inspection Work",
			"reference": self.name,
			"raised_by": self.visited_by,
			"severity": "Major",
			"description": self.findings,
		}).insert()
		self.db_set("nonconformity", ncr.name)
		return ncr.name
