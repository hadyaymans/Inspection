"""Tests for Inspection Job validation."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from inspection.inspection.doctype.inspection_job.inspection_job import InspectionJob


class TestInspectionJob(FrappeTestCase):
	def test_rejects_end_before_start(self):
		doc = InspectionJob(
			{
				"doctype": "Inspection Job",
				"scheduled_start": "2026-12-10 10:00:00",
				"scheduled_end": "2026-12-10 09:59:00",
			}
		)

		with self.assertRaises(frappe.ValidationError):
			doc.validate_schedule()

	def test_accepts_end_equal_to_start(self):
		doc = InspectionJob(
			{
				"doctype": "Inspection Job",
				"scheduled_start": "2026-12-10 10:00:00",
				"scheduled_end": "2026-12-10 10:00:00",
			}
		)

		doc.validate_schedule()

	@patch.object(frappe.db, "get_value")
	def test_populates_customer_and_scope_from_request(self, get_value):
		get_value.return_value = frappe._dict(
			customer="CUST-0001", equipment_description="Mobile crane"
		)
		doc = InspectionJob(
			{
				"doctype": "Inspection Job",
				"inspection_request": "IR-0001",
			}
		)

		doc.validate_request()

		self.assertEqual(doc.customer, "CUST-0001")
		self.assertEqual(doc.equipment_description, "Mobile crane")

	@patch.object(frappe.db, "get_value", return_value=None)
	def test_rejects_missing_request(self, _get_value):
		doc = InspectionJob(
			{
				"doctype": "Inspection Job",
				"inspection_request": "IR-MISSING",
			}
		)

		with self.assertRaises(frappe.ValidationError):
			doc.validate_request()
