"""Phase 4: equipment, suppliers, purchasing and capability. The BR's acceptance test is that the three blocks
hold (expired equipment, unapproved supplier, activity not available); the type C rule is tested here too.
Everything rolls back after each test."""

import frappe
from frappe.model.workflow import apply_workflow
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, add_months, today

from inspection.tests import test_phase2
from inspection.tests.test_phase1 import insert, make_user
from inspection.tests.test_phase2 import GM, INSPECTOR, QM, SALES, TM, as_user

PURCHASER = "p4-purchaser@example.com"


def act(doc, user, action):
	frappe.set_user(user)
	try:
		return apply_workflow(frappe.get_doc(doc.doctype, doc.name).as_dict(), action)
	finally:
		frappe.set_user("Administrator")


def step(mr, user, action):
	"""An inspection purchase request's approval button, pressed by that user."""
	from inspection.doctype_triggers.stock.material_request.material_request import apply_action

	return as_user(user, apply_action, mr.name, action)


def log(user, **values):
	"""An Equipment Service Log entered and submitted by that user."""
	def run():
		doc = insert({"doctype": "Equipment Service Log", **values})
		doc.submit()
		return doc

	return as_user(user, run)


def evaluate(supplier, score, user=QM, submit=True):
	doc = as_user(user, insert, {
		"doctype": "Supplier Evaluation", "supplier": supplier, "evaluation_type": "Initial",
		"criteria": [{"criterion": "Quality", "weight": 60, "score": score},
					 {"criterion": "Delivery", "weight": 40, "score": score}],
	})
	if submit:
		as_user(user, doc.submit)
	return doc


class TestPhase4(IntegrationTestCase):
	def setUp(self):
		test_phase2.TestPhase2.setUp(self)
		make_user(PURCHASER, "Purchase User")
		self.supplier = insert({"doctype": "Supplier", "supplier_name": "P4 Calibration Lab",
								"supplier_group": frappe.db.get_value("Supplier Group", {"is_group": 0}) or "All Supplier Groups"}).name
		self.asset = self.instrument("P4 Load cell 25 t")

	tearDown = test_phase2.TestPhase2.tearDown
	inspector = test_phase2.TestPhase2.inspector
	ordered_request = test_phase2.TestPhase2.ordered_request
	job = test_phase2.TestPhase2.job

	def instrument(self, name, expiry=None, **values):
		asset = frappe.get_doc({"doctype": "Asset", "asset_name": name, "item_code": "P2-SVC", "company": self.company,
								"requires_calibration": 1, "service_status": "In Service",
								"calibration_expiry": expiry or add_months(today(), 8), **values})
		asset.db_insert()
		return asset.name

	# ================================================================ block 1: expired or out-of-service equipment
	def test_expired_or_out_of_service_equipment_is_refused(self):
		expired = self.instrument("P4 Old gauge", add_days(today(), -1))
		request = self.ordered_request()
		with self.assertRaises(frappe.ValidationError):
			self.job(request, test_equipment=[{"asset": expired}])
		log(INSPECTOR, asset=self.asset, log_type="Fault", description="Display flickers")
		self.assertEqual(frappe.db.get_value("Asset", self.asset, "service_status"), "Out of Service")
		with self.assertRaises(frappe.ValidationError):
			self.job(request, test_equipment=[{"asset": self.asset}])

	def test_return_to_service_only_by_the_technical_manager_after_a_passed_check(self):
		frappe.db.set_value("Asset", self.asset, "service_status", "Out of Service")
		back = {"asset": self.asset, "log_type": "Return to Service",
				"description": "Repaired and checked against reference weights"}
		with self.assertRaises(frappe.PermissionError):
			log(INSPECTOR, **back, result="OK")
		with self.assertRaises(frappe.ValidationError):
			log(TM, **back, result="Not OK")
		log(TM, **back, result="OK")
		self.assertEqual(frappe.db.get_value("Asset", self.asset, "service_status"), "In Service")

	def test_check_out_refused_and_failed_check_in_takes_it_out(self):
		expired = self.instrument("P4 Expired meter", add_days(today(), -3))
		with self.assertRaises(frappe.ValidationError):
			log(INSPECTOR, asset=expired, log_type="Check-out", result="OK", description="To site")
		log(INSPECTOR, asset=self.asset, log_type="Check-in", result="Not OK", description="Cable damaged on return")
		self.assertEqual(frappe.db.get_value("Asset", self.asset, "service_status"), "Out of Service")
		self.assertTrue(frappe.db.exists("Notification Log", {"for_user": TM, "document_type": "Equipment Service Log"}))

	def test_preventive_maintenance_moves_the_next_date(self):
		frappe.db.set_value("Asset", self.asset, "maintenance_frequency_months", 6)
		log(INSPECTOR, asset=self.asset, log_type="Preventive Maintenance", description="Cleaned, battery changed")
		self.assertEqual(str(frappe.db.get_value("Asset", self.asset, "next_maintenance_date")),
						 str(add_months(today(), 6)))

	def test_restricted_equipment_needs_an_authorized_inspector(self):
		frappe.db.set_value("Asset", self.asset, "restricted_use", 1)
		request = self.ordered_request()
		with self.assertRaises(frappe.ValidationError):
			self.job(request, test_equipment=[{"asset": self.asset}])
		as_user(TM, insert, {"doctype": "Access Authorization", "employee": self.lead, "access_type": "Equipment",
							 "asset": self.asset})
		job = self.job(request, test_equipment=[{"asset": self.asset}])
		self.assertEqual(job.docstatus, 1)

	# ================================================================ calibration review
	def test_calibration_certificate_is_reviewed_before_it_counts(self):
		calibration = {"doctype": "Calibration Record", "asset": self.asset, "calibration_body": self.supplier,
					   "certificate_no": "CAL-77", "calibration_date": today(), "expiry_date": add_months(today(), 12)}
		with self.assertRaises(frappe.ValidationError):  # the lab is not an approved supplier yet
			as_user(TM, insert, calibration)
		evaluate(self.supplier, 90)
		rejected = as_user(TM, insert, {**calibration, "review_result": "Rejected", "review_notes": "Not traceable"})
		as_user(TM, rejected.submit)
		self.assertNotEqual(frappe.db.get_value("Asset", self.asset, "calibration_certificate_no"), "CAL-77")
		accepted = as_user(TM, insert, {**calibration, "review_result": "Accepted"})
		with self.assertRaises(frappe.ValidationError):  # no file, tolerance or traceability ticked
			as_user(TM, accepted.submit)
		accepted = frappe.get_doc("Calibration Record", accepted.name)
		accepted.update({"certificate_file": "/files/cal-77.pdf", "results_within_tolerance": 1, "traceable": 1})
		as_user(TM, accepted.save)
		as_user(TM, accepted.submit)
		asset = frappe.db.get_value("Asset", self.asset, ["calibration_certificate_no", "calibration_expiry",
														  "calibration_status"], as_dict=True)
		self.assertEqual((asset.calibration_certificate_no, str(asset.calibration_expiry), asset.calibration_status),
						 ("CAL-77", str(add_months(today(), 12)), "Valid"))

	def test_calibration_due_alert_three_months_ahead(self):
		from inspection.doctype_triggers.assets.asset.asset import refresh_calibration_status

		due = self.instrument("P4 Due gauge", add_months(today(), 2))
		frappe.db.set_value("Asset", due, "calibration_status", "Valid")
		refresh_calibration_status()
		self.assertEqual(frappe.db.get_value("Asset", due, "calibration_status"), "Due")
		self.assertTrue(frappe.db.exists("Notification Log", {"for_user": TM, "document_name": due}))

	# ================================================================ block 2: supplier approval and purchasing
	def test_evaluation_grades(self):
		self.assertEqual(evaluate(self.supplier, 85).grade, "Approved")
		self.assertEqual(frappe.db.get_value("Supplier", self.supplier, "approval_status"), "Approved")
		self.assertEqual(evaluate(self.supplier, 70).grade, "Conditional")
		self.assertEqual(evaluate(self.supplier, 64).grade, "Not Approved")
		self.assertEqual(frappe.db.get_value("Supplier", self.supplier, "approval_status"), "Not Approved")
		with self.assertRaises(frappe.ValidationError):  # weights must total 100
			as_user(QM, insert, {"doctype": "Supplier Evaluation", "supplier": self.supplier,
								 "criteria": [{"criterion": "Quality", "weight": 50, "score": 90}]})

	def material_request(self, for_inspection=1):
		return as_user(PURCHASER, insert, {
			"doctype": "Material Request", "material_request_type": "Purchase", "company": self.company,
			"schedule_date": add_days(today(), 14), "for_inspection": for_inspection,
			"items": [{"item_code": "P2-SVC", "qty": 1, "schedule_date": add_days(today(), 14)}],
		})

	def purchase_request(self):
		"""An inspection purchase request waiting for the General Manager."""
		mr = self.material_request()
		step(mr, PURCHASER, "Send for Technical Review")
		step(mr, TM, "Technically Approve")
		return mr

	def purchase_order(self, mr, supplier, **values):
		"""Built directly (not through ERPNext's mapper, which would refuse an unapproved request on its own).
		For Inspection is not set here: the system sets it from the purchase request."""
		mr = frappe.get_doc("Material Request", mr.name)
		return frappe.get_doc({
			"doctype": "Purchase Order", "supplier": supplier, "company": self.company,
			"schedule_date": add_days(today(), 14), **values,
			"items": [{"item_code": row.item_code, "qty": row.qty, "rate": 4800, "schedule_date": add_days(today(), 14),
					   "material_request": mr.name, "material_request_item": row.name} for row in mr.items],
		})

	def test_purchase_request_needs_the_general_managers_approval(self):
		mr = self.purchase_request()
		with self.assertRaises(frappe.PermissionError):  # the Technical Manager cannot also approve it
			step(mr, TM, "Approve")
		with self.assertRaises(frappe.ValidationError):  # nor can the purchaser submit it around the approval
			as_user(PURCHASER, frappe.get_doc("Material Request", mr.name).submit)
		evaluate(self.supplier, 90)
		with self.assertRaises(frappe.ValidationError):  # not approved yet: no purchase order
			self.purchase_order(mr, self.supplier).insert()
		step(mr, GM, "Approve")
		self.assertEqual(frappe.db.get_value("Material Request", mr.name, ["docstatus", "inspection_approval_status"]),
						 (1, "Approved"))

	def test_rejected_request_goes_back_to_draft_only_through_the_general_manager(self):
		mr = self.purchase_request()
		step(mr, GM, "Reject")
		with self.assertRaises(frappe.PermissionError):
			step(mr, TM, "Send Back")
		step(mr, GM, "Send Back")
		self.assertEqual(frappe.db.get_value("Material Request", mr.name, "inspection_approval_status"), "Draft")

	def test_inspection_request_is_locked_once_it_leaves_draft(self):
		mr = self.material_request()
		self.assertEqual(mr.inspection_approval_status, "Draft")
		mr.inspection_approval_status = "Approved"  # a step sent by the client
		with self.assertRaises(frappe.ValidationError):
			as_user(PURCHASER, mr.save)
		with self.assertRaises(frappe.ValidationError):  # Purchase User may submit a Material Request, not this one
			as_user(PURCHASER, frappe.get_doc("Material Request", mr.name).submit)
		step(mr, PURCHASER, "Send for Technical Review")
		for change in ({"for_inspection": 0}, {"title": "P4 changed after review"}):
			doc = frappe.get_doc("Material Request", mr.name)
			doc.update(change)
			with self.assertRaises(frappe.ValidationError):
				as_user(PURCHASER, doc.save)
		with self.assertRaises(frappe.PermissionError):  # not the Purchase User's step
			step(mr, PURCHASER, "Technically Approve")
		step(mr, TM, "Send Back")
		doc = frappe.get_doc("Material Request", mr.name)
		doc.for_inspection = 0  # back in Draft it may be changed, and becomes an ordinary request
		as_user(PURCHASER, doc.save)
		self.assertEqual(doc.inspection_approval_status, "")
		as_user(PURCHASER, doc.submit)
		self.assertEqual(doc.docstatus, 1)

	def test_for_inspection_carries_from_request_to_order_to_receipt(self):
		from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt
		from erpnext.stock.doctype.material_request.material_request import make_purchase_order

		from inspection.doctype_triggers.buying.purchase_receipt.purchase_receipt import validate as receipt_validate

		mr = self.purchase_request()
		step(mr, GM, "Approve")
		self.assertEqual(make_purchase_order(mr.name).for_inspection, 1)
		evaluate(self.supplier, 90)
		po = self.purchase_order(mr, self.supplier, for_inspection=0).insert()  # unticked: set again
		self.assertEqual(po.for_inspection, 1)
		po.submit()
		receipt = make_purchase_receipt(po.name)
		self.assertEqual(receipt.for_inspection, 1)
		receipt.for_inspection = 0  # unticked: set again from the order
		receipt_validate(receipt)
		self.assertEqual(receipt.for_inspection, 1)

	# ---------------------------------------------------------------- the company's other purchasing is untouched
	def test_ordinary_material_request_saves_and_submits_as_in_erpnext(self):
		mr = self.material_request(for_inspection=0)
		self.assertFalse(mr.inspection_approval_status)
		mr.title = "P4 office paper"
		as_user(PURCHASER, mr.save)
		as_user(PURCHASER, mr.submit)  # no approval needed
		self.assertEqual(frappe.db.get_value("Material Request", mr.name, "docstatus"), 1)
		from inspection.doctype_triggers.stock.material_request.material_request import allowed_actions

		self.assertEqual(allowed_actions(mr, user=GM), [])  # no approval buttons either

	def test_ordinary_purchase_order_has_no_inspection_rules(self):
		po = frappe.get_doc({  # unapproved supplier, no purchase request
			"doctype": "Purchase Order", "supplier": self.supplier, "company": self.company,
			"schedule_date": add_days(today(), 14),
			"items": [{"item_code": "P2-SVC", "qty": 1, "rate": 100, "schedule_date": add_days(today(), 14)}],
		}).insert()
		self.assertEqual(po.for_inspection, 0)
		ordinary = self.material_request(for_inspection=0)
		as_user(PURCHASER, ordinary.submit)
		self.assertEqual(self.purchase_order(ordinary, self.supplier).insert().for_inspection, 0)

	def test_inspection_purchase_order_without_a_request_is_refused(self):
		evaluate(self.supplier, 90)
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc({
				"doctype": "Purchase Order", "supplier": self.supplier, "company": self.company,
				"schedule_date": add_days(today(), 14), "for_inspection": 1,
				"items": [{"item_code": "P2-SVC", "qty": 1, "rate": 100, "schedule_date": add_days(today(), 14)}],
			}).insert()

	def test_old_workflow_requests_move_to_the_new_fields(self):
		from inspection.patches.purchase_request_approval_to_fields import WORKFLOW, execute

		if not frappe.db.exists("Workflow", WORKFLOW):
			self.skipTest("this site never had the old workflow")
		waiting = self.material_request(for_inspection=0)
		other = self.material_request(for_inspection=0)
		frappe.db.set_value("Material Request", waiting.name, "workflow_state", "GM Approval")
		frappe.db.set_value("Workflow", WORKFLOW, "is_active", 1)
		execute()
		self.assertEqual(frappe.db.get_value("Material Request", waiting.name,
											 ["for_inspection", "inspection_approval_status"]), (1, "GM Approval"))
		self.assertEqual(frappe.db.get_value("Material Request", other.name, "for_inspection"), 0)
		self.assertEqual(frappe.db.get_value("Workflow", WORKFLOW, "is_active"), 0)

	def test_no_purchase_order_to_an_unapproved_supplier(self):
		mr = self.purchase_request()
		step(mr, GM, "Approve")
		with self.assertRaises(frappe.ValidationError):  # Pending
			self.purchase_order(mr, self.supplier).insert()
		evaluate(self.supplier, 50)
		with self.assertRaises(frappe.ValidationError):  # Not Approved
			self.purchase_order(mr, self.supplier).insert()
		evaluate(self.supplier, 72)
		po = self.purchase_order(mr, self.supplier).insert()  # Conditional is approved
		self.assertTrue(po.name)

	def test_receipt_is_evaluated_before_submit(self):
		from inspection.doctype_triggers.buying.purchase_receipt.purchase_receipt import before_submit

		receipt = frappe._dict(is_return=0, for_inspection=0, receipt_evaluation="", receipt_evaluation_notes="")
		before_submit(receipt)  # an ordinary receipt needs no evaluation
		receipt.for_inspection = 1
		with self.assertRaises(frappe.ValidationError):
			before_submit(receipt)
		receipt.receipt_evaluation = "Rejected"
		with self.assertRaises(frappe.ValidationError):
			before_submit(receipt)
		receipt.receipt_evaluation_notes = "Wrong capacity delivered"
		before_submit(receipt)

	# ================================================================ block 3: activity not available
	def capability(self, available):
		activity = insert({"doctype": "Inspection Activity", "activity_name": "P4 Periodic crane inspection",
						   "inspection_type": "PER", "equipment_category": "P2 Lifting"}).name
		review = as_user(QM, insert, {"doctype": "Capability Review", "activities": [
			{"activity": activity, "personnel_available": 1, "equipment_available": int(available),
			 "procedure_available": 1}]})
		as_user(GM, review.submit)
		return activity, review

	def request_in_review(self, **item):
		request = as_user(SALES, insert, {
			"doctype": "Inspection Request", "customer": self.customer, "address": self.site, "request_source": "Phone",
			"items": [{"equipment_type": "P2-CRN", "client_equipment": self.crane, "rate": 1000, **item}],
		})
		act(request, SALES, "Send to Technical")
		frappe.db.set_value("Inspection Request Item", request.items[0].name,
							{"inspection_type": "PER", "inspection_method": "P2-VT"})
		return request

	def test_unavailable_activity_is_refused(self):
		activity, review = self.capability(available=False)
		self.assertEqual((review.unavailable_count, str(review.valid_until)), (1, str(add_months(today(), 3))))
		request = self.request_in_review()
		with self.assertRaises(frappe.ValidationError):
			act(request, TM, "Approve Scope")

	def test_approved_subcontractor_or_exception_lets_it_through(self):
		activity, _review = self.capability(available=False)
		frappe.db.set_value("Supplier", self.supplier, "is_subcontractor", 1)
		evaluate(self.supplier, 88)
		request = self.request_in_review(subcontractor=self.supplier)
		with self.assertRaises(frappe.ValidationError):  # approved, but not for this activity
			act(request, TM, "Approve Scope")
		supplier = frappe.get_doc("Supplier", self.supplier)
		supplier.append("approved_activities", {"activity": activity})
		supplier.save()
		act(request, TM, "Approve Scope")
		self.assertEqual(frappe.db.get_value("Inspection Request", request.name, "status"), "Service Order")

		other = self.request_in_review()
		exception = as_user(TM, insert, {"doctype": "Capability Exception", "inspection_request": other.name,
										 "activity": activity, "reason": "Borrowed load cell from the client"})
		with self.assertRaises(frappe.PermissionError):  # only the General Manager approves it
			as_user(TM, exception.submit)
		as_user(GM, frappe.get_doc("Capability Exception", exception.name).submit)
		act(other, TM, "Approve Scope")
		self.assertEqual(frappe.db.get_value("Inspection Request", other.name, "status"), "Service Order")

	def test_available_activity_is_not_held_up(self):
		self.capability(available=True)
		request = self.request_in_review()
		act(request, TM, "Approve Scope")

	# ================================================================ type C independence
	def test_inspector_who_repaired_the_equipment_may_not_inspect_it(self):
		crane = frappe.get_doc("Client Equipment", self.crane)
		crane.append("work_history", {"employee": self.lead, "work_date": add_days(today(), -40),
									  "work_kind": "Repair", "reference": "WO-REP-118"})
		crane.save()
		request = self.ordered_request()
		with self.assertRaises(frappe.ValidationError) as refused:
			self.job(request)
		self.assertIn("type C", str(refused.exception))
		job = self.job(request, inspectors=[{"employee": self.assistant, "team_role": "Lead"}])
		self.assertEqual(job.docstatus, 1)

	# ================================================================ software, passwords, storage, access
	def test_software_validation_and_password(self):
		from inspection.inspection.doctype.lab_software.lab_software import reveal_password

		software = as_user(TM, insert, {"doctype": "Lab Software", "software_name": "P4 LoadCalc", "version": "2.1",
										"password": "S3cret!", "validations": [
			{"validated_on": today(), "version": "2.1", "result": "Pass", "method": "Known-value test"}]})
		self.assertEqual(software.status, "Validated")
		stored = frappe.db.get_value("Lab Software", software.name, "password")
		self.assertNotEqual(stored, "S3cret!")  # only a mask is kept on the record
		self.assertEqual(as_user(TM, reveal_password, "Lab Software", software.name), "S3cret!")
		with self.assertRaises(frappe.PermissionError):
			as_user(QM, reveal_password, "Lab Software", software.name)
		software.version = "2.2"
		as_user(TM, software.save)
		self.assertEqual(software.status, "Not Validated")  # a new version needs a new validation

	def test_storage_reading_outside_limits_needs_action(self):
		ok = as_user(INSPECTOR, insert, {"doctype": "Storage Condition Log", "location": "P4 Store",
										 "temperature": 24, "humidity": 45})
		self.assertTrue(ok.within_limits)
		bad = {"doctype": "Storage Condition Log", "location": "P4 Store", "temperature": 36, "humidity": 45}
		with self.assertRaises(frappe.ValidationError):
			as_user(INSPECTOR, insert, bad)
		log = as_user(INSPECTOR, insert, {**bad, "action_taken": "AC repaired, gauges moved to room 2"})
		self.assertFalse(log.within_limits)
		self.assertTrue(frappe.db.exists("Notification Log", {"for_user": QM, "document_name": log.name}))

	def test_access_authorization_names_its_target(self):
		with self.assertRaises(frappe.ValidationError):
			as_user(TM, insert, {"doctype": "Access Authorization", "employee": self.lead, "access_type": "Premises"})
		auth = as_user(TM, insert, {"doctype": "Access Authorization", "employee": self.lead, "access_type": "Premises",
									"area": "Calibration room", "asset": self.asset})
		self.assertEqual((auth.area, auth.asset, auth.granted_by), ("Calibration room", None, TM))

	# ================================================================ staff who are also employees
	def test_managers_linked_to_an_employee_still_see_others_work(self):
		"""HRMS limits a user with an Employee record to that Employee; inspection documents must not inherit it."""
		self.inspector(TM, "P4 Technical Manager", authorize=False)  # the TM is an employee too
		self.assertTrue(frappe.db.exists("User Permission", {"user": TM, "allow": "Employee"}))
		job = self.job(self.ordered_request())  # led by another employee
		self.assertTrue(frappe.has_permission("Inspection Work Order", "read", job.name, user=TM))
		auth = frappe.get_all("Inspector Authorization", filters={"employee": self.lead}, pluck="name")[0]
		self.assertTrue(frappe.has_permission("Inspector Authorization", "read", auth, user=TM))
