"""Nonconformity Report (ISO/IEC 17020 8.7). Open -> Action Raised -> Closed. It closes by itself when its
corrective action is verified effective, or by hand when no corrective action is needed (with the reason)."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, today


class NonconformityReport(Document):
	def validate(self):
		if not self.raised_by:
			self.raised_by = frappe.db.get_value("Employee", {"user_id": self.owner}, "name")
		if self.source == "Complaint" and not self.complaint:
			frappe.throw(_("Pick the complaint this nonconformity comes from."))
		if self.status == "Closed" and self.capa_required:
			state = frappe.db.get_value("Corrective Action", self.corrective_action, "status") if self.corrective_action else None
			if state != "Closed":
				frappe.throw(_("The corrective action must be verified effective before the nonconformity closes."))

	@frappe.whitelist()
	def make_corrective_action(self, responsible=None, due_date=None):
		self.check_permission("write")
		if self.corrective_action:
			return self.corrective_action
		if not self.capa_required:
			frappe.throw(_("This nonconformity is marked as needing no corrective action."))
		capa = frappe.get_doc({
			"doctype": "Corrective Action",
			"action_type": "Corrective",
			"title": self.title,
			"nonconformity": self.name,
			"problem": self.description,
			"responsible": responsible or self.raised_by,
			"due_date": due_date or add_days(today(), 30),
		})
		capa.insert()
		self.db_set({"corrective_action": capa.name, "status": "Action Raised"})
		return capa.name

	@frappe.whitelist()
	def close(self):
		self.check_permission("write")
		if self.capa_required:
			frappe.throw(_("This nonconformity closes when its corrective action is verified effective."))
		if not self.no_capa_reason:
			frappe.throw(_("Write why no corrective action is needed."))
		self.status = "Closed"
		self.closed_on = today()
		self.save()
		return self.status
