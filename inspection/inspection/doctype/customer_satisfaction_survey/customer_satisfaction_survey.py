"""Customer satisfaction survey: five questions scored 1 to 5. A score below Inspection Settings › Dissatisfied
Below (60 % by default) alerts the Quality Manager, who may turn it into a complaint."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt

QUESTIONS = (
	"The inspection was done on the agreed date",
	"The inspector was professional and followed the site's safety rules",
	"The certificate or report was clear and arrived on time",
	"Your questions and requests were answered quickly",
	"Overall, you are satisfied with our service",
)


def threshold():
	return flt(frappe.db.get_single_value("Inspection Settings", "survey_dissatisfied_below")) or 60


class CustomerSatisfactionSurvey(Document):
	def onload(self):
		if self.is_new() and not self.answers:
			self.set_questions()

	def before_validate(self):
		if not self.answers:
			self.set_questions()

	def set_questions(self):
		for q in QUESTIONS:
			self.append("answers", {"question": q})

	def validate(self):
		for row in self.answers:
			if not 1 <= cint(row.score) <= 5:
				frappe.throw(_("Row {0}: give a score from 1 to 5.").format(row.idx))
		self.average_score = flt(sum(cint(r.score) for r in self.answers) * 20.0 / len(self.answers), 1)
		self.result = (
			"Dissatisfied" if self.average_score < threshold() else "Satisfied" if self.average_score >= 80 else "Neutral"
		)

	def on_update(self):
		before = self.get_doc_before_save()
		if self.result == "Dissatisfied" and (not before or before.result != "Dissatisfied"):
			from inspection.inspection.doctype.corrective_action.corrective_action import notify_role

			notify_role("Quality Manager", _("{0} is dissatisfied: survey {1} scored {2}%").format(
				self.customer, self.name, self.average_score), self.doctype, self.name)


@frappe.whitelist()
def get_questions():
	"""The survey's questions, so a new form shows them before the first save."""
	return list(QUESTIONS)


@frappe.whitelist()
def make_complaint(name):
	survey = frappe.get_doc("Customer Satisfaction Survey", name)
	survey.check_permission("read")
	if survey.complaint:
		return survey.complaint
	low = [f"- {r.question}: {r.score}/5 {r.remark or ''}" for r in survey.answers if cint(r.score) <= 2]
	email = frappe.db.get_value("Customer", survey.customer, "email_id")
	doc = frappe.get_doc({
		"doctype": "Inspection Complaint",
		"case_type": "Complaint",
		"customer": survey.customer,
		"contact_person": survey.contact_person,
		"contact_email": email,
		"job_order": survey.job_order,
		"subject": _("Low satisfaction score in survey {0}").format(survey.name),
		"description": "\n".join([survey.comments or "", *low]).strip() or survey.name,
	})
	if not email:
		doc.flags.ignore_mandatory = True
	doc.insert()
	survey.db_set("complaint", doc.name)
	return doc.name
