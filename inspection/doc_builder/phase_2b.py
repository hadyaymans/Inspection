"""Phase 2b green scenario: the same kind of job as phase 2, done from three screens only.

The request is the hub (the Sales Order is created by "Client accepted"), one dialog schedules both cranes,
the inspector works from "Inspector Today" and the reviewer and approver from "My Approvals".
"""

import frappe
from frappe.utils import add_days, add_to_date, getdate, today

from inspection.doc_builder import phase_2
from inspection.doc_builder.stories import STORIES, STORIES_AR

TITLE = "Phase 2b: Fewer screens"
TITLE_AR = "المرحلة 2ب: تبسيط الشغل وتقليل الشاشات"
DOC_CODE = "QF-GS-2B"
FILE_NAME = "GS-P2b-Fewer-Screens.pdf"
SCOPE = ("BR-P2b: the Inspection Request as the hub with a next-step button, quick add of equipment, automatic "
		 "Sales Order on client acceptance, one scheduling dialog, Inspector Today page, My Approvals page, "
		 "invoice from the hub. All phase 2 rules still apply. Decisions of 2026-12-10 applied.")

USERS = phase_2.USERS
SALES, TM, SENIOR, INSPECTOR, ACCOUNTS = USERS.values()


def run():
	from inspection.inspection.doctype.inspection_request import inspection_request as hub
	from inspection.inspection.page.inspection_approvals import inspection_approvals as approvals
	from inspection.inspection.page.inspector_today import inspector_today as field

	phase_2._users()
	frappe.db.set_single_value("Inspection Settings", "min_scheduling_lead_days", 1)
	data = phase_2._master_data()
	ctx = frappe._dict()
	steps = []
	stories = iter(zip(STORIES["2b"], STORIES_AR["2b"], strict=True))
	start = add_to_date(getdate(add_days(today(), 2)), hours=9)

	def step(role, action, expected, check):
		story, story_ar = next(stories)
		try:
			actual, passed = check()
		except Exception as e:  # a refused step is a failed step, shown with the system's message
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
		frappe.db.savepoint("gs2b")
		try:
			as_user(user, fn, *args)
		except frappe.ValidationError as e:
			frappe.db.rollback(save_point="gs2b")  # what Frappe does with a refused request
			return frappe.utils.strip_html(str(e))
		return None

	def next_step(user, action):
		from frappe.model.workflow import apply_workflow

		return as_user(user, apply_workflow, frappe.get_doc("Inspection Request", ctx.request), action)

	# ------------------------------------------------------------------ 1. request with quick add
	def request():
		second = as_user(SALES, frappe.get_doc({
			"doctype": "Client Equipment", "customer": data.customer, "site_address": data.site,
			"equipment_type": "GS2-OHC", "serial_no": "GS2-CR-0002", "manufacturer": "Konecranes"}).insert)
		ctx.cranes = [data.crane, second.name]
		doc = as_user(SALES, frappe.get_doc({
			"doctype": "Inspection Request", "customer": data.customer, "address": data.site,
			"request_source": "Phone", "contact_email": "gs2-buyer@example.com",
			"items": [{"client_equipment": c, "equipment_type": "GS2-OHC", "rate": 1500} for c in ctx.cranes]}).insert)
		ctx.request = doc.name
		next_step(SALES, "Send to Technical")
		status = frappe.db.get_value("Inspection Request", doc.name, "status")
		return (f"{doc.name} for {', '.join(ctx.cranes)} (second crane {second.name} added from the request); "
				f"status {status}"), status == "Technical Review"

	step("Sales", "Record the call on the Inspection Request, add the client's second crane from it (Add › Equipment), "
		 "press Next: Send to Technical", "Both cranes on the request; status Technical Review", request)

	# ------------------------------------------------------------------ 2. scope
	def scope():
		doc = frappe.get_doc("Inspection Request", ctx.request)
		for row in doc.items:
			row.inspection_type, row.inspection_method = "PER", "GS2-VLT"
		as_user(TM, doc.save)
		next_step(TM, "Approve Scope")
		p = hub.get_progress(ctx.request)
		return f"Scope set for both cranes; hub stage {p['stage']}", p["stage"] == "Service Order"

	step("Technical Manager", "Set the inspection type on each row and press Next: Approve Scope",
		 "Hub shows stage Service Order", scope)

	# ------------------------------------------------------------------ 3. quotation
	def quotation():
		doc = as_user(SALES, hub.make_quotation, ctx.request)
		as_user(SALES, doc.insert)
		as_user(SALES, doc.submit)
		p = hub.get_progress(ctx.request)
		return (f"{doc.name}: total {doc.grand_total:,.2f} incl. VAT {doc.total_taxes_and_charges:,.2f}; hub stage "
				f"{p['stage']}"), p["stage"] == "Quoted" and doc.total_taxes_and_charges == 450

	step("Sales", "Press Next: Create Quotation, then submit it", "Quotation with 15% VAT; hub stage Quoted", quotation)

	# ------------------------------------------------------------------ 4. client accepted
	def accepted():
		without = refused(SALES, hub.accept_quotation, ctx.request, "", today())
		order = as_user(SALES, hub.accept_quotation, ctx.request, "LPO-GS2B-5120", today())
		so = frappe.db.get_value("Sales Order", order, ["docstatus", "po_no"], as_dict=True)
		p = hub.get_progress(ctx.request)
		return (f"Without LPO refused ({without}); {order} created and submitted automatically with LPO {so.po_no}; "
				f"hub stage {p['stage']}"), bool(without) and so.docstatus == 1 and p["stage"] == "Ordered"

	step("Sales", "Press Next: Client Accepted and enter the LPO number and date",
		 "Refused without the LPO; with it the Sales Order is created and submitted with no extra screen; stage Ordered",
		 accepted)

	# ------------------------------------------------------------------ 5. one scheduling dialog
	def rows(lead):
		return [{"client_equipment": c, "lead_inspector": lead, "scheduled_start": str(start),
				 "scheduled_end": str(add_to_date(start, hours=6))} for c in ctx.cranes]

	def schedule():
		r = refused(TM, hub.schedule_jobs, ctx.request, rows(data.unauthorized))
		jobs = as_user(TM, hub.schedule_jobs, ctx.request, rows(data.lead), [{"asset": data.asset}])
		ctx.job = jobs[0]
		job = frappe.get_doc("Inspection Work Order", ctx.job)
		p = hub.get_progress(ctx.request)
		return (f"Trainee refused for the whole dialog ({r}); then {len(jobs)} job order {ctx.job} {job.status} with "
				f"{len(job.equipment)} cranes and load cell {data.asset}; hub stage {p['stage']}"), (
			bool(r) and len(jobs) == 1 and len(job.equipment) == 2 and p["stage"] == "Scheduled")

	step("Technical Manager", "Press Next: Schedule; pick the lead inspector and time for all rows and the load cell",
		 "An unauthorized inspector is refused and nothing is saved; then one job order for both cranes, Scheduled",
		 schedule)

	# ------------------------------------------------------------------ 6. inspector today
	def today_page():
		jobs = as_user(INSPECTOR, field.get_jobs, str(getdate(start)))["jobs"]
		as_user(INSPECTOR, field.start_job, ctx.job)
		job = frappe.get_doc("Inspection Work Order", ctx.job)
		ctx.records = []
		for row in job.equipment:
			name = as_user(INSPECTOR, field.open_record, ctx.job, row.name)
			items = as_user(INSPECTOR, field.get_record, name)["items"]
			entries = [
				{"name": items[0]["name"], "measured_value": 2.1, "photo": "/files/gs2-hook.jpg"},
				{"name": items[1]["name"], "result": "Pass"},
				{"name": items[2]["name"], "result": "A"},
			]
			sent = as_user(INSPECTOR, field.send_for_review, name, entries, "No defects.")
			ctx.records.append((name, sent["workflow_state"], sent["computed_result"]))
		return (f"Today page listed {[j.name for j in jobs]}; job started; checklists "
				f"{', '.join(f'{n} {r} {s}' for n, s, r in ctx.records)}"), (
			[j.name for j in jobs] == [ctx.job] and all(s == "Inspected" and r == "Safe" for _n, s, r in ctx.records))

	step("Inspector", "Open Inspector Today on the phone, press Start Job, fill each crane's checklist and Send for Review",
		 "Only the inspector's own job is listed; both checklists Safe and Inspected", today_page)

	def site_visit():
		as_user(INSPECTOR, field.complete_job, ctx.job, "Dry", "Both cranes in service; load test done at 25 t.")
		job = frappe.get_doc("Inspection Work Order", ctx.job)
		return f"Job {job.status}; final report due by {job.report_due_by:%d-%m-%Y %H:%M}", job.status == "Completed"

	step("Inspector", "Press Complete Site Visit and write the preliminary findings", "Job Completed; 48-hour clock started",
		 site_visit)

	# ------------------------------------------------------------------ 7. my approvals
	def review():
		own = as_user(INSPECTOR, approvals.get_pending)["records"]
		pending = as_user(SENIOR, approvals.get_pending)["records"]
		for r in pending:
			as_user(SENIOR, approvals.act, r["name"], "Review")
		return (f"Inspector sees {len(own)} of their own; reviewer sees {len(pending)} with summary and preview and "
				"presses Review on each"), not own and len(pending) == 2

	step("Senior Inspection Engineer", "Open My Approvals, read each summary, press Review",
		 "The inspector sees nothing to approve; the reviewer reviews both records in place", review)

	def approve():
		certs = []
		for name, _s, _r in ctx.records:
			certs.append(as_user(TM, approvals.act, name, "Approve")["certificate"])
		ctx.certs = certs
		p = hub.get_progress(ctx.request)
		return f"Issued {', '.join(certs)}; hub stage {p['stage']}", (
			all(c and c.startswith("CERT-") for c in certs) and p["stage"] == "Certified")

	step("Technical Manager", "Open My Approvals and press Approve on each record",
		 "Two certificates issued and sent automatically; hub stage Certified", approve)

	# ------------------------------------------------------------------ 8. invoice from the hub
	def invoice():
		inv = as_user(ACCOUNTS, hub.make_sales_invoice, ctx.request)
		as_user(ACCOUNTS, inv.insert)
		as_user(ACCOUNTS, inv.submit)
		p = hub.get_progress(ctx.request)
		done = [r for r in p["rows"] if r["certificate"]]
		return (f"{inv.name} {inv.grand_total:,.2f} submitted; hub stage {p['stage']}; {len(done)} of {len(p['rows'])} "
				"cranes show their certificate on the hub"), p["stage"] == "Invoiced" and len(done) == 2

	step("Accounts", "Open the request and press Next: Create Invoice, then submit it",
		 "Invoice submitted; the hub shows every stage done and each crane's certificate", invoice)

	frappe.set_user("Administrator")
	attachments = [frappe.get_print("Inspection Certificate", ctx.certs[0], "Inspection Certificate")] if ctx.get("certs") else []
	return steps, attachments
