"""Tests for Inspection Request validation."""

import frappe
from frappe.tests import UnitTestCase

from inspection.inspection.doctype.inspection_request.inspection_request import InspectionRequest


class TestInspectionRequest(UnitTestCase):
	def test_rejects_due_date_before_requested_start(self):
		doc = InspectionRequest(
			{
				"doctype": "Inspection Request",
				"requested_start": "2026-12-10",
				"requested_due": "2026-12-09",
			}
		)

		with self.assertRaises(frappe.ValidationError):
			doc.validate_requested_dates()

	def test_accepts_due_date_on_or_after_requested_start(self):
		doc = InspectionRequest(
			{
				"doctype": "Inspection Request",
				"requested_start": "2026-12-10",
				"requested_due": "2026-12-10",
			}
		)

		doc.validate_requested_dates()
