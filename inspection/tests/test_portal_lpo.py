"""The client's purchase order (LPO): sent on the portal or typed by Sales. Everything rolls back after each test."""

import io
from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, today
from pypdf import PdfWriter

from inspection import portal
from inspection.inspection.doctype.inspection_request import inspection_request as hub
from inspection.tests import test_phase2, test_phase2b
from inspection.tests.test_phase1 import insert
from inspection.tests.test_phase2 import SALES, as_user

CLIENT = "lpo-buyer@example.com"
OTHER_CLIENT = "lpo-other@example.com"


def blank_pdf():
	writer = PdfWriter()
	writer.add_blank_page(width=72, height=72)
	stream = io.BytesIO()
	writer.write(stream)
	return stream.getvalue()


PDF = blank_pdf()


class TestPortalLPO(IntegrationTestCase):
	tearDown = test_phase2.TestPhase2.tearDown
	inspector = test_phase2.TestPhase2.inspector
	quoted_request = test_phase2b.TestPhase2b.quoted_request

	def setUp(self):
		test_phase2.TestPhase2.setUp(self)
		portal.invite_portal_user(self.customer, CLIENT, "Buyer", send_welcome_email=0)
		other = insert({"doctype": "Customer", "customer_name": "LPO Other Client", "customer_type": "Company"}).name
		portal.invite_portal_user(other, OTHER_CLIENT, "Other", send_welcome_email=0)

	def send(self, request, user=CLIENT, po_no="LPO-WEB-1", content=PDF, filename="order.pdf"):
		upload = SimpleNamespace(filename=filename, stream=io.BytesIO(content))
		with patch.object(frappe.local, "request", SimpleNamespace(files={"file": upload}, host="inspection.erpnext.cloud", headers={}, scheme="http"), create=True):
			return as_user(user, portal.submit_lpo, request.name, po_no, today())

	def values(self, request):
		return frappe.db.get_value(
			"Inspection Request", request.name,
			["status", "lpo_status", "lpo_source", "client_po_no", "client_po_file", "po_no", "sales_order",
			 "lpo_confirmed_by"], as_dict=True,
		)

	def test_client_sends_and_sales_confirms(self):
		request = self.quoted_request()
		self.send(request)
		v = self.values(request)
		self.assertEqual((v.status, v.lpo_status, v.client_po_no, v.sales_order), ("Quoted", "Pending Review", "LPO-WEB-1", None))
		self.assertTrue(frappe.db.get_value("File", {"file_url": v.client_po_file}, "is_private"))
		order = as_user(SALES, hub.accept_quotation, request.name, "LPO-WEB-1", today(), v.client_po_file)
		v = self.values(request)
		self.assertEqual((v.status, v.lpo_status, v.lpo_source, v.po_no, v.sales_order, v.lpo_confirmed_by),
						 ("Ordered", "Accepted", "Portal", "LPO-WEB-1", order, SALES))
		self.assertTrue(frappe.db.exists("File", {"attached_to_doctype": "Sales Order", "attached_to_name": order}))
		with self.assertRaises(frappe.ValidationError):  # nothing more once ordered
			self.send(request)

	def test_typed_by_sales_is_manual(self):
		request = self.quoted_request()
		as_user(SALES, hub.accept_quotation, request.name, "LPO-HAND", today())
		v = self.values(request)
		self.assertEqual((v.lpo_status, v.lpo_source, v.po_no), ("Accepted", "Manual", "LPO-HAND"))

	def test_returned_then_sent_again(self):
		request = self.quoted_request()
		with self.assertRaises(frappe.ValidationError):  # nothing to return yet
			as_user(SALES, hub.return_lpo, request.name, "wrong")
		self.send(request)
		with self.assertRaises(frappe.ValidationError):
			as_user(SALES, hub.return_lpo, request.name, "  ")
		with self.assertRaises(frappe.PermissionError):  # a client cannot review
			as_user(CLIENT, hub.return_lpo, request.name, "no")
		as_user(SALES, hub.return_lpo, request.name, "The amount differs")
		self.assertEqual(self.values(request).lpo_status, "Returned")
		row = next(r for r in portal.requests(self.customer) if r.name == request.name)
		self.assertEqual((row.lpo_return_reason, row.can_send_lpo), ("The amount differs", True))
		self.send(request, po_no="LPO-WEB-2")
		v = self.values(request)
		self.assertEqual((v.lpo_status, v.client_po_no), ("Pending Review", "LPO-WEB-2"))

	def test_only_the_owner_sends_or_downloads(self):
		request = self.quoted_request()
		with self.assertRaises(frappe.PermissionError):
			self.send(request, user=OTHER_CLIENT)
		with self.assertRaises(frappe.PermissionError):
			as_user(OTHER_CLIENT, portal.download_quotation, request.name)
		with self.assertRaises(frappe.PermissionError):  # staff are not a client
			self.send(request, user=SALES)

	def test_files_and_timing_are_checked(self):
		draft = self.quoted_request(submit=False)
		with self.assertRaises(frappe.ValidationError):  # no submitted quotation
			self.send(draft)
		quotation = frappe.get_doc("Quotation", {"inspection_request": draft.name})
		quotation.submit()
		for bad in ({"filename": "order.exe"}, {"content": b"not a pdf"}, {"content": b"%PDF-1.4 damaged"}, {"po_no": " "},
					{"content": PDF + b"0" * portal.LPO_MAX_BYTES}):
			with self.assertRaises(frappe.ValidationError):
				self.send(draft, **bad)
		frappe.db.set_value("Quotation", quotation.name, "valid_till", add_days(today(), -1))
		with self.assertRaises(frappe.ValidationError):  # expired quotation
			self.send(draft)

	def test_a_declined_quotation_takes_no_order(self):
		request = self.quoted_request()
		quotation = frappe.get_doc("Quotation", {"inspection_request": request.name})
		reason = insert({"doctype": "Quotation Lost Reason", "order_lost_reason": "LPO test reason"}).name
		as_user(SALES, quotation.declare_enquiry_lost, [{"lost_reason": reason}], [])
		with self.assertRaises(frappe.ValidationError):
			self.send(request)
