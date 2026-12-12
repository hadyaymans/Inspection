"""Impartiality Committee Meeting: the impartiality risks reviewed, the committee's conclusion, and the actions it
asks for, followed up like management review decisions."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import today


class ImpartialityCommitteeMeeting(Document):
	def before_insert(self):
		if not self.risks:
			self.get_risks()

	def before_submit(self):
		if not self.conclusion:
			frappe.throw(_("Record the committee's conclusion."))
		if self.conclusion == "Action needed" and not self.decisions:
			frappe.throw(_("The committee found action is needed: record the actions."))

	def before_update_after_submit(self):
		for d in self.decisions:
			if d.status == "Done" and not d.completed_on:
				d.completed_on = today()

	@frappe.whitelist()
	def get_risks(self):
		"""Every open impartiality risk, for the committee to review."""
		have = {r.risk for r in self.risks}
		for name in frappe.get_all("Risk", filters={"category": "Impartiality", "status": ("!=", "Closed")}, pluck="name"):
			if name not in have:
				self.append("risks", {"risk": name})
