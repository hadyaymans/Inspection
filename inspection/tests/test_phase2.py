"""Phase 2: request to certificate. Everything rolls back after each test."""

from unittest.mock import patch

import frappe
from frappe.model.workflow import apply_workflow
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, add_months, add_to_date, getdate, now_datetime, today

from inspection.tests.test_phase1 import insert, make_user, site_address

SALES = "p2-sales@example.com"
TM = "p2-technical@example.com"
SENIOR = "p2-senior@example.com"
GM = "p2-general@example.com"
QM = "p2-quality@example.com"
INSPECTOR = "p2-inspector@example.com"
INSPECTOR2 = "p2-inspector2@example.com"


def act(doc, user, action):
	frappe.set_user(user)
	result = apply_workflow(frappe.get_doc(doc.doctype, doc.name).as_dict(), action)
	frappe.set_user("Administrator")
	return result


def as_user(user, fn, *args, **kwargs):
	frappe.set_user(user)
	try:
		return fn(*args, **kwargs)
	finally:
		frappe.set_user("Administrator")


class TestPhase2(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		make_user(SALES, "Sales User")
		make_user(TM, "Technical Manager")
		make_user(SENIOR, "Senior Inspection Engineer")
		make_user(GM, "General Manager")
		make_user(QM, "Quality Manager")
		make_user(INSPECTOR, "Inspector", "Employee")
		make_user(INSPECTOR2, "Inspector", "Employee")
		self.company = frappe.defaults.get_global_default("company")
		frappe.db.set_single_value("Inspection Settings", "min_scheduling_lead_days", 1)
		frappe.clear_document_cache("Inspection Settings", "Inspection Settings")

		group = frappe.db.get_value("Item Group", {"is_group": 0}) or "All Item Groups"
		insert({"doctype": "Item", "item_code": "P2-SVC", "item_name": "Crane inspection", "item_group": group,
				"is_stock_item": 0, "stock_uom": "Nos"})
		insert({"doctype": "Equipment Category", "category_name": "P2 Lifting"})
		insert({"doctype": "Equipment Type", "type_code": "P2-CRN", "type_name": "P2 Mobile Crane",
				"equipment_category": "P2 Lifting", "service_item": "P2-SVC", "default_certificate_period": "12"})
		insert({"doctype": "Reference Standard", "standard_code": "P2-STD", "title": "P2 crane standard",
				"acceptance_criteria": [{"parameter": "Hook wear", "min_value": 0, "max_value": 5, "unit": "%"}]})
		insert({"doctype": "Inspection Method", "method_code": "P2-VT", "method_name": "Visual and load test",
				"reference_standard": "P2-STD"})
		template = as_user(SENIOR, insert, {
			"doctype": "Inspection Checklist Template", "template_code": "P2-CL", "template_name": "Crane",
			"equipment_type": "P2-CRN", "inspection_method": "P2-VT",
			"items": [
				{"section": "Hook", "item_text": "Hook wear", "result_type": "Measured Value",
				 "reference_standard": "P2-STD", "parameter": "Hook wear", "is_mandatory": 1},
				{"section": "Hook", "item_text": "Safety latch", "result_type": "Pass/Fail/N/A", "is_mandatory": 1,
				 "requires_photo": 1},
			],
		})
		act(template, SENIOR, "Prepare")
		act(template, TM, "Review")
		act(template, QM, "Approve")

		self.customer = insert({"doctype": "Customer", "customer_name": "P2 Customer", "customer_type": "Company",
								"email_id": "p2-client@example.com"}).name
		self.site = insert(site_address(self.customer, "P2 Yard")).name
		self.crane = insert({"doctype": "Client Equipment", "customer": self.customer, "site_address": self.site,
							 "equipment_type": "P2-CRN", "serial_no": "P2-SN-1"}).name
		self.lead = self.inspector(INSPECTOR, "P2 Lead")
		self.assistant = self.inspector(INSPECTOR2, "P2 Assistant")
		self.start = add_to_date(getdate(add_days(today(), 2)), hours=9)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	# ---------------------------------------------------------------- helpers
	def inspector(self, user, name, authorize=True):
		emp = insert({"doctype": "Employee", "first_name": name, "gender": frappe.get_all("Gender", pluck="name", limit=1)[0],
					  "date_of_birth": "1990-01-01", "date_of_joining": "2020-01-01", "company": self.company,
					  "is_inspector": 1, "inspector_category": "Senior", "user_id": user}).name
		if authorize:
			insert({"doctype": "Inspector Competency", "employee": emp, "issue_date": add_days(today(), -30),
					"expiry_date": add_months(today(), 12), "equipment_type": "P2-CRN"})
			from inspection.inspection.doctype.inspector_qualification.inspector_qualification import qualify

			qualify(emp, "P2-CRN")
			auth = as_user(TM, insert, {"doctype": "Inspector Authorization", "employee": emp,
				"inspector_category": "Senior", "valid_from": today(), "valid_to": add_months(today(), 6),
				"scope": [{"equipment_type": "P2-CRN"}]})
			act(auth, TM, "Prepare")
			act(auth, GM, "Approve")
		return emp

	def ordered_request(self):
		request = as_user(SALES, insert, {
			"doctype": "Inspection Request", "customer": self.customer, "address": self.site,
			"request_source": "Phone", "contact_email": "p2-buyer@example.com",
			"items": [{"equipment_type": "P2-CRN", "client_equipment": self.crane, "rate": 1000}],
		})
		act(request, SALES, "Send to Technical")
		frappe.db.set_value("Inspection Request Item", request.items[0].name,
							{"inspection_type": "PER", "inspection_method": "P2-VT"})
		request = act(request, TM, "Approve Scope")
		self.assertEqual(frappe.db.get_value("Inspection Request", request.name, "status"), "Service Order")

		from inspection.inspection.doctype.inspection_request.inspection_request import make_quotation

		quotation = as_user(SALES, make_quotation, request.name)
		quotation.insert()
		quotation.submit()
		self.assertEqual(quotation.total_taxes_and_charges, 150)  # 15% VAT on 1000
		self.assertTrue(quotation.valid_till)

		from erpnext.selling.doctype.quotation.quotation import make_sales_order

		order = make_sales_order(quotation.name)
		order.delivery_date = add_days(today(), 10)
		self.assertEqual(order.inspection_request, request.name)
		with self.assertRaises(frappe.ValidationError):  # no LPO
			order.insert()
		order.po_no, order.po_date = "LPO-77", today()
		order.insert()
		order.submit()
		self.assertEqual(frappe.db.get_value("Inspection Request", request.name, "status"), "Ordered")
		return frappe.get_doc("Inspection Request", request.name)

	def job(self, request, submit=True, **values):
		from inspection.inspection.doctype.inspection_request.inspection_request import make_work_order

		job = make_work_order(request.name)
		job.update({"scheduled_start": self.start, "scheduled_end": add_to_date(self.start, hours=4), **values})
		if not job.inspectors:
			job.append("inspectors", {"employee": self.lead, "team_role": "Lead"})
		job = as_user(TM, job.insert)
		if submit:
			as_user(TM, job.submit)
		return job

	def inspected_record(self, job, wear=2, latch="Pass"):
		as_user(INSPECTOR, job.start_job)
		name = as_user(INSPECTOR, job.make_inspection_record, job.equipment[0].name)
		record = frappe.get_doc("Inspection Record", name)
		record.items[0].measured_value = wear
		record.items[1].result = latch
		record.items[1].photo = "/files/latch.jpg"
		as_user(INSPECTOR, record.save)
		return record

	# ---------------------------------------------------------------- the whole crane
	def test_crane_from_request_to_certificate(self):
		request = self.ordered_request()
		job = self.job(request)
		self.assertEqual(frappe.db.get_value("Inspection Request", request.name, "status"), "Scheduled")
		record = self.inspected_record(job)
		self.assertEqual(record.computed_result, "Safe")
		job.reload()
		as_user(INSPECTOR, job.complete_job, "Dry", "Crane in good order")
		job.reload()
		self.assertEqual(job.status, "Completed")
		self.assertGreater(job.report_due_by, job.completed_on)

		act(record, INSPECTOR, "Send for Review")
		with self.assertRaises(frappe.ValidationError):  # inspector cannot review own work
			act(record, INSPECTOR, "Review")
		act(record, SENIOR, "Review")
		with self.assertRaises(frappe.ValidationError):  # reviewer cannot also approve
			frappe.get_doc("User", SENIOR).add_roles("Technical Manager")
			act(record, SENIOR, "Approve")
		with patch("frappe.sendmail") as sendmail:
			act(record, TM, "Approve")
		self.assertEqual(sendmail.call_args.kwargs["recipients"], ["p2-buyer@example.com"])

		record.reload()
		cert = frappe.get_doc("Inspection Certificate", record.certificate)
		self.assertTrue(cert.name.startswith(f"CERT-{getdate().year}-"))
		self.assertEqual((cert.status, cert.period_months, cert.docstatus), ("Valid", 12, 1))
		self.assertEqual(getdate(cert.valid_until), getdate(add_months(record.inspection_date, 12)))
		self.assertEqual(cert.emailed_to, "p2-buyer@example.com")
		self.assertTrue(cert.qr_data_uri().startswith("data:image/png;base64,"))
		equipment = frappe.get_doc("Client Equipment", self.crane)
		self.assertEqual((equipment.current_certificate, getdate(equipment.next_inspection_date)),
						 (cert.name, getdate(cert.next_inspection_date)))
		job.reload()
		self.assertEqual((job.status, job.report_status), ("Reported", "On Time"))
		self.assertEqual(frappe.db.get_value("Inspection Request", request.name, "status"), "Certified")

		with self.assertRaises(frappe.ValidationError):  # approved certificate is not edited
			cert.findings = "changed"
			cert.save()

		from erpnext.selling.doctype.sales_order.sales_order import make_sales_invoice

		invoice = make_sales_invoice(request.sales_order)
		self.assertEqual(invoice.inspection_request, request.name)
		invoice.insert()
		invoice.submit()
		self.assertEqual(frappe.db.get_value("Inspection Request", request.name, "status"), "Invoiced")

	def test_correction_supersedes_the_old_certificate(self):
		job = self.job(self.ordered_request())
		record = self.inspected_record(job)
		act(record, INSPECTOR, "Send for Review")
		act(record, SENIOR, "Review")
		act(record, TM, "Approve")
		old = frappe.db.get_value("Inspection Record", record.name, "certificate")
		act(record, TM, "Withdraw")
		self.assertEqual(frappe.db.get_value("Inspection Certificate", old, "status"), "Withdrawn")
		amended = frappe.copy_doc(frappe.get_doc("Inspection Record", record.name))
		amended.amended_from = record.name
		amended.docstatus = 0
		amended.workflow_state = "Draft"
		amended.certificate = None
		amended.approval_signatures = []
		amended.findings = "Corrected serial"
		as_user(INSPECTOR, amended.insert)
		act(amended, INSPECTOR, "Send for Review")
		act(amended, SENIOR, "Review")
		act(amended, TM, "Approve")
		new = frappe.db.get_value("Inspection Record", amended.name, "certificate")
		self.assertNotEqual(new, old)
		self.assertEqual(frappe.db.get_value("Inspection Certificate", old, ["status", "superseded_by"]),
						 ("Superseded", new))
		self.assertEqual(frappe.db.get_value("Inspection Certificate", new, "supersedes"), old)

	# ---------------------------------------------------------------- results
	def test_out_of_limits_is_unsafe_unless_tm_overrides(self):
		job = self.job(self.ordered_request())
		record = self.inspected_record(job, wear=7)
		self.assertEqual((record.items[0].out_of_limits, record.result), (1, "Unsafe"))
		record.result = "Safe"
		with self.assertRaises(frappe.ValidationError):  # inspector cannot change it
			as_user(INSPECTOR, record.save)
		record.reload()
		act(record, INSPECTOR, "Send for Review")
		record.reload()
		record.result = "Safe"
		with self.assertRaises(frappe.ValidationError):  # TM needs a reason
			as_user(TM, record.save)
		record.reload()
		record.result = "Safe"
		record.override_reason = "Re-measured with calibrated gauge: 4.8%"
		as_user(TM, record.save)
		self.assertEqual((record.computed_result, record.result), ("Unsafe", "Safe"))

	def test_unsafe_issues_a_report(self):
		job = self.job(self.ordered_request())
		record = self.inspected_record(job, latch="Fail")
		act(record, INSPECTOR, "Send for Review")
		act(record, SENIOR, "Review")
		act(record, TM, "Approve")
		cert = frappe.get_doc("Inspection Certificate", frappe.db.get_value("Inspection Record", record.name, "certificate"))
		self.assertTrue(cert.name.startswith("RPT-"))
		self.assertEqual((cert.document_type, cert.status, cert.valid_until), ("Report", "Unsafe", None))

	def test_mandatory_checks_and_photos(self):
		job = self.job(self.ordered_request())
		record = self.inspected_record(job)
		frappe.db.set_value("Inspection Record Item", record.items[1].name, "photo", None)
		with self.assertRaises(frappe.ValidationError):
			act(record, INSPECTOR, "Send for Review")

	# ---------------------------------------------------------------- scheduling rules
	def test_unauthorized_inspector_is_refused(self):
		make_user("p2-new@example.com", "Inspector")
		emp = self.inspector("p2-new@example.com", "P2 New", authorize=False)
		with self.assertRaises(frappe.ValidationError):
			self.job(self.ordered_request(), inspectors=[{"employee": emp, "team_role": "Lead"}])

	def test_double_booking_is_refused(self):
		request = self.ordered_request()
		self.job(request)
		with self.assertRaises(frappe.ValidationError):
			self.job(request, scheduled_start=add_to_date(self.start, hours=2),
					 scheduled_end=add_to_date(self.start, hours=6))
		self.job(request, scheduled_start=add_to_date(self.start, hours=4),
				 scheduled_end=add_to_date(self.start, hours=6))  # back to back is fine

	def test_conflict_of_interest_is_refused(self):
		insert({"doctype": "Inspector Conflict of Interest", "employee": self.lead, "customer": self.customer,
				"reason": "Brother works for the client"})
		with self.assertRaises(frappe.ValidationError):
			self.job(self.ordered_request())

	def test_expired_or_out_of_service_test_equipment_is_refused(self):
		request = self.ordered_request()
		asset = frappe.get_doc({"doctype": "Asset", "asset_name": "P2 Load cell", "item_code": "P2-SVC",
								"company": self.company, "requires_calibration": 1,
								"calibration_expiry": add_days(today(), 1), "service_status": "In Service"})
		asset.db_insert()
		with self.assertRaises(frappe.ValidationError):  # expires before the job ends
			self.job(request, test_equipment=[{"asset": asset.name}])
		frappe.db.set_value("Asset", asset.name, "calibration_expiry", add_months(today(), 3))
		frappe.db.set_value("Asset", asset.name, "service_status", "Out of Service")
		with self.assertRaises(frappe.ValidationError):
			self.job(request, test_equipment=[{"asset": asset.name}])
		frappe.db.set_value("Asset", asset.name, "service_status", "In Service")
		self.job(request, test_equipment=[{"asset": asset.name}])

	def test_lead_inspector_is_named(self):
		job = self.job(self.ordered_request())
		self.assertEqual(frappe.db.get_value("Inspection Work Order", job.name, "lead_inspector_name"), "P2 Lead")

	def test_equipment_brings_the_method_of_its_checklist(self):
		request = as_user(SALES, insert, {
			"doctype": "Inspection Request", "customer": self.customer, "address": self.site, "request_source": "Phone",
			"items": [{"equipment_type": "P2-CRN", "client_equipment": self.crane}],
		})
		self.assertEqual(request.items[0].inspection_method, "P2-VT")

	def test_method_needs_its_test_equipment(self):
		frappe.get_doc({"doctype": "Asset Category", "name": "P2 Load Cells",
						"asset_category_name": "P2 Load Cells"}).db_insert()
		method = frappe.get_doc("Inspection Method", "P2-VT")
		method.append("test_equipment_categories", {"asset_category": "P2 Load Cells"})
		method.save()
		request = self.ordered_request()
		with self.assertRaises(frappe.ValidationError):
			self.job(request)
		asset = frappe.get_doc({"doctype": "Asset", "asset_name": "P2 Load cell", "item_code": "P2-SVC",
								"asset_category": "P2 Load Cells", "company": self.company,
								"service_status": "In Service"})
		asset.db_insert()
		self.job(request, test_equipment=[{"asset": asset.name}])

	def test_inspector_sees_only_the_jobs_they_are_on(self):
		job = self.job(self.ordered_request(), inspectors=[])
		record = self.inspected_record(job)
		outsider = "p2-inspector2@example.com"
		for doctype, name in (("Inspection Work Order", job.name), ("Inspection Record", record.name)):
			self.assertIn(name, as_user(INSPECTOR, frappe.get_list, doctype, pluck="name"))
			self.assertNotIn(name, as_user(outsider, frappe.get_list, doctype, pluck="name"))
			self.assertFalse(frappe.has_permission(doctype, "read", name, user=outsider))
			self.assertTrue(frappe.has_permission(doctype, "read", name, user=INSPECTOR))
			self.assertIn(name, as_user(TM, frappe.get_list, doctype, pluck="name"))

	def test_inspector_performance_includes_the_to_day(self):
		from inspection.inspection.report.inspector_performance.inspector_performance import execute

		self.job(self.ordered_request())
		day = str(getdate(self.start))
		rows = execute({"from_date": day, "to_date": day})[1]
		self.assertIn(self.lead, [r.employee for r in rows])

	def test_job_needs_a_sales_order(self):
		request = self.ordered_request()
		frappe.db.set_value("Inspection Request", request.name, "sales_order", None)
		from inspection.inspection.doctype.inspection_request.inspection_request import make_work_order

		with self.assertRaises(frappe.ValidationError):
			make_work_order(request.name)

	def test_invoice_waits_for_the_certificate(self):
		request = self.ordered_request()
		from erpnext.selling.doctype.sales_order.sales_order import make_sales_invoice

		with self.assertRaises(frappe.ValidationError):
			make_sales_invoice(request.sales_order).insert()

	def test_late_report_is_flagged(self):
		from inspection.inspection.doctype.inspection_work_order.inspection_work_order import flag_late_reports

		job = self.job(self.ordered_request())
		frappe.db.set_value("Inspection Work Order", job.name,
							{"status": "Completed", "report_due_by": add_to_date(now_datetime(), hours=-1)})
		flag_late_reports()
		self.assertEqual(frappe.db.get_value("Inspection Work Order", job.name, "report_status"), "Late")
		self.assertTrue(frappe.db.exists("Notification Log", {"document_name": job.name, "for_user": TM}))

	def test_change_request_with_price_needs_revised_quotation(self):
		request = self.ordered_request()
		change = as_user(SALES, insert, {"doctype": "Inspection Change Request", "inspection_request": request.name,
			"change_type": "Scope", "description": "Add a second hook", "price_impact": 300})
		act(change, SALES, "Submit for Approval")
		with self.assertRaises(frappe.ValidationError):
			act(change, TM, "Approve")

	def test_technical_manager_writes_decision_notes_on_a_signed_change(self):
		request = self.ordered_request()
		change = as_user(SALES, insert, {"doctype": "Inspection Change Request", "inspection_request": request.name,
			"change_type": "Schedule", "description": "Move the visit to next week"})
		act(change, SALES, "Submit for Approval")
		frappe.set_user(TM)
		doc = frappe.get_doc("Inspection Change Request", change.name)
		doc.decision_notes = "Agreed after the shutdown date is confirmed."
		doc.save()  # the decision is not a change of the signed content
		doc.description = "Something else"
		with self.assertRaises(frappe.ValidationError):
			doc.save()  # what Sales signed stays as it was
		frappe.set_user("Administrator")
		act(change, TM, "Approve")
		self.assertEqual(frappe.db.get_value("Inspection Change Request", change.name, "decision_notes"),
						 "Agreed after the shutdown date is confirmed.")

	def test_a_declined_quotation_lets_the_request_be_cancelled(self):
		from inspection.inspection.doctype.inspection_request.inspection_request import make_quotation

		request = as_user(SALES, insert, {
			"doctype": "Inspection Request", "customer": self.customer, "address": self.site,
			"request_source": "Phone", "items": [{"equipment_type": "P2-CRN", "client_equipment": self.crane, "rate": 1000}],
		})
		act(request, SALES, "Send to Technical")
		frappe.db.set_value("Inspection Request Item", request.items[0].name, {"inspection_type": "PER", "inspection_method": "P2-VT"})
		act(request, TM, "Approve Scope")
		quotation = as_user(SALES, make_quotation, request.name)
		quotation.insert()
		quotation.submit()
		with self.assertRaises(frappe.ValidationError):
			act(request, TM, "Cancel")  # the quotation is still open
		frappe.set_user("Administrator")
		if not frappe.db.exists("Quotation Lost Reason", "P2 Postponed"):
			insert({"doctype": "Quotation Lost Reason", "order_lost_reason": "P2 Postponed"})
		as_user(SALES, frappe.get_doc("Quotation", quotation.name).declare_enquiry_lost, [{"lost_reason": "P2 Postponed"}], [])
		act(request, TM, "Cancel")
		self.assertEqual(frappe.db.get_value("Inspection Request", request.name, ["status", "docstatus"]), ("Cancelled", 2))

	def test_an_ordered_request_cannot_be_cancelled(self):
		request = self.ordered_request()
		with self.assertRaises(frappe.ValidationError):
			act(request, TM, "Cancel")

	def test_inspector_can_pick_the_equipment_for_a_service_log(self):
		frappe.set_user(INSPECTOR)
		self.assertTrue(frappe.has_permission("Asset", "read"))

	def test_register_hides_prices_from_technical_manager(self):
		from inspection.inspection.report.job_order_register.job_order_register import execute

		self.job(self.ordered_request())
		frappe.set_user(SENIOR)
		frappe.get_doc("User", SENIOR).add_roles("Technical Manager")
		columns, _rows = execute({})
		self.assertNotIn("grand_total", [c["fieldname"] for c in columns])
		frappe.set_user(SALES)
		columns, rows = execute({})
		self.assertIn("grand_total", [c["fieldname"] for c in columns])
