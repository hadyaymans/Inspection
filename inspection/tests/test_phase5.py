"""Phase 5: people and competence. The BR's acceptance test: a new hire is trained, qualified and authorized,
and only then shows in scheduling; an expired authorization, approved leave or a relieved inspector blocks the
assignment. Training requests, the annual plan and training effectiveness are tested too. Everything rolls back."""

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, add_months, add_to_date, getdate, now_datetime, today

from inspection.inspection.doctype.inspector_authorization.inspector_authorization import (
	authorization_expiry_alerts,
	inspector_query,
	is_authorized,
)
from inspection.inspection.doctype.inspector_qualification.inspector_qualification import qualify
from inspection.tests import test_phase2
from inspection.tests.test_phase1 import insert, make_user
from inspection.tests.test_phase2 import GM, TM, as_user
from inspection.tests.test_phase4 import act

HR = "p5-hr@example.com"
SUPERVISOR = "p5-supervisor@example.com"


def query(date=None, equipment_types=("P2-CRN",)):
	return [r[0] for r in inspector_query("Employee", "", "name", 0, 50,
										  {"date": date or today(), "equipment": [{"equipment_type": e} for e in equipment_types]})]


class TestPhase5(IntegrationTestCase):
	def setUp(self):
		test_phase2.TestPhase2.setUp(self)
		make_user(HR, "HR Manager")
		make_user(SUPERVISOR, "Senior Inspection Engineer")
		self.program = self.training_program("P5 Overhead crane inspection")
		self.supervisor = self.new_employee("P5 Supervisor", SUPERVISOR, is_inspector=1)
		if not frappe.db.exists("Equipment Type", "P5-FRK"):
			insert({"doctype": "Equipment Type", "type_code": "P5-FRK", "type_name": "P5 Forklift",
					"equipment_category": "P2 Lifting", "service_item": "P2-SVC", "default_certificate_period": "12"})

	tearDown = test_phase2.TestPhase2.tearDown
	inspector = test_phase2.TestPhase2.inspector
	ordered_request = test_phase2.TestPhase2.ordered_request
	job = test_phase2.TestPhase2.job

	# ---------------------------------------------------------------- helpers
	def new_employee(self, name, user=None, **values):
		return insert({"doctype": "Employee", "first_name": name, "gender": frappe.get_all("Gender", pluck="name", limit=1)[0],
					   "date_of_birth": "1995-01-01", "date_of_joining": add_months(today(), -3), "company": self.company,
					   "user_id": user, **values}).name

	def training_program(self, name):
		if not frappe.db.exists("Training Program", name):
			insert({"doctype": "Training Program", "training_program": name, "description": name})
		return name

	def training_event(self, employees, attendance="Present", program=None, days_ago=10, submit=True):
		frappe.flags.mute_emails = True
		try:
			start = add_to_date(now_datetime(), days=-days_ago)
			doc = insert({"doctype": "Training Event", "event_name": f"P5 {frappe.generate_hash(length=6)}",
						  "training_program": program or self.program, "event_status": "Completed",
						  "type": "Workshop", "start_time": start, "end_time": add_to_date(start, hours=6),
						  "introduction": "Orientation", "company": self.company, "location": "Head office",
						  "employees": [{"employee": e, "attendance": attendance} for e in employees]})
			if submit:
				doc.submit()
			return doc
		finally:
			frappe.flags.mute_emails = False

	def qualification(self, employee, scores=(85, 90), recommendation="Qualify", event=None, **values):
		return insert({
			"doctype": "Inspector Qualification", "employee": employee, "inspector_category": "Senior",
			"supervisor": self.supervisor, "scope": [{"equipment_type": "P2-CRN"}],
			"orientation": [{"training_event": event, "evaluation": "Satisfactory"}] if event else [],
			"supervised_work": [{"activity": "Crane periodic inspection under supervision", "work_date": today(),
								 "score": s} for s in scores],
			"recommendation": recommendation, **values,
		})

	def authorize(self, employee, valid_to=None):
		insert({"doctype": "Inspector Competency", "employee": employee, "issue_date": add_days(today(), -30),
				"expiry_date": add_months(today(), 12), "equipment_type": "P2-CRN"})
		auth = as_user(TM, insert, {"doctype": "Inspector Authorization", "employee": employee,
			"inspector_category": "Senior", "valid_from": today(), "valid_to": valid_to or add_months(today(), 6),
			"scope": [{"equipment_type": "P2-CRN"}]})
		act(auth, TM, "Prepare")
		act(auth, GM, "Approve")
		return frappe.get_doc("Inspector Authorization", auth.name)

	# ================================================================ the BR example, end to end
	def test_new_hire_shows_in_scheduling_only_after_authorization(self):
		hire = self.new_employee("P5 New Hire")
		self.assertNotIn(hire, query())

		event = self.training_event([hire])
		qual = self.qualification(hire, event=event.name)
		self.assertEqual(qual.average_score, 87.5)
		self.assertEqual(qual.score_band, "76-100%")
		qual.submit()
		self.assertEqual(qual.status, "Qualified")
		self.assertEqual(frappe.db.get_value("Employee", hire, "is_inspector"), 1)
		self.assertNotIn(hire, query())  # qualified, but not authorized yet

		self.authorize(hire)
		self.assertTrue(is_authorized(hire, "P2-CRN"))
		self.assertIn(hire, query())
		self.assertNotIn(hire, query(equipment_types=("P5-FRK",)))  # only for the equipment in scope

	# ================================================================ qualification rules
	def test_authorization_needs_a_qualified_record(self):
		emp = self.new_employee("P5 Unqualified", is_inspector=1, inspector_category="Senior")
		with self.assertRaises(frappe.ValidationError):
			self.authorize(emp)
		qualify(emp, "P5-FRK")  # qualified for something else
		with self.assertRaises(frappe.ValidationError):
			self.authorize(emp)
		qualify(emp, "P2-CRN", category="Junior")  # a lower category than the authorization asks
		with self.assertRaises(frappe.ValidationError):
			self.authorize(emp)
		qualify(emp, "P2-CRN", category="Senior")
		self.assertEqual(self.authorize(emp).docstatus, 1)

	def test_qualify_needs_the_pass_score_and_satisfactory_orientation(self):
		emp = self.new_employee("P5 Trainee")
		low = self.qualification(emp, scores=(70, 72))
		self.assertEqual(low.score_band, "51-75%")
		with self.assertRaises(frappe.ValidationError):
			low.submit()

		extend = self.qualification(emp, scores=(70, 72), recommendation="Extend",
									extended_until=add_months(today(), 2))
		extend.submit()
		self.assertEqual(extend.status, "Extended")
		self.assertFalse(frappe.db.get_value("Employee", emp, "is_inspector"))

		event = self.training_event([emp])
		weak = self.qualification(emp, event=event.name)
		weak.orientation[0].evaluation = "Unsatisfactory"
		weak.save()
		with self.assertRaises(frappe.ValidationError):
			weak.submit()

	def test_orientation_must_have_been_attended(self):
		emp = self.new_employee("P5 Absent Trainee")
		event = self.training_event([emp], attendance="Absent")
		with self.assertRaises(frappe.ValidationError):
			self.qualification(emp, event=event.name)

	def test_supervisor_cannot_qualify_themselves(self):
		with self.assertRaises(frappe.ValidationError):
			insert({"doctype": "Inspector Qualification", "employee": self.supervisor, "inspector_category": "Senior",
					"supervisor": self.supervisor, "scope": [{"equipment_type": "P2-CRN"}],
					"supervised_work": [{"activity": "x", "work_date": today(), "score": 90}],
					"recommendation": "Qualify"})

	# ================================================================ scheduling blocks
	def test_expired_authorization_hides_and_blocks(self):
		request = self.ordered_request()
		auth = frappe.get_all("Inspector Authorization", {"employee": self.lead, "docstatus": 1}, pluck="name")[0]
		frappe.db.set_value("Inspector Authorization", auth, "valid_to", add_days(today(), -1))
		self.assertNotIn(self.lead, query(date=self.start))
		with self.assertRaises(frappe.ValidationError):
			self.job(request)

	def test_approved_leave_hides_and_blocks(self):
		request = self.ordered_request()
		self.assertIn(self.lead, query(date=self.start))
		leave = frappe.get_doc({"doctype": "Leave Application", "employee": self.lead, "leave_type": "Casual Leave",
								"from_date": getdate(self.start), "to_date": getdate(self.start), "status": "Approved",
								"company": self.company, "posting_date": today()})
		leave.docstatus = 1
		leave.db_insert()  # the leave itself is HRMS's business; here only its effect on scheduling
		self.assertNotIn(self.lead, query(date=self.start))
		with self.assertRaises(frappe.ValidationError) as caught:
			self.job(request)
		self.assertIn("leave", str(caught.exception))

	def test_relieved_inspector_is_blocked(self):
		request = self.ordered_request()
		frappe.db.set_value("Employee", self.lead, "relieving_date", getdate(self.start))
		self.assertNotIn(self.lead, query(date=self.start))
		with self.assertRaises(frappe.ValidationError):
			self.job(request)

	def test_expiry_alerts_reach_the_technical_manager(self):
		auth = frappe.get_all("Inspector Authorization", {"employee": self.lead, "docstatus": 1}, pluck="name")[0]
		frappe.db.set_value("Inspector Authorization", auth, "valid_to", add_days(today(), 10))
		authorization_expiry_alerts()
		self.assertTrue(frappe.db.exists("Notification Log", {"for_user": TM, "document_name": auth}))

	# ================================================================ training
	def test_training_request_is_approved_then_attended(self):
		emp = self.new_employee("P5 Requested")
		req = as_user(TM, insert, {"doctype": "Training Request", "employee": emp, "training_program": self.program,
								   "reason": "New crane types in the scope"})
		act(req, TM, "Send for Approval")
		act(req, HR, "Approve")
		self.assertEqual(frappe.db.get_value("Training Request", req.name, "status"), "Approved")

		event = self.training_event([emp])
		self.assertEqual(frappe.db.get_value("Training Request", req.name, ["status", "training_event"]),
						 ("Attended", event.name))

	def test_training_plan_follows_the_events(self):
		plan = insert({"doctype": "Training Plan", "year": getdate().year + 5, "company": self.company,
					   "items": [{"training_program": self.program, "planned_month": "March", "estimated_cost": 4000},
								 {"training_program": self.training_program("P5 First aid"), "planned_month": "May",
								  "estimated_cost": 1000}]})
		as_user(HR, plan.submit)
		self.assertEqual(plan.total_cost, 5000)
		self.assertEqual(plan.progress, 0)

		emp = self.new_employee("P5 Planned")
		frappe.flags.mute_emails = True
		start = add_to_date(f"{plan.year}-03-10 09:00:00", hours=0)
		event = insert({"doctype": "Training Event", "event_name": "P5 Planned event", "training_program": self.program,
						"event_status": "Completed", "type": "Workshop", "start_time": start,
						"end_time": add_to_date(start, hours=6), "introduction": "x", "company": self.company, "location": "Head office",
						"employees": [{"employee": emp, "attendance": "Present"}]})
		event.submit()
		frappe.flags.mute_emails = False
		plan.reload()
		self.assertEqual([r.status for r in plan.items], ["Done", "Planned"])
		self.assertEqual(plan.items[0].training_event, event.name)
		self.assertEqual(plan.progress, 50)
		with self.assertRaises(frappe.ValidationError):  # one plan a year
			insert({"doctype": "Training Plan", "year": plan.year, "company": self.company,
					"items": [{"training_program": self.program, "planned_month": "June"}]})

	def test_training_effectiveness(self):
		emp = self.new_employee("P5 Evaluated")
		other = self.new_employee("P5 Not there")
		event = self.training_event([emp])
		values = {"doctype": "Training Effectiveness", "training_event": event.name, "evaluator": self.supervisor,
				  "evaluation_date": today(), "level_before": "2 - Fair", "level_after": "4 - Very Good",
				  "applied_at_work": 1, "result": "Effective"}
		with self.assertRaises(frappe.ValidationError):
			insert({**values, "employee": other})  # did not attend
		with self.assertRaises(frappe.ValidationError):
			insert({**values, "employee": emp, "evaluator": emp})  # own training
		with self.assertRaises(frappe.MandatoryError):
			insert({**values, "employee": emp, "result": "Not Effective"})  # needs an action
		doc = insert({**values, "employee": emp})
		doc.submit()
		self.assertEqual(doc.docstatus, 1)

	# ================================================================ reports and setup
	def test_reports(self):
		from inspection.inspection.report.competency_matrix.competency_matrix import execute as matrix
		from inspection.inspection.report.qualified_inspectors.qualified_inspectors import execute as qualified

		rows = qualified({"equipment_type": "P2-CRN"})[1]
		lead = next(r for r in rows if r.employee == self.lead)
		self.assertEqual(lead.status, "Qualified")
		columns, data = matrix({})
		row = next(r for r in data if r["employee"] == self.lead)
		self.assertEqual(row[frappe.scrub("P2-CRN")], "A")

	def test_reports_show_every_inspector_to_the_managers(self):
		"""HRMS limits a manager who is an employee to their own staff; these management reports still list all."""
		from frappe.desk.query_report import run

		frappe.permissions.add_user_permission("Employee", self.assistant, TM)
		for user in (TM, GM, "p2-quality@example.com"):
			for report in ("Qualified Inspectors", "Competency Matrix"):
				rows = as_user(user, run, report, filters={})["result"]
				self.assertIn(self.lead, [r["employee"] for r in rows], (user, report))

	def test_setup(self):
		self.assertTrue(frappe.db.exists("Workflow", "Training Request Approval"))
		self.assertTrue(frappe.db.exists("Appraisal Template", "Inspector Appraisal"))
		self.assertTrue(frappe.db.exists("Print Format", "Rejection Letter"))
		self.assertEqual(frappe.db.get_single_value("HR Settings", "allow_geolocation_tracking"), 1)
		self.assertTrue(frappe.get_meta("Designation").has_field("job_description"))
