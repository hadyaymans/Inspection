"""Phase 7: quality (2). The yearly audit plan and audits that raise nonconformities (an auditor never audits their
own work); management review with its data gathered by the system and its decisions followed up, at least every
12 months; the 3x3 risk register with quarterly indicators; yearly declarations feeding the relationships register,
which keeps a related inspector off the client's jobs and suggests another; surprise visits; the impartiality
committee; policy acknowledgement; company registrations with an expiry alert. Everything rolls back."""

import frappe
from frappe.model.workflow import apply_workflow
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, add_months, getdate, today

from inspection.tests import test_phase2, test_phase6
from inspection.tests.test_phase1 import insert, make_user
from inspection.tests.test_phase2 import GM, INSPECTOR, QM, TM, as_user

AUDITOR = "p7-auditor@example.com"
HEAD = "p7-head@example.com"
STAFF = "p7-staff@example.com"
DOC = "inspection.inspection.doctype"
YEAR = getdate(today()).year


def act(doc, user, action):
	frappe.set_user(user)
	try:
		return apply_workflow(frappe.get_doc(doc.doctype, doc.name), action)
	finally:
		frappe.set_user("Administrator")


def call(user, path, *args, **kwargs):
	return as_user(user, frappe.get_attr(f"{DOC}.{path}"), *args, **kwargs)


def notified(user, text):
	return frappe.db.exists("Notification Log", {"for_user": user, "subject": ("like", f"%{text}%")})


class TestPhase7(IntegrationTestCase):
	def setUp(self):
		test_phase2.TestPhase2.setUp(self)
		make_user(AUDITOR, "Internal Auditor", "Employee")
		make_user(HEAD, "Employee")
		make_user(STAFF, "Employee")
		self.quality = self.department("P7 Quality")
		self.operations = self.department("P7 Operations")
		self.auditor = self.employee("P7 Auditor", AUDITOR, self.quality)
		self.head = self.employee("P7 Head of Operations", HEAD, self.operations)
		self.staff = self.employee("P7 Staff", STAFF, self.operations)

	tearDown = test_phase2.TestPhase2.tearDown
	refused = test_phase6.TestPhase6.refused
	inspector = test_phase2.TestPhase2.inspector
	ordered_request = test_phase2.TestPhase2.ordered_request
	job = test_phase2.TestPhase2.job

	# ---------------------------------------------------------------- helpers
	def department(self, name):
		if not frappe.db.exists("Department", {"department_name": name}):
			insert({"doctype": "Department", "department_name": name, "company": self.company})
		return frappe.db.get_value("Department", {"department_name": name})

	def employee(self, name, user, department=None):
		return insert({"doctype": "Employee", "first_name": name, "gender": frappe.get_all("Gender", pluck="name", limit=1)[0],
					   "date_of_birth": "1990-01-01", "date_of_joining": "2020-01-01", "company": self.company,
					   "user_id": user, "department": department}).name

	def plan(self, auditor=None):
		return as_user(QM, insert, {"doctype": "Internal Audit Plan", "year": YEAR, "items": [{
			"department": self.operations, "audited_process": "Inspection", "iso_clauses": "7.1, 7.4",
			"planned_date": today(), "auditor": auditor or self.auditor, "auditee": self.head}]})

	def review(self, meeting_date, decisions=1):
		doc = as_user(QM, insert, {"doctype": "Management Review", "meeting_date": meeting_date,
								   "attendees": [{"employee": self.head}, {"attendee_name": "P7 General Manager"}]})
		for n in range(decisions):
			doc.append("decisions", {"decision": f"P7 decision {n + 1}", "responsible": self.head,
									 "due_date": add_days(meeting_date, 30)})
		if decisions:
			as_user(QM, doc.save)
		return doc

	def approve_review(self, doc):
		act(doc, QM, "Prepare")
		act(doc, GM, "Approve")
		return frappe.get_doc("Management Review", doc.name)

	def risk(self, **values):
		return as_user(QM, insert, {"doctype": "Risk", "title": "P7 Inspector under client pressure",
									"category": "Impartiality", **values})

	def declaration(self, user, employee, **values):
		return as_user(user, insert, {"doctype": "Impartiality Declaration", "employee": employee, "year": YEAR,
									  "confidentiality": 1, "impartiality": 1, "no_pressure": 1, "will_report": 1,
									  **values})

	# ---------------------------------------------------------------- internal audit
	def test_audit_plan_keeps_auditors_off_their_own_work_and_notifies(self):
		with self.assertRaisesRegex(frappe.ValidationError, "may not audit it"):
			self.plan(auditor=self.staff)
		with self.assertRaisesRegex(frappe.ValidationError, "cannot audit themselves"):
			as_user(QM, insert, {"doctype": "Internal Audit Plan", "year": YEAR, "items": [{
				"department": self.quality, "planned_date": today(), "auditor": self.head, "auditee": self.head}]})
		with self.assertRaisesRegex(frappe.ValidationError, "must fall in"):
			as_user(QM, insert, {"doctype": "Internal Audit Plan", "year": YEAR, "items": [{
				"department": self.operations, "planned_date": add_months(today(), 13), "auditor": self.auditor}]})
		plan = self.plan()
		self.assertEqual(plan.name, f"IAP-{YEAR}")
		act(plan, QM, "Prepare")
		act(plan, GM, "Approve")
		plan = frappe.get_doc("Internal Audit Plan", plan.name)
		self.assertEqual(plan.docstatus, 1)
		self.assertEqual(plan.items[0].status, "Notified")
		self.assertTrue(notified(AUDITOR, "Internal audit of"))
		self.assertTrue(notified(HEAD, "Internal audit of"))

	def test_audit_finding_becomes_a_nonconformity(self):
		plan = self.plan()
		act(plan, QM, "Prepare")
		act(plan, GM, "Approve")
		plan = frappe.get_doc("Internal Audit Plan", plan.name)
		name = call(AUDITOR, "internal_audit_plan.internal_audit_plan.make_audit", plan.name, plan.items[0].name)
		audit = frappe.get_doc("Internal Audit", name)
		clauses = [r.iso_clause for r in audit.checklist]
		self.assertEqual(clauses, ["ISO 17020:2012-7.1", "ISO 17020:2012-7.4"])
		self.assertEqual(call(AUDITOR, "internal_audit_plan.internal_audit_plan.make_audit", plan.name,
							  plan.items[0].name), name)
		audit.checklist[0].update({"result": "Conforming", "evidence": "Procedure QP-OP-001 on site"})
		audit.checklist[1].update({"result": "Nonconformity", "finding": "Two certificates without the serial number"})
		as_user(AUDITOR, audit.save)
		self.assertEqual((audit.nonconformities, audit.conforming), (1, 1))
		with self.refused(audit, frappe.ValidationError, "conclusion"):
			as_user(AUDITOR, audit.submit)
		audit.reload()
		audit.conclusion = "System effective; one nonconformity on reports."
		as_user(AUDITOR, audit.submit)
		audit.reload()
		ncr = frappe.get_doc("Nonconformity Report", audit.checklist[1].nonconformity)
		self.assertEqual((ncr.source, ncr.reference, ncr.department), ("Internal Audit", audit.name, self.operations))
		self.assertEqual(ncr.iso_clause, "ISO 17020:2012-7.4")
		self.assertEqual(ncr.raised_by, self.auditor)
		plan.reload()
		self.assertEqual((plan.items[0].status, plan.items[0].internal_audit, plan.completed), ("Done", audit.name, 100))
		other = frappe.get_doc({"doctype": "Internal Audit", "department": self.quality, "auditor": self.auditor,
								"checklist": [{"question": "Anything", "result": "Conforming"}]})
		with self.assertRaisesRegex(frappe.ValidationError, "may not audit it"):
			as_user(AUDITOR, other.insert)

	# ---------------------------------------------------------------- management review
	def test_management_review_gathers_data_and_follows_up(self):
		as_user(QM, insert, {"doctype": "Inspection Complaint", "customer": self.customer, "subject": "P7 late report",
							 "contact_email": "p7-client@example.com", "description": "late"})
		first = self.review(add_months(today(), -13))
		topics = [r.topic for r in first.inputs]
		self.assertEqual(len(topics), 15)
		self.assertIn("Complaints and appeals", topics)
		self.assertEqual(first.inputs[0].data_summary, "First management review: no earlier decisions.")
		empty = self.review(today(), decisions=0)
		act(empty, QM, "Prepare")
		with self.assertRaisesRegex(frappe.ValidationError, "at least one decision"):
			act(empty, GM, "Approve")
		frappe.delete_doc("Management Review", empty.name, force=True)
		first = self.approve_review(first)
		self.assertEqual(first.next_review_due, getdate(add_months(today(), -1)))

		from inspection.inspection.doctype.management_review.management_review import due_alerts

		due_alerts()
		self.assertTrue(notified(GM, "Management review due by"))
		self.assertTrue(notified(HEAD, "P7 decision 1"))

		second = self.review(today())
		self.assertEqual(second.previous_review, first.name)
		self.assertEqual(second.months_since_previous, 13)
		self.assertEqual(getdate(second.period_from), getdate(add_days(first.meeting_date, 1)))
		self.assertIn("1 open", second.inputs[0].data_summary)
		complaints = next(r for r in second.inputs if r.topic == "Complaints and appeals")
		self.assertTrue(complaints.data_summary.startswith("1 received"))
		second = self.approve_review(second)
		first.decisions[0].status = "Done"
		as_user(QM, first.save)
		first.reload()
		self.assertEqual((first.decisions[0].completed_on, first.open_decisions), (getdate(today()), 0))

	# ---------------------------------------------------------------- risk
	def test_risk_matrix_treatment_and_quarterly_indicator(self):
		low = self.risk(likelihood="1", impact="2")
		self.assertEqual((low.score, low.level), (2, "Low"))
		with self.assertRaisesRegex(frappe.ValidationError, "high risk needs"):
			self.risk(likelihood="3", impact="2")
		with self.assertRaisesRegex(frappe.ValidationError, "cannot simply be accepted"):
			self.risk(likelihood="3", impact="3", risk_owner=self.head, due_date=add_days(today(), 30),
					  treatment_plan="Rotate inspectors", treatment="Accept")
		with self.assertRaisesRegex(frappe.ValidationError, "opportunity is treated by"):
			self.risk(register_type="Opportunity", title="P7 New client sector", category="Operational", treatment="Reduce")
		high = self.risk(likelihood="3", impact="3", risk_owner=self.head, due_date=add_days(today(), 30),
						 treatment="Reduce", treatment_plan="Rotate inspectors every year",
						 residual_likelihood="1", residual_impact="3",
						 indicator="Complaints about impartiality", indicator_direction="Lower", target=0)
		self.assertEqual((high.score, high.level, high.residual_score), (9, "High", 3))

		from inspection.inspection.doctype.risk.risk import indicator_reminders, previous_quarter, quarter_of

		year, quarter = quarter_of(today())
		high.append("readings", {"year": year + 1, "quarter": "Q1", "value": 0})
		with self.refused(high, frappe.ValidationError, "has not started"):
			as_user(QM, high.save)
		high.reload()
		indicator_reminders()
		last_year, last_quarter = previous_quarter()
		self.assertTrue(notified(HEAD, f"Record the {last_quarter} {last_year} indicator of {high.name}"))
		high.append("readings", {"year": last_year, "quarter": last_quarter, "value": 1})
		high.append("readings", {"year": year, "quarter": quarter, "value": 0})
		as_user(QM, high.save)
		self.assertEqual([r.met for r in high.readings], ["Not Met", "Met"])
		self.assertEqual(high.last_reading, f"{quarter} {year}: 0 (Met)")

		from inspection.inspection.report.risk_matrix.risk_matrix import execute

		rows = execute({"category": "Impartiality"})[1]
		self.assertIn(high.name, rows[0]["l3"])
		self.assertIn(low.name, rows[1]["l1"])

	# ---------------------------------------------------------------- impartiality
	def test_declared_relationship_keeps_the_inspector_off_and_suggests_another(self):
		from inspection.inspection.doctype.impartiality_declaration.impartiality_declaration import pending_declaration
		from inspection.inspection.doctype.inspector_authorization.inspector_authorization import inspector_query

		self.assertEqual(as_user(INSPECTOR, pending_declaration), YEAR)
		with self.assertRaisesRegex(frappe.PermissionError, "own declaration"):
			self.declaration(INSPECTOR, self.staff)
		dec = self.declaration(INSPECTOR, self.lead, has_relationships="Yes", relationships=[{
			"party_type": "Customer", "customer": self.customer, "relationship": "Family",
			"details": "Brother works in their maintenance team"}])
		dec.will_report = 0
		as_user(INSPECTOR, dec.save)
		with self.refused(dec, frappe.ValidationError, "Tick every statement"):
			as_user(INSPECTOR, dec.submit)
		dec.reload()
		dec.will_report = 1
		as_user(INSPECTOR, dec.save)
		as_user(INSPECTOR, dec.submit)
		with self.assertRaisesRegex(frappe.ValidationError, "already has a declaration"):
			self.declaration(INSPECTOR, self.lead)
		self.assertIsNone(as_user(INSPECTOR, pending_declaration))
		tie = frappe.get_all("Inspector Conflict of Interest", filters={"declaration": dec.name},
							 fields=["employee", "customer", "relationship"])
		self.assertEqual(tie, [{"employee": self.lead, "customer": self.customer, "relationship": "Family"}])

		request = self.ordered_request()
		with self.assertRaisesRegex(frappe.ValidationError, f"Available instead: P2 Assistant"):
			self.job(request)
		listed = [r[0] for r in inspector_query("Employee", "", "name", 0, 50, {
			"date": str(getdate(self.start)), "equipment": [{"equipment_type": "P2-CRN"}], "customer": self.customer})]
		self.assertNotIn(self.lead, listed)
		self.assertIn(self.assistant, listed)
		job = self.job(request, inspectors=[{"employee": self.assistant, "team_role": "Lead"}])
		self.assertEqual(job.lead_inspector, self.assistant)

	def test_surprise_visit_and_impartiality_committee(self):
		request = self.ordered_request()
		job = self.job(request)
		with self.assertRaisesRegex(frappe.ValidationError, "cannot visit themselves"):
			as_user(QM, insert, {"doctype": "Surprise Visit", "job_order": job.name, "visited_by": self.lead,
								 "result": "Satisfactory"})
		with self.assertRaisesRegex(frappe.ValidationError, "cannot give a Satisfactory"):
			as_user(QM, insert, {"doctype": "Surprise Visit", "job_order": job.name, "visited_by": self.auditor,
								 "safety_ok": "No", "result": "Satisfactory"})
		visit = as_user(QM, insert, {"doctype": "Surprise Visit", "job_order": job.name, "visited_by": self.auditor,
									 "safety_ok": "No", "result": "Unsatisfactory", "findings": "No harness at height"})
		self.assertEqual(visit.inspector, self.lead)
		ncr = frappe.get_doc("Nonconformity Report", as_user(QM, visit.raise_nonconformity))
		self.assertEqual((ncr.source, ncr.reference, ncr.severity), ("Inspection Work", visit.name, "Major"))

		risk = self.risk(likelihood="2", impact="2")
		meeting = as_user(QM, insert, {"doctype": "Impartiality Committee Meeting", "meeting_date": today(),
									   "attendees": [{"attendee_name": "P7 External member", "organization": "Chamber"}],
									   "conclusion": "Action needed"})
		self.assertIn(risk.name, [r.risk for r in meeting.risks])
		with self.refused(meeting, frappe.ValidationError, "record the actions"):
			as_user(QM, meeting.submit)
		meeting.reload()
		meeting.append("decisions", {"decision": "Rotate inspectors on the biggest client", "responsible": self.head})
		as_user(QM, meeting.save)
		as_user(QM, meeting.submit)
		self.assertEqual(meeting.docstatus, 1)

	def test_policy_is_acknowledged_again_after_a_new_version(self):
		from inspection.inspection.doctype.policy_acknowledgement.policy_acknowledgement import pending_policies

		policy = as_user(TM, insert, {"doctype": "Quality Document", "document_type": "Policy",
									  "title": "P7 Quality policy", "content": "<p>We inspect impartially.</p>"})
		act(policy, TM, "Prepare")
		act(policy, QM, "Review")
		act(policy, GM, "Approve")
		self.assertEqual([p.name for p in as_user(STAFF, pending_policies)], [policy.name])
		self.assertEqual(as_user(AUDITOR, pending_policies)[0].title, "P7 Quality policy")
		call(STAFF, "policy_acknowledgement.policy_acknowledgement.acknowledge", policy.name)
		self.assertEqual(as_user(STAFF, pending_policies), [])

		cr = as_user(STAFF, insert, {"doctype": "Document Change Request", "quality_document": policy.name,
									 "change_type": "Revision", "reason": "P7 add confidentiality"})
		act(cr, STAFF, "Send for Approval")
		act(cr, QM, "Approve")
		new = frappe.get_doc("Quality Document", call(TM, "document_change_request.document_change_request.make_new_version", cr.name))
		act(new, TM, "Prepare")
		act(new, QM, "Review")
		act(new, GM, "Approve")
		self.assertEqual([p.name for p in as_user(STAFF, pending_policies)], [new.name])

		from inspection.inspection.report.staff_declarations.staff_declarations import execute

		rows = {r["employee"]: r for r in execute({"department": self.operations})[1]}
		self.assertEqual(rows[self.staff]["unread"], new.doc_code)
		self.assertIsNone(rows[self.staff]["declaration"])

	def test_company_registration_expiry_alert(self):
		with self.assertRaisesRegex(frappe.ValidationError, "after the issue date"):
			as_user(GM, insert, {"doctype": "Company Registration", "registration_type": "Commercial Register",
								 "registration_no": "P7-CR-0", "issue_date": today(), "expiry_date": add_days(today(), -1)})
		cr = as_user(GM, insert, {"doctype": "Company Registration", "registration_type": "Commercial Register",
								  "registration_no": "P7-CR-1", "issue_date": add_months(today(), -11),
								  "expiry_date": add_days(today(), 30), "responsible": self.head})
		self.assertEqual(cr.status, "Expiring Soon")
		far = as_user(GM, insert, {"doctype": "Company Registration", "registration_type": "Municipality License",
								   "registration_no": "P7-ML-1", "expiry_date": add_months(today(), 10)})
		self.assertEqual(far.status, "Valid")
		frappe.db.set_value("Company Registration", far.name, "expiry_date", add_days(today(), -1))

		from inspection.inspection.doctype.company_registration.company_registration import expiry_alerts

		expiry_alerts()
		self.assertTrue(notified(GM, "P7-CR-1 expires on"))
		self.assertTrue(notified(HEAD, "P7-CR-1 expires on"))
		self.assertEqual(frappe.db.get_value("Company Registration", far.name, "status"), "Expired")
		self.assertTrue(notified(QM, "P7-ML-1 expired on"))
