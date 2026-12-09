"""Unit tests for Inspection Work Order checks that need no database records."""

from datetime import datetime, time
from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from inspection.inspection.doctype.inspection_work_order.inspection_work_order import InspectionWorkOrder
from inspection.working_hours import add_working_hours


def job(**values):
	return InspectionWorkOrder({"doctype": "Inspection Work Order", **values})


class TestInspectionWorkOrder(UnitTestCase):
	def test_rejects_end_before_or_at_start(self):
		for end in ("2026-12-10 09:59:00", "2026-12-10 10:00:00"):
			with self.assertRaises(frappe.ValidationError):
				job(scheduled_start="2026-12-10 10:00:00", scheduled_end=end).validate_schedule()

	def test_accepts_end_after_start(self):
		job(scheduled_start="2026-12-10 10:00:00", scheduled_end="2026-12-10 12:00:00").validate_schedule()

	@patch.object(frappe.db, "get_value", return_value=None)
	def test_rejects_missing_request(self, _get_value):
		with self.assertRaises(frappe.ValidationError):
			job(inspection_request="IR-MISSING").validate_request()

	@patch.object(frappe.db, "get_value")
	def test_rejects_request_without_sales_order(self, get_value):
		get_value.return_value = frappe._dict(customer="C", docstatus=1, sales_order=None)
		with self.assertRaises(frappe.ValidationError):
			job(inspection_request="IR-1").validate_request()

	def test_lead_inspector_is_required_once(self):
		doc = job(inspectors=[{"employee": "E1", "team_role": "Assistant"}])
		with self.assertRaises(frappe.ValidationError):
			doc.set_lead_inspector()
		doc = job(inspectors=[{"employee": "E1", "team_role": "Lead"}, {"employee": "E2", "team_role": "Assistant"}])
		doc.set_lead_inspector()
		self.assertEqual(doc.lead_inspector, "E1")


class TestWorkingHours(UnitTestCase):
	calendar = ({datetime(2026, 12, 11).date()}, time(8), time(17))  # Friday 11 Dec is a holiday

	def test_same_day(self):
		self.assertEqual(add_working_hours("2026-12-09 09:00:00", 4, self.calendar), datetime(2026, 12, 9, 13))

	def test_skips_nights_and_holidays(self):
		# Thu 10 Dec 15:00 + 48h: 2h Thu, Fri off, 9h each Sat-Wed (45h), 1h on Thu 17 Dec
		self.assertEqual(add_working_hours("2026-12-10 15:00:00", 48, self.calendar), datetime(2026, 12, 17, 9))

	def test_after_hours_starts_next_morning(self):
		self.assertEqual(add_working_hours("2026-12-09 20:00:00", 1, self.calendar), datetime(2026, 12, 10, 9))
