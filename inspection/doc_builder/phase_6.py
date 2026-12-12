"""Phase 6 green scenario: quality (1). A procedure is coded, signed by three people, distributed, revised through
a change request and a form withdrawn; the records register keeps its retention periods; the BR's example runs end
to end (complaint -> independent investigation -> nonconformity -> corrective action, 3 follow-ups -> effective ->
client satisfied -> closed); a dissatisfied survey reaches the Quality Manager. Decisions of 2026-12-12: retention
defaults that the Quality Manager can edit.
"""

import frappe
from frappe.model.workflow import apply_workflow
from frappe.utils import add_days, add_months, add_to_date, getdate, today

from inspection.doc_builder import phase_2
from inspection.doc_builder.stories import STORIES, STORIES_AR

TITLE = "Phase 6: Quality (1): documents, records, complaints and corrective action"
TITLE_AR = "المرحلة 6: الجودة (1): الوثائق والسجلات والشكاوى والإجراءات التصحيحية"
DOC_CODE = "QF-GS-6"
FILE_NAME = "GS-P6-Quality-I.pdf"
SCOPE = ("BR-P6: controlled documents (code, issue/revision 01/00, prepare-review-approve, distribution with receipt "
		 "and withdrawal, periodic review, change request, external documents, master list), the records register "
		 "with retention and disposal, complaints and appeals with e-mails to the client, customer satisfaction "
		 "survey, nonconformity report, corrective action with follow-ups and effectiveness. Decisions of 2026-12-12 "
		 "applied.")

QM, GM, STAFF, QM2 = ("gs6-quality@example.com", "gs6-general@example.com", "gs6-staff@example.com",
					  "gs6-auditor@example.com")
ROLES = {QM: ("Quality Manager", "Employee"), GM: ("General Manager",), STAFF: ("Employee",),
		 QM2: ("Quality Manager", "Employee")}
SALES, TM, SENIOR, INSPECTOR, ACCOUNTS = phase_2.USERS.values()
USERS = {**phase_2.USERS, "Quality Manager": QM, "General Manager": GM, "Staff member": STAFF,
		 "Second Quality Manager": QM2}
DOC = "inspection.inspection.doctype"


def run():
	from inspection.inspection.doctype.inspection_request import inspection_request as hub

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
	stories = iter(zip(STORIES["6"], STORIES_AR["6"], strict=True))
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
		frappe.db.savepoint("gs6")
		try:
			as_user(user, fn, *args)
		except (frappe.ValidationError, frappe.PermissionError) as e:
			frappe.db.rollback(save_point="gs6")
			return frappe.utils.strip_html(str(e)) or type(e).__name__
		return None

	def act(user, doc, action):
		return as_user(user, apply_workflow, frappe.get_doc(doc.doctype, doc.name), action)

	def call(user, path, *args):
		return as_user(user, frappe.get_attr(f"{DOC}.{path}"), *args)

	def employee(name, user):
		existing = frappe.db.get_value("Employee", {"user_id": user})
		return existing or frappe.get_doc({
			"doctype": "Employee", "first_name": name, "gender": gender, "date_of_birth": "1990-01-01",
			"date_of_joining": "2020-01-01", "company": company, "user_id": user}).insert(ignore_permissions=True).name

	ctx.staff = employee("GS6 Mona Said", STAFF)
	ctx.qm2 = employee("GS6 Tarek Fouad", QM2)
	dept = frappe.db.get_value("Department", {"department_name": "GS6 Quality"}) or frappe.get_doc({
		"doctype": "Department", "department_name": "GS6 Quality", "company": company}).insert(ignore_permissions=True).name
	frappe.db.set_value("Department", dept, "short_code", "GQ6")

	def approve(doc):
		act(TM, doc, "Prepare")
		act(QM, doc, "Review")
		act(GM, doc, "Approve")
		return frappe.get_doc("Quality Document", doc.name)

	def change_request(doc, change_type):
		cr = as_user(STAFF, frappe.get_doc({"doctype": "Document Change Request", "quality_document": doc.name,
											 "change_type": change_type, "reason": "Feedback from the inspectors"}).insert)
		act(STAFF, cr, "Send for Approval")
		act(QM, cr, "Approve")
		return cr.name

	# ------------------------------------------------------------------ 1. a new procedure, three signatures
	def procedure():
		doc = as_user(TM, frappe.get_doc({
			"doctype": "Quality Document", "document_type": "Procedure", "department": dept,
			"title": "GS6 Handling of complaints and appeals", "purpose": "How complaints and appeals are received, "
			"investigated by someone not involved, answered and closed (ISO/IEC 17020 7.5, 7.6)."}).insert)
		act(TM, doc, "Prepare")
		act(QM, doc, "Review")
		same = refused(QM, apply_workflow, frappe.get_doc("Quality Document", doc.name), "Approve")
		act(GM, doc, "Approve")
		ctx.v1 = frappe.get_doc("Quality Document", doc.name)
		return (f"{ctx.v1.doc_code} issue {ctx.v1.issue_revision}: prepared by the TM, reviewed by the QM, approved by "
				f"the GM; the reviewer approving too was refused ({same}); next review {ctx.v1.next_review_date}"), (
			ctx.v1.document_status == "Current" and ctx.v1.issue_revision == "01/00" and bool(same))

	step("Technical Manager / Quality Manager / General Manager",
		 "Quality › Quality Document › + Add › Prepare › Review › Approve",
		 "Code given by the system, issue 01/00, three different signers", procedure)

	# ------------------------------------------------------------------ 2. distribution and receipt
	def distribution():
		doc = frappe.get_doc("Quality Document", ctx.v1.name)
		for holder in (ctx.staff, data.lead):
			doc.append("distribution", {"holder": holder, "copy_no": str(len(doc.distribution) + 1)})
		as_user(QM, doc.save)
		doc.reload()
		call(STAFF, "quality_document.quality_document.acknowledge_receipt", doc.name, doc.distribution[0].name)
		other = refused(STAFF, frappe.get_attr(f"{DOC}.quality_document.quality_document.acknowledge_receipt"),
						doc.name, doc.distribution[1].name)
		doc.reload()
		return (f"2 controlled copies issued; {doc.distribution[0].holder_name} confirmed receipt on "
				f"{doc.distribution[0].received_on}; confirming someone else's copy refused ({other})"), (
			bool(doc.distribution[0].received_on) and bool(other))

	step("Quality Manager / Employee", "Quality Document › Copies Issued › Save; Confirm Receipt",
		 "Each holder confirms their own copy", distribution)

	# ------------------------------------------------------------------ 3. revision through a change request
	def revision():
		cr = change_request(ctx.v1, "Revision")
		v2 = frappe.get_doc("Quality Document",
							call(TM, "document_change_request.document_change_request.make_new_version", cr))
		v2 = approve(v2)
		v1 = frappe.get_doc("Quality Document", ctx.v1.name)
		v1.append("distribution", {"holder": ctx.qm2})
		why = refused(QM, v1.save)
		ctx.v2 = v2.name
		return (f"{cr} approved by the QM; {v2.name} ({v2.issue_revision}) is current; {v1.issue_revision} is "
				f"{v1.document_status}, its copies withdrawn on {v1.distribution[0].withdrawn_on}, kept until "
				f"{v1.archive_until}; distributing it refused ({why})"), (
			v2.issue_revision == "01/01" and v1.document_status == "Superseded" and bool(why))

	step("Employee / Quality Manager", "Request a Change › Send for Approval › Approve › Create New Version › sign-off",
		 "Revision 01/01 replaces 01/00; the old copies are withdrawn", revision)

	# ------------------------------------------------------------------ 4. withdrawal and an external document
	def withdraw():
		form = approve(as_user(TM, frappe.get_doc({"doctype": "Quality Document", "document_type": "Form",
													"department": dept, "title": "GS6 Old complaint form"}).insert))
		cr = change_request(form, "Withdraw")
		call(QM, "document_change_request.document_change_request.withdraw_document", cr)
		form = frappe.get_doc("Quality Document", form.name)
		form.append("distribution", {"holder": ctx.staff})
		why = refused(QM, form.save)
		ext = approve(as_user(TM, frappe.get_doc({"doctype": "Quality Document", "document_type": "External Document",
												   "title": "ISO/IEC 17020:2012", "publisher": "ISO",
												   "external_reference": "ISO/IEC 17020", "external_edition": "2012"}).insert))
		return (f"{form.name} withdrawn: {form.document_status}, archived until {form.archive_until}; distributing it "
				f"refused ({why}); external document {ext.doc_code} recorded"), (
			form.document_status == "Obsolete" and bool(why) and ext.doc_code.startswith("EXT-")
			and str(form.archive_until) == str(add_months(today(), 60)))

	step("Quality Manager", "Change request › Withdraw › Withdraw Document; Quality Document › External Document",
		 "A withdrawn document is archived 5 years and cannot be distributed", withdraw)

	# ------------------------------------------------------------------ 5. records register
	def register():
		rows = frappe.get_all("Record Type", fields=["name", "retention_years", "retention_starts", "custodian"])
		cert = next(r for r in rows if r.name == "Inspection certificates and reports")
		capa = frappe.get_doc("Record Type", "Corrective and preventive actions")
		capa.retention_years = 6
		as_user(QM, capa.save)
		staff = refused(STAFF, frappe.get_doc("Record Type", "Complaints and appeals").save)
		return (f"{len(rows)} record types; certificates {cert.retention_years} years ({cert.custodian}); the QM "
				f"changed corrective actions to 6 years; an employee may not ({staff})"), (
			cert.retention_years == 10 and bool(staff) and len(rows) >= 15)

	step("Quality Manager", "Quality › Record Type", "Each kind of record has a place, custodian, period and disposal",
		 register)

	# ------------------------------------------------------------------ 6. complaint received, independent investigator
	def complaint():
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
		as_user(SALES, hub.accept_quotation, req.name, "LPO-GS6-1", today())
		jobs = as_user(TM, hub.schedule_jobs, req.name, [{
			"client_equipment": data.crane, "lead_inspector": data.lead, "scheduled_start": str(start),
			"scheduled_end": str(add_to_date(start, hours=5))}], [{"asset": data.asset}])
		c = as_user(QM, frappe.get_doc({
			"doctype": "Complaint", "customer": data.customer, "contact_person": "Plant manager",
			"contact_email": "gs6-client@example.com", "channel": "E-mail", "job_order": jobs[0],
			"subject": "Certificate arrived a week late",
			"description": "The crane certificate came a week after the visit and the crane stood idle."}).insert)
		as_user(QM, c.acknowledge)
		c.investigator = data.lead
		lead = refused(QM, c.save)
		c.reload()
		c.investigator = ctx.qm2
		as_user(QM, c.save)
		ctx.complaint = c.name
		mails = frappe.db.count("Email Queue", {"reference_name": c.name})
		return (f"{c.name} acknowledged, e-mail to the client queued ({mails}); the job's inspector was listed as "
				f"concerned and refused as investigator ({lead}); {c.investigator_name} investigates"), (
			c.status == "Under Investigation" and bool(lead) and mails == 1)

	step("Quality Manager", "Quality › Complaint › + Add › Acknowledge; Investigator",
		 "The client is told; someone not involved investigates", complaint)

	# ------------------------------------------------------------------ 7. nonconformity and corrective action
	def capa():
		c = frappe.get_doc("Complaint", ctx.complaint)
		c.update({"justified": "Justified", "findings": "The report waited 5 days in the review queue.",
				  "response": "You are right. Reports are now reviewed by two engineers every day."})
		as_user(QM, c.save)
		ncr = frappe.get_doc("Nonconformity Report", as_user(QM, c.raise_nonconformity))
		action = frappe.get_doc("Corrective Action", as_user(QM, ncr.make_corrective_action, ctx.staff))
		action.update({"root_cause": "A single reviewer for every report", "action_plan": "Second reviewer; daily list"})
		for days, state in ((21, "On Track"), (14, "Delayed"), (7, "Completed")):
			action.append("follow_ups", {"follow_up_date": add_days(today(), -days), "done_by": ctx.qm2,
										 "progress": f"Checked the review list ({days} days ago)", "state": state})
		as_user(QM, action.save)
		ctx.ncr, ctx.capa = ncr.name, action.name
		return (f"{ncr.name} raised from the complaint; {action.name} with {len(action.follow_ups)} follow-ups is "
				f"{action.status}"), action.status == "Pending Verification" and len(action.follow_ups) == 3

	step("Quality Manager / Responsible", "Complaint › Raise Nonconformity; Nonconformity Report › Create › Corrective Action › Follow-ups",
		 "The action is followed up three times", capa)

	# ------------------------------------------------------------------ 8. effective, client satisfied, closed
	def close():
		action = frappe.get_doc("Corrective Action", ctx.capa)
		action.update({"effectiveness_result": "Effective", "verified_by": ctx.staff, "verified_on": today(),
					   "effectiveness_evidence": "No late report in four weeks"})
		self_check = refused(QM, action.save)
		action.reload()
		action.update({"effectiveness_result": "Effective", "verified_by": ctx.qm2, "verified_on": today(),
					   "effectiveness_evidence": "No late report in four weeks"})
		as_user(QM, action.save)
		c = frappe.get_doc("Complaint", ctx.complaint)
		as_user(QM, c.send_response)
		early = refused(QM, c.close)
		c.reload()
		c.update({"client_satisfied": 1, "satisfaction_note": "Phone call with the plant manager"})
		as_user(QM, c.save)
		as_user(QM, c.close)
		ncr = frappe.db.get_value("Nonconformity Report", ctx.ncr, "status")
		mails = frappe.db.count("Email Queue", {"reference_name": c.name})
		return (f"The responsible verifying their own action refused ({self_check}); verified effective by another "
				f"person, {ctx.ncr} {ncr}; closing before the client was satisfied refused ({early}); {c.name} "
				f"{c.status}; {mails} e-mails to the client"), (
			bool(self_check) and ncr == "Closed" and bool(early) and c.status == "Closed" and mails == 3)

	step("Quality Manager", "Corrective Action › Effective › Save; Complaint › Send Response › Client Is Satisfied › Close",
		 "Closed only after the fix worked and the client is satisfied", close)

	# ------------------------------------------------------------------ 9. survey and master list
	def survey():
		from inspection.inspection.report.document_master_list.document_master_list import execute

		s = frappe.get_doc({"doctype": "Customer Satisfaction Survey", "customer": data.customer,
							"contact_person": "Plant manager", "comments": "Reports are slow."})
		s.set_questions()
		for row, score in zip(s.answers, (3, 4, 1, 2, 2), strict=True):
			row.score = score
		as_user(QM, s.insert)
		told = frappe.db.exists("Notification Log", {"for_user": QM, "document_name": s.name})
		rows = execute({"department": dept, "status": "All"})[1]
		listed = {r.name: r.document_status for r in rows}
		return (f"{s.name} scored {s.average_score:g}% ({s.result}), the QM was notified: {bool(told)}; master list "
				f"shows {len(rows)} versions: {listed}"), (
			s.result == "Dissatisfied" and bool(told) and listed.get(ctx.v2) == "Current"
			and listed.get(ctx.v1.name) == "Superseded")

	step("Sales / Quality Manager", "Quality › Customer Satisfaction Survey; Reports › Document Master List",
		 "A low score reaches the QM; the master list shows every version", survey)

	frappe.set_user("Administrator")
	return steps, []
