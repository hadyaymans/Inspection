"""Phase 7 green scenario: quality (2). The year's audits are planned and approved; an audit finding becomes a
nonconformity; management review finds its data already gathered; a high impartiality risk is treated and watched
every quarter; an inspector declares a family tie with a client and is kept off that client's job, with another
inspector suggested; a surprise visit and the impartiality committee; the quality policy is acknowledged at login;
the commercial register warns before it expires.
"""

import frappe
from frappe.model.workflow import apply_workflow
from frappe.utils import add_days, add_months, add_to_date, getdate, today

from inspection.doc_builder import phase_2
from inspection.doc_builder.stories import STORIES, STORIES_AR

TITLE = "Phase 7: Quality (2): audit, management review, risk and impartiality"
TITLE_AR = "المرحلة 7: الجودة (2): التدقيق ومراجعة الإدارة والمخاطر والحياد"
DOC_CODE = "QF-GS-7"
FILE_NAME = "GS-P7-Quality-II.pdf"
SCOPE = ("BR-P7: yearly internal audit plan with notification, checklist and findings raised as nonconformities; "
		 "management review with the ISO/IEC 17020 8.5.2 data gathered by the system, minutes and decisions followed "
		 "up, at least every 12 months; 3x3 risk and opportunity register with treatment and quarterly indicator; "
		 "yearly confidentiality and impartiality declaration; relationships register that keeps a related inspector "
		 "off the client's jobs and suggests another; surprise visits; impartiality committee minutes; quality "
		 "policy acknowledged at login; company registrations with an expiry alert.")

QM, GM, AUDITOR, HEAD = ("gs7-quality@example.com", "gs7-general@example.com", "gs7-auditor@example.com",
						 "gs7-operations@example.com")
ROLES = {QM: ("Quality Manager", "Employee"), GM: ("General Manager", "Employee"),
		 AUDITOR: ("Internal Auditor", "Employee"), HEAD: ("Employee",)}
SALES, TM, SENIOR, INSPECTOR, ACCOUNTS = phase_2.USERS.values()
USERS = {**phase_2.USERS, "Quality Manager": QM, "General Manager": GM, "Internal Auditor": AUDITOR,
		 "Head of department": HEAD}
DOC = "inspection.inspection.doctype"


def run():
	from inspection.inspection.doctype.inspection_request import inspection_request as hub
	from inspection.inspection.doctype.inspector_authorization.inspector_authorization import inspector_query

	phase_2._users()
	for email, roles in ROLES.items():
		if not frappe.db.exists("User", email):
			frappe.get_doc({"doctype": "User", "email": email, "first_name": "GS " + email.split("@")[0][4:].title(),
							"send_welcome_email": 0}).insert(ignore_permissions=True)
		frappe.get_doc("User", email).add_roles(*roles)
	frappe.db.set_single_value("Inspection Settings", "min_scheduling_lead_days", 1)
	data = phase_2._master_data()
	company = frappe.defaults.get_global_default("company")
	gender = frappe.get_all("Gender", pluck="name", limit=1)[0]
	ctx = frappe._dict()
	steps = []
	stories = iter(zip(STORIES["7"], STORIES_AR["7"], strict=True))
	year = getdate(today()).year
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
		frappe.db.savepoint("gs7")
		try:
			as_user(user, fn, *args)
		except (frappe.ValidationError, frappe.PermissionError) as e:
			frappe.db.rollback(save_point="gs7")
			return frappe.utils.strip_html(str(e)) or type(e).__name__
		return None

	def act(user, doc, action):
		return as_user(user, apply_workflow, frappe.get_doc(doc.doctype, doc.name), action)

	def call(user, path, *args):
		return as_user(user, frappe.get_attr(f"{DOC}.{path}"), *args)

	def department(name):
		return frappe.db.get_value("Department", {"department_name": name}) or frappe.get_doc({
			"doctype": "Department", "department_name": name, "company": company}).insert(ignore_permissions=True).name

	def employee(name, user, dept=None):
		existing = frappe.db.get_value("Employee", {"user_id": user})
		return existing or frappe.get_doc({
			"doctype": "Employee", "first_name": name, "gender": gender, "date_of_birth": "1990-01-01",
			"date_of_joining": "2020-01-01", "company": company, "user_id": user,
			"department": dept}).insert(ignore_permissions=True).name

	def notified(user, text):
		return bool(frappe.db.exists("Notification Log", {"for_user": user, "subject": ("like", f"%{text}%")}))

	ctx.quality = department("GS7 Quality")
	ctx.operations = department("GS7 Operations")
	ctx.auditor = employee("GS7 Hala Nabil", AUDITOR, ctx.quality)
	ctx.head = employee("GS7 Sameh Adel", HEAD, ctx.operations)
	ctx.qm = employee("GS7 Rania Fathy", QM, ctx.quality)
	employee("GS7 Omar Lotfy", GM)

	# a second authorized inspector, so that someone can take the job of the related one
	from inspection.inspection.doctype.inspector_qualification.inspector_qualification import qualify

	ctx.second = frappe.db.get_value("Employee", {"first_name": "GS7 Yasser Hamdy"}) or frappe.get_doc({
		"doctype": "Employee", "first_name": "GS7 Yasser Hamdy", "gender": gender, "date_of_birth": "1988-01-01",
		"date_of_joining": "2019-01-01", "company": company, "is_inspector": 1,
		"inspector_category": "Senior"}).insert(ignore_permissions=True).name
	frappe.get_doc({"doctype": "Inspector Competency", "employee": ctx.second, "issue_date": add_days(today(), -60),
					"expiry_date": add_months(today(), 24), "equipment_type": "GS2-OHC"}).insert(ignore_permissions=True)
	qualify(ctx.second, "GS2-OHC")
	auth = frappe.get_doc({"doctype": "Inspector Authorization", "employee": ctx.second, "inspector_category": "Senior",
						   "valid_from": today(), "valid_to": add_months(today(), 12),
						   "scope": [{"equipment_type": "GS2-OHC"}]}).insert(ignore_permissions=True)
	auth.db_set({"docstatus": 1, "workflow_state": "Approved"})

	# ------------------------------------------------------------------ 1. the year's audit plan
	def plan():
		row = {"department": ctx.operations, "audited_process": "Inspection and reporting", "iso_clauses": "7.1, 7.4",
			   "planned_date": today(), "auditor": ctx.auditor, "auditee": ctx.head}
		own = refused(QM, frappe.get_doc({"doctype": "Internal Audit Plan", "year": year,
										  "items": [{**row, "auditor": ctx.head, "auditee": None}]}).insert)
		doc = as_user(QM, frappe.get_doc({"doctype": "Internal Audit Plan", "year": year, "items": [row]}).insert)
		act(QM, doc, "Prepare")
		act(GM, doc, "Approve")
		ctx.plan = frappe.get_doc("Internal Audit Plan", doc.name)
		return (f"Auditing his own department refused ({own}); {doc.name} approved by the GM; the row is "
				f"{ctx.plan.items[0].status}; auditor notified: {notified(AUDITOR, 'Internal audit of')}, "
				f"department head notified: {notified(HEAD, 'Internal audit of')}"), (
			bool(own) and ctx.plan.items[0].status == "Notified" and notified(HEAD, "Internal audit of"))

	step("Quality Manager / General Manager", "Audit, Risk and Impartiality › Internal Audit Plan › + Add › Prepare › Approve",
		 "Plan approved; auditors and departments told; nobody audits their own work", plan)

	# ------------------------------------------------------------------ 2. the audit and its finding
	def audit():
		name = call(AUDITOR, "internal_audit_plan.internal_audit_plan.make_audit", ctx.plan.name, ctx.plan.items[0].name)
		doc = frappe.get_doc("Internal Audit", name)
		doc.checklist[0].update({"result": "Conforming", "evidence": "Crane procedure followed on job orders"})
		doc.checklist[1].update({"result": "Nonconformity", "finding": "Two certificates were issued without the serial number"})
		doc.conclusion = "The system works; reports need a serial-number check before approval."
		as_user(AUDITOR, doc.save)
		as_user(AUDITOR, doc.submit)
		doc.reload()
		ncr = frappe.db.get_value("Nonconformity Report", doc.checklist[1].nonconformity, ["name", "source", "iso_clause"], as_dict=True)
		done = frappe.db.get_value("Internal Audit Plan", ctx.plan.name, "completed")
		ctx.audit = doc.name
		return (f"{doc.name}: checklist from clauses 7.1 and 7.4, {doc.conforming} conforming, {doc.nonconformities} "
				f"nonconformity; {ncr.name} raised ({ncr.source}, {ncr.iso_clause}); plan {done:g}% done"), (
			ncr.source == "Internal Audit" and done == 100)

	step("Internal Auditor", "Internal Audit Plan › Start Audit › checklist › Submit",
		 "The finding becomes a nonconformity at once", audit)

	# ------------------------------------------------------------------ 3. management review
	def review():
		last = as_user(QM, frappe.get_doc({"doctype": "Management Review", "meeting_date": add_months(today(), -11),
										   "attendees": [{"employee": ctx.head}], "decisions": [{
											   "decision": "Add a second reviewer for reports", "responsible": ctx.head,
											   "due_date": add_months(today(), -10)}]}).insert)
		act(QM, last, "Prepare")
		act(GM, last, "Approve")
		doc = as_user(QM, frappe.get_doc({"doctype": "Management Review", "meeting_date": today(), "chair": ctx.qm,
										  "attendees": [{"employee": ctx.qm}, {"employee": ctx.head},
														{"employee": ctx.auditor}]}).insert)
		audits = next(r for r in doc.inputs if r.iso_ref == "8.5.2 e")
		doc.append("decisions", {"decision": "Serial-number check in My Approvals", "responsible": ctx.head,
								 "due_date": add_days(today(), 30)})
		doc.minutes = "<p>The year was reviewed against every 8.5.2 input.</p>"
		as_user(QM, doc.save)
		act(QM, doc, "Prepare")
		act(GM, doc, "Approve")
		doc = frappe.get_doc("Management Review", doc.name)
		return (f"{doc.name}: {len(doc.inputs)} agenda items filled by the system, e.g. audits: "
				f"\"{audits.data_summary}\"; previous review: \"{doc.inputs[0].data_summary}\"; "
				f"{doc.months_since_previous} months after {doc.previous_review}; next due {doc.next_review_due}"), (
			len(doc.inputs) == 15 and audits.data_summary.startswith("1 audits") and "1 open" in doc.inputs[0].data_summary
			and doc.docstatus == 1)

	step("Quality Manager / General Manager", "Management Review › + Add › Refresh Data › Decisions › Prepare › Approve",
		 "The data is already there; decisions are recorded and followed up", review)

	# ------------------------------------------------------------------ 4. a risk
	def risk():
		from inspection.inspection.doctype.risk.risk import quarter_of

		values = {"doctype": "Risk", "title": "Inspector pressured by a large client", "category": "Impartiality",
				  "department": ctx.operations, "likelihood": "3", "impact": "3", "risk_owner": ctx.head,
				  "due_date": add_days(today(), 60), "treatment_plan": "Rotate inspectors on large clients every year",
				  "residual_likelihood": "1", "residual_impact": "3", "indicator": "Impartiality complaints per quarter",
				  "indicator_direction": "Lower", "target": 0}
		accept = refused(QM, frappe.get_doc({**values, "treatment": "Accept"}).insert)
		doc = as_user(QM, frappe.get_doc({**values, "treatment": "Reduce"}).insert)
		y, q = quarter_of(today())
		doc.append("readings", {"year": y, "quarter": q, "value": 0})
		as_user(QM, doc.save)
		ctx.risk = doc.name

		from inspection.inspection.report.risk_matrix.risk_matrix import execute

		cell = execute({"category": "Impartiality"})[1][0]["l3"]
		return (f"{doc.name}: score {doc.score} ({doc.level}); accepting it refused ({accept}); reduced to "
				f"{doc.residual_score} after treatment; indicator {doc.last_reading}; matrix cell 3x3: {cell}"), (
			doc.level == "High" and bool(accept) and doc.name in cell and doc.readings[0].met == "Met")

	step("Quality Manager", "Audit, Risk and Impartiality › Risk Register › + Add; Risk Matrix",
		 "Scored on the 3x3 matrix, treated, its indicator read each quarter", risk)

	# ------------------------------------------------------------------ 5. yearly declaration
	def declaration():
		from inspection.inspection.doctype.impartiality_declaration.impartiality_declaration import pending_declaration

		before = as_user(INSPECTOR, pending_declaration)
		existing = frappe.db.get_value("Impartiality Declaration", {"employee": data.lead, "year": year, "docstatus": 1})
		if existing:
			frappe.get_doc("Impartiality Declaration", existing).cancel()
			frappe.delete_doc("Impartiality Declaration", existing, force=True)
			before = year
		doc = as_user(INSPECTOR, frappe.get_doc({
			"doctype": "Impartiality Declaration", "employee": data.lead, "year": year, "confidentiality": 1,
			"impartiality": 1, "no_pressure": 1, "will_report": 1, "has_relationships": "Yes",
			"relationships": [{"party_type": "Customer", "customer": data.customer, "relationship": "Family",
							   "details": "His brother runs the client's maintenance team"}]}).insert)
		as_user(INSPECTOR, doc.submit)
		tie = frappe.db.get_value("Inspector Conflict of Interest", {"declaration": doc.name}, ["name", "relationship"], as_dict=True)
		ctx.tie = tie.name
		return (f"At login the {before} declaration was pending; {doc.name} submitted; the family tie with "
				f"{data.customer} went to the relationships register as {tie.name}"), (
			before == year and tie.relationship == "Family" and not as_user(INSPECTOR, pending_declaration))

	step("Inspector", "Login prompt › Impartiality Declaration › Relationships › Submit",
		 "The declaration is signed and the relationship registered", declaration)

	# ------------------------------------------------------------------ 6. the related inspector is kept off
	def assignment():
		req = as_user(SALES, frappe.get_doc({"doctype": "Inspection Request", "customer": data.customer,
											 "address": data.site, "request_source": "Phone",
											 "items": [{"client_equipment": data.crane, "equipment_type": "GS2-OHC",
														"rate": 1500}]}).insert)
		act(SALES, req, "Send to Technical")
		req = frappe.get_doc("Inspection Request", req.name)
		req.items[0].inspection_type, req.items[0].inspection_method = "PER", "GS2-VLT"
		as_user(TM, req.save)
		act(TM, req, "Approve Scope")
		q = as_user(SALES, hub.make_quotation, req.name)
		as_user(SALES, q.insert)
		as_user(SALES, q.submit)
		as_user(SALES, hub.accept_quotation, req.name, "LPO-GS7-1", today())
		rows = lambda lead: [{"client_equipment": data.crane, "lead_inspector": lead, "scheduled_start": str(start),  # noqa: E731
							  "scheduled_end": str(add_to_date(start, hours=5))}]
		why = refused(TM, hub.schedule_jobs, req.name, rows(data.lead), [{"asset": data.asset}])
		listed = [r[0] for r in as_user(TM, inspector_query, "Employee", "", "name", 0, 100, {
			"date": str(getdate(start)), "equipment_types": ["GS2-OHC"], "customer": data.customer})]
		others = [e for e in listed if e != data.lead]
		jobs = as_user(TM, hub.schedule_jobs, req.name, rows(others[0]), [{"asset": data.asset}]) if others else []
		ctx.job = jobs[0] if jobs else None
		return (f"Assigning him refused ({why}); the scheduling list for this client leaves him out "
				f"({data.lead in listed}); {ctx.job} given to {others[0] if others else 'nobody'}"), (
			bool(why) and "Available instead" in why and data.lead not in listed and bool(ctx.job))

	step("Technical Manager", "Inspection Request › Next: Schedule › Lead Inspector",
		 "The related inspector is refused and another is suggested", assignment)

	# ------------------------------------------------------------------ 7. surprise visit and impartiality committee
	def visit_and_committee():
		lead = frappe.db.get_value("Inspection Work Order", ctx.job, "lead_inspector")
		visit = as_user(QM, frappe.get_doc({
			"doctype": "Surprise Visit", "job_order": ctx.job, "visited_by": ctx.qm, "follows_procedure": "Yes",
			"equipment_ok": "Yes", "safety_ok": "No", "records_ok": "Yes", "conduct_ok": "Yes",
			"result": "Unsatisfactory", "findings": "No harness when working at height"}).insert)
		ncr = as_user(QM, visit.raise_nonconformity)
		self_visit = refused(QM, frappe.get_doc({"doctype": "Surprise Visit", "job_order": ctx.job, "visited_by": lead,
												 "result": "Satisfactory"}).insert)
		meeting = as_user(QM, frappe.get_doc({
			"doctype": "Impartiality Committee Meeting", "meeting_date": today(), "conclusion": "Action needed",
			"attendees": [{"employee": ctx.qm, "role_in_meeting": "Secretary"},
						  {"attendee_name": "Eng. Khaled Mansour", "organization": "Chamber of Commerce", "role_in_meeting": "Member"}],
			"minutes": "<p>The committee reviewed the open impartiality risks.</p>",
			"decisions": [{"decision": "Review the rotation of inspectors in six months", "responsible": ctx.head,
						   "due_date": add_months(today(), 6)}]}).insert)
		as_user(QM, meeting.submit)
		return (f"{visit.name} at {visit.inspector_name}'s job: {visit.result}, {ncr} raised; the inspector visiting "
				f"himself refused ({self_visit}); committee {meeting.name} reviewed {len(meeting.risks)} impartiality "
				f"risks and agreed {len(meeting.decisions)} action"), (
			bool(ncr) and bool(self_visit) and ctx.risk in [r.risk for r in meeting.risks])

	step("Quality Manager", "Surprise Visit › + Add › Raise Nonconformity; Impartiality Committee Meeting › + Add",
		 "Unannounced visits by someone else; committee minutes with actions", visit_and_committee)

	# ------------------------------------------------------------------ 8. the quality policy at login
	def policy():
		from inspection.inspection.doctype.policy_acknowledgement.policy_acknowledgement import pending_policies

		doc = as_user(TM, frappe.get_doc({
			"doctype": "Quality Document", "document_type": "Policy", "department": ctx.quality,
			"title": "GS7 Quality and impartiality policy",
			"content": "<p>We inspect impartially, keep client information confidential and improve every year.</p>"}).insert)
		act(TM, doc, "Prepare")
		act(QM, doc, "Review")
		act(GM, doc, "Approve")
		pending = [p.name for p in as_user(HEAD, pending_policies)]
		call(HEAD, "policy_acknowledgement.policy_acknowledgement.acknowledge", doc.name)
		after = [p.name for p in as_user(HEAD, pending_policies)]

		from inspection.inspection.report.staff_declarations.staff_declarations import execute

		row = next(r for r in execute({"department": ctx.operations})[1] if r["employee"] == ctx.head)
		return (f"At login {doc.name} was shown ({doc.name in pending}); after \"I have read and understood it\" it "
				f"no longer is ({doc.name not in after}); Staff Declarations lists his unread policies as "
				f"\"{row['unread']}\""), doc.name in pending and doc.name not in after and doc.doc_code not in row["unread"]

	step("Employee", "Login prompt › I have read and understood it; Reports › Staff Declarations",
		 "Every employee confirms the current policy", policy)

	# ------------------------------------------------------------------ 9. registrations and the 12-month rule
	def registration():
		from inspection.inspection.doctype.company_registration.company_registration import expiry_alerts
		from inspection.inspection.doctype.management_review.management_review import due_alerts

		reg = as_user(GM, frappe.get_doc({
			"doctype": "Company Registration", "registration_type": "Commercial Register", "registration_no": "GS7-1010",
			"issuing_authority": "Ministry of Commerce", "issue_date": add_months(today(), -11),
			"expiry_date": add_days(today(), 45), "responsible": ctx.head}).insert)
		expiry_alerts()
		frappe.db.set_value("Management Review", {"docstatus": 1}, "meeting_date", add_months(today(), -12))
		due_alerts()
		return (f"{reg.name} ({reg.registration_no}) is {reg.status}; the GM was alerted: "
				f"{notified(GM, 'GS7-1010 expires on')}, the person responsible: {notified(HEAD, 'GS7-1010')}; "
				f"with the last review 12 months ago the GM is reminded: {notified(GM, 'Management review due by')}"), (
			reg.status == "Expiring Soon" and notified(GM, "GS7-1010 expires on")
			and notified(GM, "Management review due by"))

	step("General Manager", "Audit, Risk and Impartiality › Company Registration › + Add; daily alerts",
		 "Alerts before the register expires and before 12 months pass without a review", registration)

	frappe.set_user("Administrator")
	return steps, []
