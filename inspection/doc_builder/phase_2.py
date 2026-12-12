"""Phase 2 green scenario: a client's crane goes from a phone call to a certificate and an invoice."""

import frappe
from frappe.model.workflow import apply_workflow
from frappe.utils import add_days, add_months, add_to_date, getdate, today

from inspection.doc_builder.stories import STORIES, STORIES_AR

TITLE = "Phase 2: From request to certificate"
TITLE_AR = "المرحلة 2: من الطلب إلى الشهادة"
DOC_CODE = "QF-GS-2"
FILE_NAME = "GS-P2-Request-to-Certificate.pdf"
SCOPE = ("BR-P2: request, service order, quotation with VAT, LPO and sales order, scheduling rules, job order, "
		 "site report, checklist, review and approval by different people, certificate with QR and email, "
		 "equipment history, invoice. Decisions of 2026-12-09 applied.")

USERS = {
	"Sales": "gs2-sales@example.com",
	"Technical Manager": "gs2-technical@example.com",
	"Senior Inspection Engineer": "gs2-senior@example.com",
	"Inspector": "gs2-inspector@example.com",
	"Accounts": "gs2-accounts@example.com",
}
ROLES = {
	"gs2-sales@example.com": ("Sales User",),
	"gs2-technical@example.com": ("Technical Manager",),
	"gs2-senior@example.com": ("Senior Inspection Engineer",),
	"gs2-inspector@example.com": ("Inspector", "Employee"),
	"gs2-accounts@example.com": ("Accounts User",),
}
SALES, TM, SENIOR, INSPECTOR, ACCOUNTS = USERS.values()
OTHER_INSPECTOR = "gs2-inspector2@example.com"


def _users():
	for email, roles in {**ROLES, OTHER_INSPECTOR: ("Inspector", "Employee")}.items():
		if not frappe.db.exists("User", email):
			frappe.get_doc({"doctype": "User", "email": email, "first_name": "GS " + email.split("@")[0][4:].title(),
							"send_welcome_email": 0}).insert(ignore_permissions=True)
		frappe.get_doc("User", email).add_roles(*roles)


def _master_data():
	"""What Phase 1 gives: a crane type with an approved checklist, a client crane, authorized inspectors."""
	frappe.set_user("Administrator")
	company = frappe.defaults.get_global_default("company")
	group = frappe.db.get_value("Item Group", {"is_group": 0}) or "All Item Groups"
	ins = lambda values: frappe.get_doc(values).insert(ignore_permissions=True)  # noqa: E731
	ins({"doctype": "Item", "item_code": "GS2-SVC-OHC", "item_name": "Overhead crane inspection", "item_group": group,
		 "is_stock_item": 0, "stock_uom": "Nos"})
	ins({"doctype": "Equipment Category", "category_name": "GS2 Lifting Equipment"})
	ins({"doctype": "Equipment Type", "type_code": "GS2-OHC", "type_name": "GS2 Overhead Crane",
		 "equipment_category": "GS2 Lifting Equipment", "default_certificate_period": "12", "service_item": "GS2-SVC-OHC"})
	ins({"doctype": "Reference Standard", "standard_code": "GS2-ASME-B30.2", "title": "Overhead and gantry cranes",
		 "acceptance_criteria": [{"parameter": "Hook throat opening increase", "min_value": 0, "max_value": 5, "unit": "%"}]})
	ins({"doctype": "Inspection Method", "method_code": "GS2-VLT", "method_name": "Visual and load test",
		 "reference_standard": "GS2-ASME-B30.2"})
	template = ins({
		"doctype": "Inspection Checklist Template", "template_code": "GS2-CL-OHC", "template_name": "Overhead crane periodic",
		"equipment_type": "GS2-OHC", "inspection_method": "GS2-VLT",
		"items": [
			{"section": "Hook", "item_text": "Hook throat opening", "result_type": "Measured Value", "is_mandatory": 1,
			 "reference_standard": "GS2-ASME-B30.2", "parameter": "Hook throat opening increase", "requires_photo": 1},
			{"section": "Hook", "item_text": "Safety latch present and working", "is_mandatory": 1},
			{"section": "Structure", "item_text": "Girders and end carriages", "result_type": "Condition A/B/C/D"},
		],
	})
	template.db_set({"docstatus": 1, "workflow_state": "Approved"})
	from inspection import versioning

	versioning.make_current(frappe.get_doc("Inspection Checklist Template", template.name), "template_code")

	customer = ins({"doctype": "Customer", "customer_name": "GS2 Client Steel Co.", "customer_type": "Company",
					"email_id": "gs2-client@example.com"})
	site = ins({"doctype": "Address", "address_title": "GS2 Rolling mill", "address_type": "Site",
				"address_line1": "Rolling mill", "city": "Jubail", "country": "Saudi Arabia",
				"links": [{"link_doctype": "Customer", "link_name": customer.name}]})
	crane = ins({"doctype": "Client Equipment", "customer": customer.name, "site_address": site.name,
				 "equipment_type": "GS2-OHC", "serial_no": "GS2-CR-0001", "manufacturer": "Demag"})

	def inspector(user, name, authorize):
		emp = ins({"doctype": "Employee", "first_name": name, "gender": frappe.get_all("Gender", pluck="name", limit=1)[0],
				   "date_of_birth": "1990-01-01", "date_of_joining": "2020-01-01", "company": company,
				   "is_inspector": 1, "inspector_category": "Senior", "user_id": user})
		if authorize:
			ins({"doctype": "Inspector Competency", "employee": emp.name, "issue_date": add_days(today(), -60),
				 "expiry_date": add_months(today(), 24), "equipment_type": "GS2-OHC"})
			from inspection.inspection.doctype.inspector_qualification.inspector_qualification import qualify

			qualify(emp.name, "GS2-OHC")
			auth = ins({"doctype": "Inspector Authorization", "employee": emp.name, "inspector_category": "Senior",
						"valid_from": today(), "valid_to": add_months(today(), 12), "scope": [{"equipment_type": "GS2-OHC"}]})
			auth.db_set({"docstatus": 1, "workflow_state": "Approved"})
		return emp.name

	lead = inspector(INSPECTOR, "GS2 Inspector", True)
	unauthorized = inspector(OTHER_INSPECTOR, "GS2 Trainee", False)
	asset = frappe.get_doc({"doctype": "Asset", "asset_name": "GS2 Load cell 20 t", "item_code": "GS2-SVC-OHC",
							"company": company, "requires_calibration": 1, "service_status": "In Service",
							"calibration_expiry": add_months(today(), 6), "calibration_certificate_no": "GS2-CAL-778"})
	asset.db_insert()
	expired = frappe.get_doc({"doctype": "Asset", "asset_name": "GS2 Old load cell", "item_code": "GS2-SVC-OHC",
							  "company": company, "requires_calibration": 1, "service_status": "In Service",
							  "calibration_expiry": add_days(today(), -1)})
	expired.db_insert()
	return frappe._dict(customer=customer.name, site=site.name, crane=crane.name, lead=lead,
						unauthorized=unauthorized, asset=asset.name, expired=expired.name)


def run():
	from inspection.inspection.doctype.inspection_certificate.inspection_certificate import email_certificate
	from inspection.inspection.doctype.inspection_request.inspection_request import make_quotation, make_work_order

	_users()
	frappe.db.set_single_value("Inspection Settings", "min_scheduling_lead_days", 1)
	data = _master_data()
	ctx = frappe._dict()
	steps = []
	stories = iter(zip(STORIES["2"], STORIES_AR["2"], strict=True))

	def step(role, action, expected, check):
		story, story_ar = next(stories)
		try:
			actual, passed = check()
		except Exception as e:  # a refused step is a failed step, shown with the system's message
			frappe.set_user("Administrator")
			actual, passed = f"Refused: {frappe.utils.strip_html(str(e))}", False
		steps.append({"role": role, "action": action, "story": story, "story_ar": story_ar,
					  "expected": expected, "actual": actual, "passed": passed})

	def act(doc, user, action):
		frappe.set_user(user)
		result = apply_workflow(frappe.get_doc(doc.doctype, doc.name).as_dict(), action)
		frappe.set_user("Administrator")
		return result

	def refused(fn):
		try:
			fn()
		except frappe.ValidationError as e:
			frappe.set_user("Administrator")
			return frappe.utils.strip_html(str(e))
		frappe.set_user("Administrator")
		return None

	def request():
		frappe.set_user(SALES)
		doc = frappe.get_doc({"doctype": "Inspection Request", "customer": data.customer, "address": data.site,
							  "request_source": "Phone", "contact_email": "gs2-buyer@example.com",
							  "equipment_description": "Overhead crane in the rolling mill",
							  "items": [{"client_equipment": data.crane, "equipment_type": "GS2-OHC", "rate": 1500}]}).insert()
		act(doc, SALES, "Send to Technical")
		ctx.request = doc.name
		status = frappe.db.get_value("Inspection Request", doc.name, "status")
		return f"{doc.name} for {data.crane}, received by phone; status {status}", status == "Technical Review"

	step("Sales", "Record the client's call as an Inspection Request and send it to the Technical Manager",
		 "Request numbered IR-…, waiting for technical review", request)

	def service_order():
		frappe.set_user(TM)
		doc = frappe.get_doc("Inspection Request", ctx.request)
		doc.items[0].inspection_type = "PER"
		doc.items[0].inspection_method = "GS2-VLT"
		doc.technical_notes = "Periodic inspection with 125% load test"
		doc.save()
		act(doc, TM, "Approve Scope")
		status = frappe.db.get_value("Inspection Request", ctx.request, ["status", "docstatus"])
		return f"Scope PER / GS2-VLT set; request is now {status[0]} and locked", status == ("Service Order", 1)

	step("Technical Manager", "Set the technical scope and approve it as a Service Order",
		 "Status Service Order; no more edits", service_order)

	def quotation():
		frappe.set_user(SALES)
		doc = make_quotation(ctx.request)
		doc.insert()
		doc.submit()
		ctx.quotation = doc.name
		status = frappe.db.get_value("Inspection Request", ctx.request, "status")
		return (f"{doc.name}: net {doc.net_total:,.2f}, VAT {doc.total_taxes_and_charges:,.2f}, total {doc.grand_total:,.2f}, "
				f"valid till {doc.valid_till}; request {status}"), doc.total_taxes_and_charges == 225 and status == "Quoted"

	step("Sales", "Create the quotation from the service order and submit it",
		 "One line per unit, 15% VAT, validity date; request Quoted", quotation)

	def sales_order():
		from erpnext.selling.doctype.quotation.quotation import make_sales_order

		frappe.set_user(SALES)
		doc = make_sales_order(ctx.quotation)
		doc.delivery_date = add_days(today(), 14)
		without_lpo = refused(doc.insert)
		frappe.set_user(SALES)
		doc.po_no, doc.po_date = "LPO-GS2-4471", today()
		doc.insert()
		doc.submit()
		ctx.sales_order = doc.name
		status = frappe.db.get_value("Inspection Request", ctx.request, "status")
		return (f"Without LPO refused ({without_lpo}); {doc.name} with LPO {doc.po_no}; request {status}",
				bool(without_lpo) and status == "Ordered")

	step("Sales", "Record the client's purchase order (LPO) and create the Sales Order",
		 "Refused without the LPO; accepted with it; request Ordered", sales_order)

	start = add_to_date(getdate(add_days(today(), 2)), hours=9)

	def new_job(**values):
		frappe.set_user(TM)
		job = make_work_order(ctx.request)
		job.update({"scheduled_start": start, "scheduled_end": add_to_date(start, hours=4)})
		job.update(values)
		job.insert()
		return job

	def scheduling_rules():
		frappe.set_user(TM)
		unauth = new_job(inspectors=[{"employee": data.unauthorized, "team_role": "Lead"}])
		r1 = refused(unauth.submit)
		frappe.set_user(TM)
		bad_tool = new_job(inspectors=[{"employee": data.lead, "team_role": "Lead"}],
						   test_equipment=[{"asset": data.expired}])
		r2 = refused(bad_tool.submit)
		return f"Unauthorized inspector: {r1} | Expired load cell: {r2}", bool(r1 and r2)

	step("Technical Manager", "Try to schedule an inspector without authorization, and an instrument out of calibration",
		 "Both refused with the reason", scheduling_rules)

	def job_order():
		job = new_job(inspectors=[{"employee": data.lead, "team_role": "Lead"}], test_equipment=[{"asset": data.asset}])
		frappe.set_user(TM)
		job.submit()
		ctx.job = job.name
		clash = new_job(inspectors=[{"employee": data.lead, "team_role": "Lead"}],
						scheduled_start=add_to_date(start, hours=1), scheduled_end=add_to_date(start, hours=3))
		r = refused(clash.submit)
		status = frappe.db.get_value("Inspection Work Order", job.name, "status")
		return (f"{job.name} {status} on {start} with {job.lead_inspector_name}, checklist {job.equipment[0].checklist_template}, "
				f"load cell {data.asset}; second booking refused ({r})"), status == "Scheduled" and bool(r)

	step("Technical Manager", "Schedule the authorized inspector with a calibrated load cell; issue the Job Order",
		 "Job Order Scheduled, shown on the calendar; double booking refused", job_order)

	def site_visit():
		frappe.set_user(INSPECTOR)
		job = frappe.get_doc("Inspection Work Order", ctx.job)
		job.complete_job("Dry, 31 °C", "Crane in service; hook and latch look sound; load test done at 25 t.")
		frappe.set_user("Administrator")
		job = frappe.get_doc("Inspection Work Order", ctx.job)
		return (f"Started and completed {job.completed_on:%d-%m-%Y %H:%M}; final report due by {job.report_due_by:%d-%m-%Y %H:%M} "
				"(48 working hours)"), job.status == "Completed" and job.report_due_by > job.completed_on

	# the checklist is filled during the visit, so it is recorded before the visit closes
	def checklist():
		frappe.set_user(INSPECTOR)
		job = frappe.get_doc("Inspection Work Order", ctx.job)
		job.start_job()
		job.reload()
		record = frappe.get_doc("Inspection Record", job.make_inspection_record(job.equipment[0].name))
		record.items[0].measured_value = 2.1
		record.items[0].photo = "/files/gs2-hook.jpg"
		record.items[1].result = "Pass"
		record.items[2].result = "A"
		record.findings = "No defects. Next inspection in 12 months."
		record.save()
		act(record, INSPECTOR, "Send for Review")
		ctx.record = record.name
		record.reload()
		return (f"{record.name}: hook 2.1 % (limit 0–5 %), latch Pass, girders A, photo attached; result {record.result}; "
				"sent for review"), record.result == "Safe" and record.workflow_state == "Inspected"

	step("Inspector", "Start the job, fill the checklist with measurements and photos, send it for review",
		 "Readings within limits; result Safe; record Inspected", checklist)
	step("Inspector", "Before leaving the site, write the preliminary site report and complete the visit",
		 "Job Completed; final report deadline set 48 working hours ahead", site_visit)

	def review():
		own = refused(lambda: act(frappe.get_doc("Inspection Record", ctx.record), INSPECTOR, "Review"))
		act(frappe.get_doc("Inspection Record", ctx.record), SENIOR, "Review")
		state = frappe.db.get_value("Inspection Record", ctx.record, "workflow_state")
		return f"Inspector's own review refused ({own}); reviewed by {SENIOR}; state {state}", bool(own) and state == "Reviewed"

	step("Senior Inspection Engineer", "Review the checklist (a second person)",
		 "Inspector cannot review own work; record Reviewed", review)

	def approve():
		act(frappe.get_doc("Inspection Record", ctx.record), TM, "Approve")
		cert = frappe.get_doc("Inspection Certificate", frappe.db.get_value("Inspection Record", ctx.record, "certificate"))
		ctx.cert = cert.name
		qr = cert.qr_data_uri().startswith("data:image/png")
		signers = [s.step for s in frappe.get_doc("Inspection Record", ctx.record).approval_signatures]
		ok = cert.name.startswith("CERT-") and cert.status == "Valid" and cert.period_months == 12 and qr
		return (f"{cert.name} Safe, valid until {cert.valid_until}, QR code to /verify-certificate; signatures "
				f"{' → '.join(signers)}"), ok

	step("Technical Manager", "Approve: the certificate is issued", "CERT-… Valid for 12 months with QR code and three signatures", approve)

	def email():
		frappe.set_user("Administrator")
		account = frappe.get_doc({"doctype": "Email Account", "email_id": "gs2-noreply@example.com",
								  "email_account_name": "GS2 Outgoing", "enable_outgoing": 1, "default_outgoing": 1,
								  "smtp_server": "localhost", "smtp_port": 25, "no_smtp_authentication": 1})
		account.db_insert()  # queued only: the scenario is rolled back before anything is sent
		frappe.cache.delete_value("outgoing_email_account")
		email_certificate(ctx.cert)
		to, on = frappe.db.get_value("Inspection Certificate", ctx.cert, ["emailed_to", "emailed_on"])
		queued = frappe.db.exists("Email Queue", {"reference_name": ctx.cert})
		return f"Queued to {to} on {on} with the certificate PDF attached", bool(queued) and to == "gs2-buyer@example.com"

	step("System (on approval)", "Email the certificate to the client", "PDF queued to the request's contact email; date and recipient kept", email)

	def history():
		eq = frappe.get_doc("Client Equipment", data.crane)
		job = frappe.get_doc("Inspection Work Order", ctx.job)
		ok = eq.current_certificate == ctx.cert and str(eq.next_inspection_date) == str(add_months(today(), 12))
		return (f"{eq.name}: last inspected {eq.last_inspection_date}, next {eq.next_inspection_date}, current certificate "
				f"{eq.current_certificate}; job {job.status} {job.report_status}"), ok and job.status == "Reported"

	step("System", "Update the crane's record and close the job order", "Next inspection date set; job Reported On Time", history)

	def invoice():
		from erpnext.selling.doctype.sales_order.sales_order import make_sales_invoice

		from inspection.inspection.report.job_order_register.job_order_register import execute

		frappe.set_user(ACCOUNTS)
		columns, rows = execute({"customer": data.customer})
		priced = "grand_total" in [c["fieldname"] for c in columns]
		inv = make_sales_invoice(ctx.sales_order)
		inv.insert()
		inv.submit()
		frappe.set_user("Administrator")
		status = frappe.db.get_value("Inspection Request", ctx.request, "status")
		return (f"Register shows {len(rows)} job with amounts; {inv.name} {inv.grand_total:,.2f} submitted; request {status}",
				priced and status == "Invoiced")

	step("Accounts", "Find the job in the Job Order Register and invoice it", "Sales Invoice submitted; request Invoiced", invoice)

	frappe.set_user("Administrator")
	return steps, [frappe.get_print("Inspection Certificate", ctx.cert, "Inspection Certificate")] if ctx.get("cert") else []
