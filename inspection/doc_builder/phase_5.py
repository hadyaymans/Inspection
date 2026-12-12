"""Phase 5 green scenario: people and competence. The BR's example end to end: an applicant passes the interview,
is hired, trained, qualified and authorized, and only then shows in scheduling; an expired authorization or
approved leave blocks the assignment. Decisions of 2026-12-12: HRMS screens + glue, a required Inspector
Qualification, authorized-only pick-list, leave blocks, 30-day expiry notice, location-only check-in.
"""

import frappe
from frappe.model.workflow import apply_workflow
from frappe.utils import add_days, add_months, add_to_date, getdate, now_datetime, today

from inspection.doc_builder import phase_2
from inspection.doc_builder.stories import STORIES, STORIES_AR

TITLE = "Phase 5: People and competence"
TITLE_AR = "المرحلة 5: الموظفون والكفاءة"
DOC_CODE = "QF-GS-5"
FILE_NAME = "GS-P5-People-Competence.pdf"
SCOPE = ("BR-P5: job requirements, job opening, applicants, interview evaluation, offer and hiring, rejection letter, "
		 "training request and annual plan, attendance and satisfaction, training effectiveness, inspector "
		 "qualification, authorization, qualified inspectors list and competency matrix, leave and expiry blocks in "
		 "scheduling, mobile check-in with location. Decisions of 2026-12-12 applied.")

HR, GM = "gs5-hr@example.com", "gs5-general@example.com"
ROLES = {**phase_2.ROLES, HR: ("HR Manager", "HR User"), GM: ("General Manager",)}
USERS = {**phase_2.USERS, "HR Manager": HR, "General Manager": GM}
SALES, TM, SENIOR, INSPECTOR, ACCOUNTS = phase_2.USERS.values()
ETYPE = "GS2-OHC"


def run():
	from inspection.inspection.doctype.inspection_request import inspection_request as hub
	from inspection.inspection.doctype.inspector_authorization.inspector_authorization import (
		authorization_expiry_alerts,
		inspector_query,
	)

	phase_2._users()
	for email, roles in ROLES.items():
		if not frappe.db.exists("User", email):
			frappe.get_doc({"doctype": "User", "email": email, "first_name": "GS " + email.split("@")[0][4:].title(),
							"send_welcome_email": 0}).insert(ignore_permissions=True)
		frappe.get_doc("User", email).add_roles(*roles)
	frappe.db.set_single_value("Inspection Settings", "min_scheduling_lead_days", 1)
	frappe.flags.mute_emails = True  # interview and training notices go to fictional addresses
	data = phase_2._master_data()
	company = frappe.defaults.get_global_default("company")
	gender = frappe.get_all("Gender", pluck="name", limit=1)[0]
	ctx = frappe._dict()
	steps = []
	stories = iter(zip(STORIES["5"], STORIES_AR["5"], strict=True))
	start = add_to_date(getdate(add_days(today(), 2)), hours=9)

	def step(role, action, expected, check):
		story, story_ar = next(stories)
		try:
			actual, passed = check()
		except Exception as e:
			actual, passed = f"Refused: {frappe.utils.strip_html(str(e))}", False
		frappe.set_user("Administrator")
		steps.append({"role": role, "action": action, "story": story, "story_ar": story_ar,
					  "expected": expected, "actual": actual, "passed": passed})

	def as_user(user, fn, *args, **kwargs):
		frappe.set_user(user)
		try:
			return fn(*args, **kwargs)
		finally:
			frappe.set_user("Administrator")

	def refused(user, fn, *args):
		frappe.db.savepoint("gs5")
		try:
			as_user(user, fn, *args)
		except (frappe.ValidationError, frappe.PermissionError) as e:
			frappe.db.rollback(save_point="gs5")
			return frappe.utils.strip_html(str(e)) or type(e).__name__
		return None

	def act(user, doc, action):
		return as_user(user, apply_workflow, frappe.get_doc(doc.doctype, doc.name), action)

	def new(user, values, submit=False):
		def go():
			doc = frappe.get_doc(values).insert()
			if submit:
				doc.submit()
			return doc
		return as_user(user, go)

	def pick_list(on_date=None):
		return [r[0] for r in inspector_query("Employee", "", "name", 0, 100,
											  {"date": on_date or start, "equipment_types": [ETYPE]})]

	# ------------------------------------------------------------------ 1. job requirements and opening
	def opening():
		if not frappe.db.exists("Training Program", "GS5 Crane inspection orientation"):
			frappe.get_doc({"doctype": "Training Program", "training_program": "GS5 Crane inspection orientation",
							"description": "LOLER/ASME B30.2 basics, our checklists and report writing"}).insert(
				ignore_permissions=True)
		ctx.program = "GS5 Crane inspection orientation"
		designation = frappe.get_doc({
			"doctype": "Designation", "designation_name": "GS5 Lifting Inspector", "is_inspection_job": 1,
			"default_inspector_category": "Senior", "min_education": "BSc Mechanical Engineering",
			"min_experience_years": 3, "required_trainings": [{"training_program": ctx.program}],
			"job_description": "<p>Inspects cranes and lifting gear on client sites and writes the reports.</p>",
		}).insert(ignore_permissions=True)
		ctx.designation = designation.name
		job = new(HR, {"doctype": "Job Opening", "job_title": "GS5 Lifting Inspector", "designation": designation.name,
					   "company": company, "status": "Open", "publish": 1, "description": "Crane inspector, Jubail"})
		ctx.opening = job.name
		return (f"Job title {designation.name} requires {designation.min_experience_years:g} years and "
				f"{ctx.program}; opening {job.name} published ({job.status})"), job.publish == 1

	step("HR Manager", "Designation › Job Requirements; Job Opening › + Add › Publish on website",
		 "The job's requirements are recorded and the opening is published", opening)

	# ------------------------------------------------------------------ 2. applicants
	def applicants():
		ctx.good = new(HR, {"doctype": "Job Applicant", "applicant_name": "GS5 Karim Adel", "status": "Open",
							"email_id": "gs5-karim@example.com", "job_title": ctx.opening}).name
		ctx.weak = new(HR, {"doctype": "Job Applicant", "applicant_name": "GS5 Samy Fathy", "status": "Open",
							"email_id": "gs5-samy@example.com", "job_title": ctx.opening}).name
		designation = frappe.db.get_value("Job Applicant", ctx.good, "designation")
		return f"Applications {ctx.good} and {ctx.weak} recorded for {designation}", designation == ctx.designation

	step("Applicant / HR", "Website › Jobs › Apply (or Job Applicant › + Add)", "Both applications are recorded", applicants)

	# ------------------------------------------------------------------ 3. interview
	def interview():
		if not frappe.db.exists("Skill", "GS5 Crane standards"):
			for s in ("GS5 Crane standards", "GS5 Report writing"):
				frappe.get_doc({"doctype": "Skill", "skill_name": s}).insert(ignore_permissions=True)
		itype = frappe.get_doc({"doctype": "Interview Type", "interview_type_name": "GS5 Technical interview",
								"designation": ctx.designation, "expected_average_rating": 0.6,
								"expected_skill_set": [{"skill": "GS5 Crane standards"}, {"skill": "GS5 Report writing"}],
								"interviewers": [{"user": TM}]}).insert(ignore_permissions=True)
		results = {}
		for applicant, rating, result in ((ctx.good, 0.8, "Cleared"), (ctx.weak, 0.4, "Rejected")):
			iv = frappe.get_doc({"doctype": "Interview", "interview_type": itype.name, "job_applicant": applicant,
								 "scheduled_on": today(), "from_time": "10:00:00", "to_time": "11:00:00",
								 "status": "Pending", "interview_details": [{"interviewer": TM}]}).insert(
				ignore_permissions=True)
			new(TM, {"doctype": "Interview Feedback", "interview": iv.name, "interviewer": TM, "result": result,
					 "skill_assessment": [{"skill": "GS5 Crane standards", "rating": rating},
										  {"skill": "GS5 Report writing", "rating": rating}],
					 "feedback": "Technical interview by the Technical Manager"}, submit=True)
			iv.reload()
			iv.status = result
			iv.flags.ignore_permissions = True
			iv.submit()
			frappe.db.set_value("Job Applicant", applicant, "status", "Accepted" if result == "Cleared" else "Rejected")
			results[applicant] = (iv.status, frappe.db.get_value("Interview", iv.name, "average_rating"))
		letter = frappe.get_print("Job Applicant", ctx.weak, "Rejection Letter")
		ok = (results[ctx.good][0] == "Cleared" and results[ctx.weak][0] == "Rejected"
			  and "GS5 Samy Fathy" in letter and "not take it further" in letter)
		return (f"{ctx.good}: Cleared (rating {results[ctx.good][1]:.1f}); {ctx.weak}: Rejected; rejection letter "
				"printed for the second applicant"), ok

	step("Technical Manager / HR", "Interview › Interview Feedback › Submit; Job Applicant › Print › Rejection Letter",
		 "The strong applicant is Cleared; the other gets a rejection letter", interview)

	# ------------------------------------------------------------------ 4. offer and hiring
	def hire():
		from hrms.hr.doctype.job_offer.job_offer import make_employee

		offer = new(HR, {"doctype": "Job Offer", "job_applicant": ctx.good, "applicant_name": "GS5 Karim Adel",
						 "applicant_email": "gs5-karim@example.com", "designation": ctx.designation,
						 "company": company, "offer_date": today(), "status": "Accepted"}, submit=True)
		emp = make_employee(offer.name)
		emp.update({"gender": gender, "date_of_birth": "1994-05-10", "date_of_joining": today(), "company": company,
					"designation": ctx.designation})
		emp.insert(ignore_permissions=True)
		ctx.hire = emp.name
		return (f"Offer {offer.name} accepted; employee {emp.name} ({emp.employee_name}) created; "
				f"not in the scheduling list: {emp.name not in pick_list()}"), (
			emp.job_offer == offer.name and emp.name not in pick_list())

	step("HR Manager", "Job Offer › Accepted › Submit › Create › Employee",
		 "The new employee exists and is not offered for jobs yet", hire)

	# ------------------------------------------------------------------ 5. training request, plan and attendance
	def training():
		plan = new(HR, {"doctype": "Training Plan", "year": getdate().year, "company": company,
						"items": [{"training_program": ctx.program, "designation": ctx.designation,
								   "planned_month": getdate().strftime("%B"), "participants": 2, "estimated_cost": 6000}]},
				   submit=True) if not frappe.db.exists("Training Plan", {"year": getdate().year, "docstatus": 1}) else None
		req = new(TM, {"doctype": "Training Request", "employee": ctx.hire, "training_program": ctx.program,
					   "reason": "New hire: orientation before supervised work"})
		act(TM, req, "Send for Approval")
		act(HR, req, "Approve")
		begin = add_to_date(now_datetime(), days=-20)
		event = new(HR, {"doctype": "Training Event", "event_name": "GS5 Orientation " + frappe.generate_hash(length=4),
						 "training_program": ctx.program, "event_status": "Completed", "type": "Workshop",
						 "company": company, "location": "Head office - training room", "start_time": begin, "end_time": add_to_date(begin, hours=7),
						 "introduction": "Orientation", "employees": [{"employee": ctx.hire, "attendance": "Present"}]},
					submit=True)
		ctx.event = event.name
		frappe.get_doc({"doctype": "Training Feedback", "employee": ctx.hire, "training_event": event.name,
						"feedback": "Clear and practical. Satisfaction 4/5."}).insert(ignore_permissions=True).submit()
		status = frappe.db.get_value("Training Request", req.name, "status")
		progress = frappe.db.get_value("Training Plan", plan.name, "progress") if plan else None
		return (f"Request {req.name} approved by HR, now {status}; event {event.name} attended; satisfaction feedback "
				f"recorded; plan {plan.name if plan else '(existing)'} done {progress}%"), (
			status == "Attended" and (progress is None or progress == 100))

	step("Technical Manager / HR", "Training Request › Send for Approval › Approve; Training Event › Present › Submit; "
		 "Training Feedback", "The request is approved, attended and linked; the yearly plan shows it done", training)

	# ------------------------------------------------------------------ 6. qualification
	def qualification():
		supervisor = data.lead
		values = {"doctype": "Inspector Qualification", "employee": ctx.hire, "inspector_category": "Senior",
				  "supervisor": supervisor, "years_experience": 4, "scope": [{"equipment_type": ETYPE}],
				  "orientation": [{"training_event": ctx.event, "evaluation": "Satisfactory", "duration": "1 day"}],
				  "recommendation": "Qualify"}
		low = new(TM, {**values, "supervised_work": [
			{"activity": "Crane periodic inspection", "work_date": add_days(today(), -10), "score": 65}]})
		too_low = refused(TM, low.submit)
		q = new(TM, {**values, "supervised_work": [
			{"activity": "Crane periodic inspection", "work_date": add_days(today(), -10), "score": 82},
			{"activity": "Hoist load test", "work_date": add_days(today(), -5), "score": 88}]}, submit=True)
		is_inspector = frappe.db.get_value("Employee", ctx.hire, "is_inspector")
		return (f"65 % refused for Qualify ({too_low}); {q.name}: average {q.average_score:g} % ({q.score_band}) → "
				f"{q.status}; employee marked inspector"), bool(too_low) and q.status == "Qualified" and is_inspector == 1

	step("Senior / Technical Manager", "Inspector Qualification › orientation + supervised jobs › Qualify › Submit",
		 "Under the pass score it cannot be Qualified; at 85 % it is", qualification)

	# ------------------------------------------------------------------ 7. authorization
	def authorize():
		new(TM, {"doctype": "Inspector Competency", "employee": ctx.hire, "issue_date": add_days(today(), -15),
				 "expiry_date": add_months(today(), 24), "equipment_type": ETYPE, "certification_no": "GS5-LEEA-1"})
		other = refused(TM, lambda: frappe.get_doc({
			"doctype": "Inspector Authorization", "employee": data.unauthorized, "inspector_category": "Senior",
			"valid_from": today(), "valid_to": add_months(today(), 12), "scope": [{"equipment_type": ETYPE}]}).insert())
		auth = new(TM, {"doctype": "Inspector Authorization", "employee": ctx.hire, "inspector_category": "Senior",
						"valid_from": today(), "valid_to": add_months(today(), 12), "scope": [{"equipment_type": ETYPE}]})
		act(TM, auth, "Prepare")
		act(GM, auth, "Approve")
		ctx.auth = auth.name
		state = frappe.db.get_value("Inspector Authorization", auth.name, "workflow_state")
		return f"Unqualified trainee refused ({other}); {auth.name} {state}", bool(other) and state == "Approved"

	step("Technical Manager / General Manager", "Inspector Qualification › Issue Authorization › Prepare › Approve",
		 "Only a qualified inspector can be authorized", authorize)

	# ------------------------------------------------------------------ 8. scheduling
	def ordered():
		req = as_user(SALES, frappe.get_doc({"doctype": "Inspection Request", "customer": data.customer,
											 "address": data.site, "request_source": "Phone",
											 "items": [{"client_equipment": data.crane, "equipment_type": ETYPE,
														"rate": 1500}]}).insert)
		act(SALES, req, "Send to Technical")
		req = frappe.get_doc("Inspection Request", req.name)
		req.items[0].inspection_type, req.items[0].inspection_method = "PER", "GS2-VLT"
		as_user(TM, req.save)
		act(TM, req, "Approve Scope")
		q = as_user(SALES, hub.make_quotation, req.name)
		as_user(SALES, q.insert)
		as_user(SALES, q.submit)
		as_user(SALES, hub.accept_quotation, req.name, "LPO-GS5-" + frappe.generate_hash(length=6), today())
		return req.name

	def schedule(request, lead, begin=None):
		begin = begin or start
		rows = [{"client_equipment": data.crane, "lead_inspector": lead, "scheduled_start": str(begin),
				 "scheduled_end": str(add_to_date(begin, hours=5))}]
		return as_user(TM, hub.schedule_jobs, request, rows, [{"asset": data.asset}])

	def scheduling():
		ctx.request = ordered()
		listed = ctx.hire in pick_list()
		trainee = data.unauthorized in pick_list()
		jobs = schedule(ctx.request, ctx.hire)
		return (f"New inspector in the pick-list: {listed}; unauthorized trainee in it: {trainee}; scheduled {jobs}"), (
			listed and not trainee and bool(jobs))

	step("Technical Manager", "Inspection Request › Next: Schedule › Lead Inspector",
		 "The new inspector now appears and can be assigned", scheduling)

	# ------------------------------------------------------------------ 9. leave blocks
	def leave():
		day = add_days(start, 7)
		leave = frappe.get_doc({"doctype": "Leave Application", "employee": ctx.hire,
								"leave_type": frappe.db.get_value("Leave Type", {}, "name") or "Casual Leave",
								"from_date": getdate(day), "to_date": getdate(day), "status": "Approved",
								"company": company, "posting_date": today()})
		leave.docstatus = 1
		leave.db_insert()
		hidden = ctx.hire not in pick_list(day)
		req = ordered()
		why = refused(TM, schedule, req, ctx.hire, add_to_date(getdate(day), hours=9))
		return f"On leave {getdate(day)}: hidden from the pick-list {hidden}; scheduling refused ({why})", (
			hidden and bool(why) and "leave" in why)

	step("HR / Technical Manager", "Leave Application › Approved; then schedule that inspector on the leave day",
		 "An inspector on approved leave is not offered and cannot be assigned", leave)

	# ------------------------------------------------------------------ 10. expiry
	def expiry():
		frappe.db.set_value("Inspector Authorization", ctx.auth, "valid_to", add_days(today(), 20))
		authorization_expiry_alerts()
		told = frappe.db.exists("Notification Log", {"for_user": TM, "document_name": ctx.auth})
		frappe.db.set_value("Inspector Authorization", ctx.auth, "valid_to", add_days(today(), 1))
		hidden = ctx.hire not in pick_list()
		req = ordered()
		why = refused(TM, schedule, req, ctx.hire)
		return (f"20 days before expiry the TM was notified: {bool(told)}; once expired the inspector is hidden "
				f"({hidden}) and refused ({why})"), bool(told) and hidden and bool(why)

	step("System / Technical Manager", "Daily job: authorization expiry; then schedule after the expiry date",
		 "A notice 30 days ahead; after expiry the inspector cannot be assigned", expiry)

	# ------------------------------------------------------------------ 11. training effectiveness
	def effectiveness():
		doc = new(TM, {"doctype": "Training Effectiveness", "employee": ctx.hire, "training_event": ctx.event,
					   "evaluator": data.lead, "evaluation_date": today(), "level_before": "2 - Fair",
					   "level_after": "4 - Very Good", "applied_at_work": 1, "result": "Effective",
					   "remarks": "Uses the checklists correctly on site"}, submit=True)
		return f"{doc.name}: {doc.level_before} → {doc.level_after}, {doc.result}", doc.docstatus == 1

	step("Technical Manager", "Training Effectiveness › + Add › Submit",
		 "The effect of the training at work is recorded", effectiveness)

	# ------------------------------------------------------------------ 12. lists and attendance
	def lists():
		from inspection.inspection.report.competency_matrix.competency_matrix import execute as matrix
		from inspection.inspection.report.qualified_inspectors.qualified_inspectors import execute as qualified

		frappe.db.set_value("Inspector Authorization", ctx.auth, "valid_to", add_months(today(), 12))
		row = next((r for r in qualified({"equipment_type": ETYPE})[1] if r.employee == ctx.hire), None)
		cell = next((r for r in matrix({})[1] if r["employee"] == ctx.hire), {}).get(frappe.scrub(ETYPE))
		checkin = frappe.get_doc({"doctype": "Employee Checkin", "employee": ctx.hire, "log_type": "IN",
								  "time": now_datetime(), "latitude": 27.0112, "longitude": 49.6583}).insert(
			ignore_permissions=True)
		return (f"Qualified Inspectors: {row.status if row else 'missing'}; Competency Matrix: {cell}; "
				f"mobile check-in {checkin.name} at {checkin.latitude}, {checkin.longitude}"), (
			bool(row) and row.status == "Qualified" and cell == "A" and bool(checkin.latitude))

	step("Technical Manager / Employee", "Reports › Qualified Inspectors and Competency Matrix; mobile app › Check In",
		 "The new inspector is on the qualified list; the check-in keeps the location", lists)

	frappe.flags.mute_emails = False
	frappe.set_user("Administrator")
	return steps, []
