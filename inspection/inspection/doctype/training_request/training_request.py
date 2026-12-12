"""Training Request: the line manager asks, HR (or the General Manager) approves through the workflow."""

import frappe
from frappe.model.document import Document


class TrainingRequest(Document):
	editable_after_signing = ("status", "training_event")

	def validate(self):
		state = self.workflow_state or "Draft"
		if self.status != "Attended":
			self.status = state if state in ("Draft", "Pending Approval", "Approved", "Rejected") else self.status
