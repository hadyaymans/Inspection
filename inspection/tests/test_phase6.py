"""Phase 6: quality (1). Controlled documents with codes, issue/revision, three-person sign-off, distribution and
withdrawal; change requests; the records register; complaints with the BR's example (complaint -> investigation ->
nonconformity -> corrective action -> 3 follow-ups -> effective -> closed); satisfaction surveys. Everything rolls
back."""

from contextlib import contextmanager

import frappe
from frappe.model.workflow import apply_workflow
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, add_months, add_years, today

from inspection.tests import test_phase2
from inspection.tests.test_phase1 import insert, make_user
from inspection.tests.test_phase2 import GM, QM, TM, as_user

ADMIN = "p6-admin@example.com"
STAFF = "p6-staff@example.com"
QM2 = "p6-quality2@example.com"
DOC = "inspection.inspection.doctype"


def act(doc, user, action):
	frappe.set_user(user)
	try:
		return apply_workflow(frappe.get_doc(doc.doctype, doc.name), action)
	finally:
		frappe.set_user("Administrator")


def call(user, path, *args, **kwargs):
	return as_user(user, frappe.get_attr(f"{DOC}.{path}"), *args, **kwargs)


class TestPhase6(IntegrationTestCase):
	def setUp(self):
		test_phase2.TestPhase2.setUp(self)
		make_user(ADMIN, "Admin Officer", "Employee")
		make_user(STAFF, "Employee")
		make_user(QM2, "Quality Manager", "Employee")
		frappe.flags.mute_emails = False
		if not frappe.db.exists("Department", {"department_name": "P6 Quality"}):
			insert({"doctype": "Department", "department_name": "P6 Quality", "company": self.company})
		self.department = frappe.db.get_value("Department", {"department_name": "P6 Quality"})
		frappe.db.set_value("Department", self.department, "short_code", "PQ6")
		self.staff = self.employee("P6 Staff", STAFF)
		self.qm2 = self.employee("P6 Second Quality", QM2)

	tearDown = test_phase2.TestPhase2.tearDown
	inspector = test_phase2.TestPhase2.inspector
	ordered_request = test_phase2.TestPhase2.ordered_request
	job = test_phase2.TestPhase2.job

	# ---------------------------------------------------------------- helpers
	@contextmanager
	def refused(self, doc, exc, regex=None):
		"""Expect a refusal; then put back the timestamp the failed save moved, as a reloaded form would."""
		modified = doc.modified
		with (self.assertRaisesRegex(exc, regex) if regex else self.assertRaises(exc)):
			yield
		doc.modified = modified

	def employee(self, name, user):
		return insert({"doctype": "Employee", "first_name": name, "gender": frappe.get_all("Gender", pluck="name", limit=1)[0],
					   "date_of_birth": "1990-01-01", "date_of_joining": "2020-01-01", "company": self.company,
					   "user_id": user}).name

	def draft(self, title="P6 Control of records", **values):
		return as_user(TM, insert, {"doctype": "Quality Document", "document_type": "Procedure",
									"department": self.department, "title": title, **values})

	def approve(self, doc):
		act(doc, TM, "Prepare")
		act(doc, QM, "Review")
		act(doc, GM, "Approve")
		return frappe.get_doc("Quality Document", doc.name)

	def distribute(self, doc, *holders):
		doc = frappe.get_doc("Quality Document", doc.name)
		for h in holders:
			doc.append("distribution", {"holder": h, "copy_no": str(len(doc.distribution) + 1)})
		as_user(QM, doc.save)
		return frappe.get_doc("Quality Document", doc.name)

	def change_request(self, doc, change_type="Revision", user=STAFF):
		cr = as_user(user, insert, {"doctype": "Document Change Request", "quality_document": doc.name,
									"change_type": change_type, "reason": "P6 the form changed"})
		act(cr, user, "Send for Approval")
		act(cr, QM, "Approve")
		return frappe.get_doc("Document Change Request", cr.name)

	# ---------------------------------------------------------------- controlled documents
	def test_code_issue_revision_and_three_signers(self):
		doc = self.draft()
		self.assertEqual(doc.doc_code, "QP-PQ6-001")
		self.assertEqual(doc.issue_revision, "01/00")
		self.assertEqual(doc.name, "QP-PQ6-001-01-00")
		second = self.draft("P6 Control of documents")
		self.assertEqual(second.doc_code, "QP-PQ6-002")
		form = as_user(TM, insert, {"doctype": "Quality Document", "document_type": "Form", "title": "P6 Form"})
		self.assertTrue(form.doc_code.startswith("QF-"))

		act(doc, TM, "Prepare")
		with self.assertRaises(frappe.ValidationError):  # the preparer (and owner) cannot review
			act(doc, TM, "Review")
		act(doc, QM, "Review")
		with self.assertRaises(frappe.ValidationError):  # the reviewer cannot approve too
			act(doc, QM, "Approve")
		act(doc, GM, "Approve")
		doc.reload()
		self.assertEqual(doc.document_status, "Current")
		self.assertEqual(str(doc.next_review_date), str(add_months(today(), 12)))
		signers = [(r.step, r.user) for r in doc.approval_signatures if not r.is_void]
		self.assertEqual(signers, [("Prepared", TM), ("Reviewed", QM), ("Approved", GM)])

	def test_distribution_only_of_the_current_version(self):
		doc = self.draft()
		doc.append("distribution", {"holder": self.staff})
		with self.refused(doc, frappe.ValidationError):  # a draft is not distributed
			as_user(TM, doc.save)
		doc = self.approve(self.draft())
		doc = self.distribute(doc, self.staff, self.qm2)
		row = doc.distribution[0]
		with self.assertRaises(frappe.PermissionError):  # someone else's copy
			call(ADMIN, "quality_document.quality_document.acknowledge_receipt", doc.name, row.name)
		call(STAFF, "quality_document.quality_document.acknowledge_receipt", doc.name, row.name)
		self.assertEqual(str(frappe.db.get_value("Quality Document Distribution", row.name, "received_on")), today())

	def test_revision_through_a_change_request_supersedes_and_withdraws_copies(self):
		v1 = self.distribute(self.approve(self.draft()), self.staff)
		with self.assertRaises(frappe.ValidationError):  # a new version without a change request
			as_user(TM, insert, {"doctype": "Quality Document", "document_type": "Procedure", "department": self.department,
								 "title": "P6 sneaky", "doc_code": v1.doc_code, "revision_no": 1})
		cr = self.change_request(v1)
		self.assertEqual(cr.status, "Approved")
		name = call(TM, "document_change_request.document_change_request.make_new_version", cr.name)
		v2 = frappe.get_doc("Quality Document", name)
		self.assertEqual((v2.doc_code, v2.issue_revision), (v1.doc_code, "01/01"))
		self.assertFalse(v2.distribution)
		self.approve(v2)

		v1.reload()
		self.assertEqual(v1.document_status, "Superseded")
		self.assertEqual(str(v1.distribution[0].withdrawn_on), today())
		self.assertEqual(str(v1.archive_until), str(add_years(today(), 5)))
		self.assertEqual(frappe.db.get_value("Document Change Request", cr.name, "status"), "Implemented")
		with self.assertRaises(frappe.ValidationError):  # the superseded version cannot be distributed
			self.distribute(v1, self.qm2)
		with self.assertRaises(frappe.ValidationError):  # nor changed again
			self.change_request(v1)

		cr2 = self.change_request(frappe.get_doc("Quality Document", v2.name), "New Issue")
		v3 = frappe.get_doc("Quality Document",
							call(TM, "document_change_request.document_change_request.make_new_version", cr2.name))
		self.assertEqual(v3.issue_revision, "02/00")
		with self.assertRaises(frappe.ValidationError):  # one request, one version
			as_user(TM, insert, {"doctype": "Quality Document", "document_type": "Procedure",
								 "department": self.department, "title": "P6 again", "doc_code": v1.doc_code,
								 "issue_no": 3, "change_request": cr2.name})

	def test_withdrawn_document_is_archived_and_not_distributed(self):
		doc = self.distribute(self.approve(self.draft()), self.staff)
		cr = self.change_request(doc, "Withdraw")
		call(QM, "document_change_request.document_change_request.withdraw_document", cr.name)
		doc.reload()
		self.assertEqual((doc.docstatus, doc.document_status), (2, "Obsolete"))
		self.assertEqual(str(doc.archive_until), str(add_years(today(), 5)))
		self.assertTrue(doc.distribution[0].withdrawn_on)
		doc.append("distribution", {"holder": self.qm2})
		with self.refused(doc, frappe.ValidationError):  # the BR's acceptance test
			as_user(QM, doc.save)

	def test_periodic_review_and_reminder(self):
		doc = self.approve(self.draft())
		frappe.db.set_value("Quality Document", doc.name, "next_review_date", add_days(today(), 10))
		call("Administrator", "quality_document.quality_document.review_reminders")
		self.assertTrue(frappe.db.exists("Notification Log", {"for_user": QM, "document_name": doc.name}))
		with self.assertRaises(frappe.PermissionError):
			call(STAFF, "quality_document.quality_document.mark_reviewed", doc.name)
		call(QM, "quality_document.quality_document.mark_reviewed", doc.name, "Still fits")
		self.assertEqual(str(frappe.db.get_value("Quality Document", doc.name, "next_review_date")),
						 str(add_months(today(), 12)))
		from inspection.inspection.report.document_master_list.document_master_list import execute

		rows = execute({"department": self.department})[1]
		self.assertEqual([r.name for r in rows], [doc.name])
		self.assertEqual(rows[0].review, "On time")

	# ---------------------------------------------------------------- records register
	def test_records_register_defaults_are_editable(self):
		rec = frappe.get_doc("Record Type", "Inspection certificates and reports")
		self.assertEqual((rec.retention_years, rec.custodian), (10, "Technical Manager"))
		self.assertEqual(frappe.db.get_value("Record Type", "Complaints and appeals", "retention_years"), 5)
		self.assertEqual(frappe.db.get_value("Record Type", "Employee files", "retention_starts"), "The employee leaving")
		rec.retention_years = 12
		as_user(QM, rec.save)
		rec.retention_years = 0
		with self.refused(rec, frappe.ValidationError):
			as_user(QM, rec.save)
		with self.assertRaises(frappe.PermissionError):
			as_user(STAFF, frappe.get_doc("Record Type", "Complaints and appeals").save)

	# ---------------------------------------------------------------- the BR's example
	def test_complaint_to_effective_corrective_action(self):
		job = self.job(self.ordered_request())
		complaint = as_user(QM, insert, {
			"doctype": "Inspection Complaint", "customer": self.customer, "contact_person": "P6 Plant manager",
			"contact_email": "p6-client@example.com", "channel": "E-mail", "job_order": job.name,
			"subject": "Certificate arrived late", "description": "The crane certificate came a week after the visit.",
		})
		self.assertIn(self.lead, [p.employee for p in complaint.parties])  # the job's inspector, added by the system

		as_user(QM, complaint.acknowledge)
		self.assertEqual(complaint.status, "Acknowledged")
		complaint.investigator = self.lead
		with self.refused(complaint, frappe.ValidationError):  # the person complained about does not investigate
			as_user(QM, complaint.save)
		complaint.investigator = self.qm2
		as_user(QM, complaint.save)
		self.assertEqual(complaint.status, "Under Investigation")
		with self.refused(complaint, frappe.ValidationError):  # no findings yet
			as_user(QM, complaint.send_response)

		complaint.update({"justified": "Justified", "findings": "The report waited 5 days for review.",
						  "response": "You are right. We have changed how reports are reviewed."})
		as_user(QM, complaint.save)
		ncr = frappe.get_doc("Nonconformity Report", as_user(QM, complaint.raise_nonconformity))
		self.assertEqual((ncr.source, ncr.complaint), ("Complaint", complaint.name))
		complaint.reload()
		as_user(QM, complaint.send_response)
		with self.refused(complaint, frappe.ValidationError):  # the client has not said they are satisfied
			as_user(QM, complaint.close)
		complaint.update({"client_satisfied": 1, "satisfaction_note": "Phone call with the plant manager"})
		as_user(QM, complaint.save)
		with self.refused(complaint, frappe.ValidationError):  # the nonconformity is still open
			as_user(QM, complaint.close)

		capa = frappe.get_doc("Corrective Action", as_user(QM, ncr.make_corrective_action, self.staff))
		self.assertEqual(frappe.db.get_value("Nonconformity Report", ncr.name, "status"), "Action Raised")
		capa.update({"root_cause": "One reviewer for all reports", "action_plan": "Two reviewers; daily review list"})
		for days, state in ((20, "On Track"), (12, "On Track"), (5, "Completed")):
			capa.append("follow_ups", {"follow_up_date": add_days(today(), -days), "done_by": self.qm2,
									   "progress": f"Follow-up {days}", "state": state})
		as_user(QM, capa.save)
		self.assertEqual(capa.status, "Pending Verification")
		capa.update({"effectiveness_result": "Effective", "verified_by": self.staff, "verified_on": today(),
					 "effectiveness_evidence": "No late report for 4 weeks"})
		with self.refused(capa, frappe.ValidationError):  # the person responsible cannot verify
			as_user(QM, capa.save)
		capa.verified_by = self.qm2
		as_user(QM, capa.save)
		self.assertEqual(capa.status, "Closed")
		self.assertEqual(frappe.db.get_value("Nonconformity Report", ncr.name, "status"), "Closed")

		complaint.reload()
		as_user(QM, complaint.close)
		self.assertEqual(complaint.status, "Closed")
		mails = frappe.get_all("Email Queue", {"reference_doctype": "Inspection Complaint", "reference_name": complaint.name},
							   pluck="name")
		self.assertEqual(len(mails), 3)  # received, reply, closed

	def test_ineffective_action_opens_a_follow_on(self):
		ncr = as_user(QM, insert, {"doctype": "Nonconformity Report", "title": "P6 wrong standard",
								   "source": "Internal Audit", "severity": "Major", "description": "Old edition used"})
		capa = frappe.get_doc("Corrective Action", as_user(QM, ncr.make_corrective_action, self.staff))
		capa.update({"root_cause": "No update list", "action_plan": "Subscribe", "effectiveness_result": "Not Effective",
					 "verified_by": self.qm2, "verified_on": today()})
		with self.refused(capa, frappe.ValidationError):  # nothing completed yet
			as_user(QM, capa.save)
		capa.append("follow_ups", {"follow_up_date": today(), "progress": "Done", "state": "Completed"})
		as_user(QM, capa.save)
		self.assertEqual(capa.status, "Not Effective")
		self.assertEqual(frappe.db.get_value("Nonconformity Report", ncr.name, "status"), "Action Raised")
		new = as_user(QM, capa.make_follow_on_action)
		self.assertEqual(frappe.db.get_value("Nonconformity Report", ncr.name, "corrective_action"), new)
		frappe.db.set_value("Corrective Action", new, "due_date", add_days(today(), -1))
		call("Administrator", "corrective_action.corrective_action.overdue_alerts")
		self.assertTrue(frappe.db.exists("Notification Log", {"for_user": STAFF, "document_name": new}))

		no_capa = as_user(QM, insert, {"doctype": "Nonconformity Report", "title": "P6 typo", "source": "Other",
									   "severity": "Minor", "description": "Typo on a form", "capa_required": 0,
									   "no_capa_reason": "Corrected on the spot"})
		as_user(QM, no_capa.close)
		self.assertEqual(no_capa.status, "Closed")

	def test_dissatisfied_survey_alerts_and_becomes_a_complaint(self):
		survey = frappe.get_doc({"doctype": "Customer Satisfaction Survey", "customer": self.customer})
		survey.set_questions()
		for row, score in zip(survey.answers, (2, 3, 1, 3, 2), strict=True):
			row.score = score
		as_user(ADMIN, survey.insert)
		self.assertEqual((survey.average_score, survey.result), (44.0, "Dissatisfied"))
		self.assertTrue(frappe.db.exists("Notification Log", {"for_user": QM, "document_name": survey.name}))
		name = call(QM, "customer_satisfaction_survey.customer_satisfaction_survey.make_complaint", survey.name)
		self.assertEqual(frappe.db.get_value("Inspection Complaint", name, "contact_email"), "p2-client@example.com")
		survey.answers[0].score = 7
		with self.refused(survey, frappe.ValidationError):
			as_user(ADMIN, survey.save)
		happy = frappe.get_doc({"doctype": "Customer Satisfaction Survey", "customer": self.customer})
		happy.set_questions()
		for row in happy.answers:
			row.score = 5
		as_user(ADMIN, happy.insert)
		self.assertEqual(happy.result, "Satisfied")
