"""Tests for Inspection Work Order validation."""

from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from inspection.inspection.doctype.inspection_work_order.inspection_work_order import InspectionWorkOrder


class TestInspectionWorkOrder(UnitTestCase):
	def test_rejects_end_before_start(self):
		doc = InspectionWorkOrder(
			{
				"doctype": "Inspection Work Order",
				"scheduled_start": "2026-12-10 10:00:00",
				"scheduled_end": "2026-12-10 09:59:00",
			}
		)

		with self.assertRaises(frappe.ValidationError):
			doc.validate_schedule()

	def test_accepts_end_equal_to_start(self):
		doc = InspectionWorkOrder(
			{
				"doctype": "Inspection Work Order",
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
		doc = InspectionWorkOrder(
			{
				"doctype": "Inspection Work Order",
				"inspection_request": "IR-0001",
			}
		)

		doc.validate_request()

		self.assertEqual(doc.customer, "CUST-0001")
		self.assertEqual(doc.equipment_description, "Mobile crane")

	@patch.object(frappe.db, "get_value", return_value=None)
	def test_rejects_missing_request(self, _get_value):
		doc = InspectionWorkOrder(
			{
				"doctype": "Inspection Work Order",
				"inspection_request": "IR-MISSING",
			}
		)

		with self.assertRaises(frappe.ValidationError):
			doc.validate_request()
