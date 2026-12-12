"""Phase 2b: fewer screens. The hub, the automatic Sales Order, one-dialog scheduling, the inspector's
Today page and My Approvals. Everything rolls back after each test; the phase 2 rules must still hold."""

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_to_date, getdate, today

from inspection.inspection.doctype.inspection_request import inspection_request as hub
from inspection.inspection.page.inspection_approvals import inspection_approvals as approvals
from inspection.inspection.page.inspector_today import inspector_today as field
from inspection.tests.test_phase1 import insert, make_user
from inspection.tests import test_phase2
from inspection.tests.test_phase2 import INSPECTOR, INSPECTOR2, SALES, SENIOR, TM, act, as_user


class TestPhase2b(IntegrationTestCase):
	setUp = test_phase2.TestPhase2.setUp
	tearDown = test_phase2.TestPhase2.tearDown
	inspector = test_phase2.TestPhase2.inspector

	# ---------------------------------------------------------------- helpers
	def quoted_request(self, machines=1, submit=True):
		equipment = [self.crane] + [
			insert({"doctype": "Client Equipment", "customer": self.customer, "site_address": self.site,
					"equipment_type": "P2-CRN", "serial_no": f"P2B-SN-{i}"}).name
			for i in range(2, machines + 1)
		]
		request = as_user(SALES, insert, {
			"doctype": "Inspection Request", "customer": self.customer, "address": self.site,
			"request_source": "Phone", "contact_email": "p2-buyer@example.com",
			"items": [{"equipment_type": "P2-CRN", "client_equipment": e, "rate": 1000} for e in equipment],
		})
		act(request, SALES, "Send to Technical")
		for row in request.items:
			frappe.db.set_value("Inspection Request Item", row.name,
								{"inspection_type": "PER", "inspection_method": "P2-VT"})
		act(request, TM, "Approve Scope")
		quotation = as_user(SALES, hub.make_quotation, request.name)
		quotation.insert()
		if submit:
			quotation.submit()
		return frappe.get_doc("Inspection Request", request.name)

	def ordered(self, machines=1):
		request = self.quoted_request(machines)
		as_user(SALES, hub.accept_quotation, request.name, "LPO-2B", today())
		return frappe.get_doc("Inspection Request", request.name)

	def row(self, equipment, lead=None, assistant=None, start=None, hours=4):
		start = start or self.start
		return {"client_equipment": equipment, "lead_inspector": lead or self.lead, "assistant": assistant,
				"scheduled_start": str(start), "scheduled_end": str(add_to_date(start, hours=hours))}

	def scheduled(self, machines=1):
		request = self.ordered(machines)
		rows = as_user(TM, hub.get_schedule_defaults, request.name)["rows"]
		jobs = as_user(TM, hub.schedule_jobs, request.name, [self.row(r["client_equipment"]) for r in rows])
		return request, frappe.get_doc("Inspection Work Order", jobs[0])

	def filled_record(self, job, wear=2, latch="Pass"):
		as_user(INSPECTOR, field.start_job, job.name)
		name = as_user(INSPECTOR, field.open_record, job.name, job.equipment[0].name)
		record = as_user(INSPECTOR, field.get_record, name)
		wear_row, latch_row = record["items"]
		as_user(INSPECTOR, field.save_record, name, [
			{"name": wear_row["name"], "measured_value": wear},
			{"name": latch_row["name"], "result": latch, "photo": "/files/latch.jpg"},
		], "All good")
		return name

	# ---------------------------------------------------------------- S2: the client accepted
	def test_client_accepted_creates_the_sales_order(self):
		request = self.quoted_request()
		with self.assertRaises(frappe.ValidationError):  # no LPO number
			as_user(SALES, hub.accept_quotation, request.name, " ", today())
		order = as_user(SALES, hub.accept_quotation, request.name, "LPO-2B", today())
		so = frappe.get_doc("Sales Order", order)
		self.assertEqual((so.docstatus, so.po_no, so.inspection_request), (1, "LPO-2B", request.name))
		request.reload()
		self.assertEqual((request.status, request.sales_order, request.po_no), ("Ordered", order, "LPO-2B"))
		with self.assertRaises(frappe.ValidationError):  # only once
			as_user(SALES, hub.accept_quotation, request.name, "LPO-2B", today())

	def test_acceptance_needs_a_submitted_quotation(self):
		request = self.quoted_request(submit=False)
		with self.assertRaises(frappe.ValidationError):
			as_user(SALES, hub.accept_quotation, request.name, "LPO-2B", today())

	# ---------------------------------------------------------------- S3: one scheduling dialog
	def test_one_dialog_groups_rows_into_job_orders(self):
		request = self.ordered(machines=3)
		rows = as_user(TM, hub.get_schedule_defaults, request.name)["rows"]
		self.assertEqual(len(rows), 3)
		later = add_to_date(self.start, hours=5)
		jobs = as_user(TM, hub.schedule_jobs, request.name, [
			self.row(rows[0]["client_equipment"], assistant=self.assistant),
			self.row(rows[1]["client_equipment"], assistant=self.assistant),
			self.row(rows[2]["client_equipment"], start=later),
		])
		self.assertEqual(len(jobs), 2)  # same team and time -> one job order
		first = frappe.get_doc("Inspection Work Order", jobs[0])
		self.assertEqual((first.docstatus, first.status, len(first.equipment), len(first.inspectors)),
						 (1, "Scheduled", 2, 2))
		self.assertEqual(frappe.db.get_value("Inspection Request", request.name, "status"), "Scheduled")
		self.assertEqual(hub.get_schedule_defaults(request.name)["rows"], [])  # nothing left to schedule

	def test_a_refused_row_cancels_the_whole_dialog(self):
		request = self.ordered(machines=2)
		make_user("p2b-new@example.com", "Inspector")
		stranger = self.inspector("p2b-new@example.com", "P2B New", authorize=False)
		rows = hub.get_schedule_defaults(request.name)["rows"]
		frappe.db.savepoint("dialog")
		with self.assertRaises(frappe.ValidationError):
			as_user(TM, hub.schedule_jobs, request.name, [
				self.row(rows[0]["client_equipment"]),
				self.row(rows[1]["client_equipment"], lead=stranger, start=add_to_date(self.start, hours=5)),
			])
		frappe.db.rollback(save_point="dialog")  # what Frappe does with a failed request
		self.assertFalse(frappe.db.exists("Inspection Work Order", {"inspection_request": request.name}))

	def test_sales_cannot_schedule(self):
		request = self.ordered()
		rows = hub.get_schedule_defaults(request.name)["rows"]
		with self.assertRaises(frappe.PermissionError):
			as_user(SALES, hub.schedule_jobs, request.name, [self.row(rows[0]["client_equipment"])])

	# ---------------------------------------------------------------- S4: Inspector Today
	def test_inspector_sees_only_own_jobs(self):
		_request, job = self.scheduled()
		mine = as_user(INSPECTOR, field.get_jobs, str(getdate(self.start)))
		self.assertEqual([j.name for j in mine["jobs"]], [job.name])
		self.assertNotIn("grand_total", mine["jobs"][0])
		others = as_user(INSPECTOR2, field.get_jobs, str(getdate(self.start)))
		self.assertEqual(others["jobs"], [])

	def test_checklist_from_today_page_to_review(self):
		_request, job = self.scheduled()
		name = self.filled_record(job)
		record = as_user(INSPECTOR, field.get_record, name)
		self.assertEqual((record["computed_result"], record["editable"]), ("Safe", True))
		sent = as_user(INSPECTOR, field.send_for_review, name)
		self.assertEqual((sent["workflow_state"], sent["editable"]), ("Inspected", False))

	def test_today_page_keeps_the_mandatory_photo_rule(self):
		_request, job = self.scheduled()
		name = self.filled_record(job)
		latch = as_user(INSPECTOR, field.get_record, name)["items"][1]
		with self.assertRaises(frappe.ValidationError):
			as_user(INSPECTOR, field.send_for_review, name, [{"name": latch["name"], "photo": None}])

	def test_measurement_out_of_limits_is_unsafe(self):
		_request, job = self.scheduled()
		name = self.filled_record(job, wear=9)
		self.assertEqual(as_user(INSPECTOR, field.get_record, name)["computed_result"], "Unsafe")

	# ---------------------------------------------------------------- S5: My Approvals
	def test_review_and_approve_from_my_approvals(self):
		request, job = self.scheduled()
		name = self.filled_record(job, latch="Fail")
		as_user(INSPECTOR, field.send_for_review, name)

		self.assertEqual(as_user(INSPECTOR, approvals.get_pending)["records"], [])  # never their own work
		pending = as_user(SENIOR, approvals.get_pending)["records"]
		self.assertEqual([r["name"] for r in pending], [name])
		self.assertEqual([f["item_text"] for f in pending[0]["failing"]], ["Safety latch"])
		self.assertIn("Review", pending[0]["actions"])
		with self.assertRaises(frappe.ValidationError):
			as_user(SENIOR, approvals.act, name, "Approve")  # not the reviewer's step
		as_user(SENIOR, approvals.act, name, "Review")

		self.assertEqual(as_user(SENIOR, approvals.get_pending)["records"], [])
		with patch("frappe.sendmail"):
			done = as_user(TM, approvals.act, name, "Approve")
		self.assertTrue(done["certificate"].startswith("RPT-"))  # failed latch -> report
		self.assertEqual(frappe.db.get_value("Inspection Request", request.name, "status"), "Certified")

	# ---------------------------------------------------------------- S1 + S6: hub and invoice
	def test_hub_follows_the_job_to_the_invoice(self):
		request = self.quoted_request()
		self.assertEqual(hub.get_progress(request.name)["stage"], "Quoted")
		with self.assertRaises(frappe.ValidationError):  # nothing to invoice yet
			hub.make_sales_invoice(request.name)
		as_user(SALES, hub.accept_quotation, request.name, "LPO-2B", today())
		progress = hub.get_progress(request.name)
		self.assertEqual((progress["stage"], progress["unscheduled"]), ("Ordered", [self.crane]))

		rows = hub.get_schedule_defaults(request.name)["rows"]
		jobs = as_user(TM, hub.schedule_jobs, request.name, [self.row(rows[0]["client_equipment"])])
		job = frappe.get_doc("Inspection Work Order", jobs[0])
		name = self.filled_record(job)
		as_user(INSPECTOR, field.send_for_review, name)
		as_user(SENIOR, approvals.act, name, "Review")
		with patch("frappe.sendmail"):
			as_user(TM, approvals.act, name, "Approve")

		progress = hub.get_progress(request.name)
		self.assertEqual(progress["stage"], "Certified")
		self.assertTrue(progress["rows"][0]["certificate"]["name"].startswith("CERT-"))
		invoice = hub.make_sales_invoice(request.name)
		self.assertEqual(invoice.inspection_request, request.name)
		invoice.insert()
		invoice.submit()
		self.assertEqual(hub.get_progress(request.name)["stage"], "Invoiced")
