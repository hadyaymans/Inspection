"""Inspection Complaint: complaint / appeal (ISO/IEC 17020 7.5, 7.6).

Open -> Acknowledged (e-mail to the client) -> Under Investigation (an investigator is named) -> Responded
(findings + response e-mailed) -> Closed (only once the client is satisfied, and any nonconformity raised from
it is closed).

Nobody the complaint is about investigates it: the inspectors of the job order or certificate are added to the
people concerned by the system, and the investigator must not be one of them.
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import today

STEPS = ("Open", "Acknowledged", "Under Investigation", "Responded", "Closed")


class InspectionComplaint(Document):
	def validate(self):
		self.add_job_inspectors()
		self.check_investigator()
		if self.investigator and self.status == "Acknowledged":
			self.status = "Under Investigation"
		if self.client_satisfied and STEPS.index(self.status) < STEPS.index("Responded"):
			frappe.throw(_("Send the response to the client before recording that they are satisfied."))
		if self.status == "Closed" and not self.client_satisfied:
			frappe.throw(_("A complaint is closed only when the client is satisfied."))

	def add_job_inspectors(self):
		job = self.job_order
		if not job and self.certificate:
			job = frappe.db.get_value("Inspection Certificate", self.certificate, "work_order")
			if job:
				self.job_order = job
		if not job:
			return
		listed = {p.employee for p in self.parties}
		for row in frappe.get_all("Job Order Inspector", {"parent": job, "parenttype": "Inspection Work Order"},
								  ["employee", "team_role"]):
			if row.employee not in listed:
				self.append("parties", {"employee": row.employee,
										"involvement": _("{0} inspector on job order {1}").format(_(row.team_role or "Lead"), job)})
				listed.add(row.employee)

	def check_investigator(self):
		if not self.investigator:
			return
		if self.investigator in {p.employee for p in self.parties}:
			frappe.throw(
				_("{0} is concerned by this complaint and cannot investigate it. Name someone else.").format(
					self.investigator_name or self.investigator
				)
			)

	# ------------------------------------------------------------------ steps
	def mail(self, subject, message):
		frappe.sendmail(
			recipients=[self.contact_email],
			subject=subject,
			message=message,
			reference_doctype=self.doctype,
			reference_name=self.name,
		)

	@frappe.whitelist()
	def acknowledge(self):
		self.check_permission("write")
		if self.status != "Open":
			frappe.throw(_("This {0} was already acknowledged.").format(_(self.case_type).lower()))
		self.status = "Acknowledged"
		self.acknowledged_on = today()
		self.save()
		self.mail(
			_("We received your {0} {1}").format(_(self.case_type).lower(), self.name),
			_("<p>Dear {0},</p><p>We received your {1} <b>{2}</b> about \"{3}\" on {4}. It will be investigated by "
			  "someone who was not involved, and we will reply to you in writing.</p><p>Quality Department</p>").format(
				self.contact_person or self.customer, _(self.case_type).lower(), self.name, self.subject,
				frappe.utils.formatdate(self.received_on)),
		)
		return self.status

	@frappe.whitelist()
	def raise_nonconformity(self):
		self.check_permission("write")
		if self.nonconformity:
			return self.nonconformity
		if self.justified != "Justified":
			frappe.throw(_("Record the finding as Justified first."))
		ncr = frappe.get_doc({
			"doctype": "Nonconformity Report",
			"title": self.subject,
			"source": "Complaint",
			"complaint": self.name,
			"reference": self.job_order or self.certificate,
			"severity": "Major" if self.case_type == "Appeal" else "Minor",
			"description": self.findings or self.description,
		}).insert()
		self.db_set("nonconformity", ncr.name)
		return ncr.name

	@frappe.whitelist()
	def send_response(self):
		self.check_permission("write")
		if self.status != "Under Investigation":
			frappe.throw(_("Name an investigator and investigate before responding."))
		missing = [label for field, label in (("findings", _("Investigation Findings")), ("justified", _("Finding")),
											  ("response", _("Response to the Client"))) if not self.get(field)]
		if missing:
			frappe.throw(_("Fill {0} first.").format(", ".join(missing)))
		self.status = "Responded"
		self.responded_on = today()
		self.save()
		self.mail(
			_("Our reply to your {0} {1}").format(_(self.case_type).lower(), self.name),
			_("<p>Dear {0},</p><p>{1}</p><p>Please tell us whether this resolves your {2}.</p>"
			  "<p>Quality Department</p>").format(
				self.contact_person or self.customer, frappe.utils.escape_html(self.response).replace("\n", "<br>"),
				_(self.case_type).lower()),
		)
		return self.status

	@frappe.whitelist()
	def close(self):
		self.check_permission("write")
		if self.status != "Responded":
			frappe.throw(_("Respond to the client before closing."))
		if not self.client_satisfied:
			frappe.throw(_("A complaint is closed only when the client is satisfied."))
		if self.nonconformity and frappe.db.get_value("Nonconformity Report", self.nonconformity, "status") != "Closed":
			frappe.throw(_("Close nonconformity {0} (and its corrective action) first.").format(self.nonconformity))
		self.status = "Closed"
		self.closed_on = today()
		self.save()
		self.mail(
			_("Your {0} {1} is closed").format(_(self.case_type).lower(), self.name),
			_("<p>Dear {0},</p><p>Thank you for confirming that your {1} <b>{2}</b> is resolved. It is now closed.</p>"
			  "<p>Quality Department</p>").format(self.contact_person or self.customer, _(self.case_type).lower(), self.name),
		)
		return self.status
