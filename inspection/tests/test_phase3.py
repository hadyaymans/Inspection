"""Phase 3: client portal. Two clients with real certificates; each must see only their own, whatever they try.
Everything rolls back after each test."""

import io
import os
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, add_months, today
from pypdf import PdfReader

from inspection import portal
from inspection.tests.test_phase1 import insert, site_address

CLIENT_A = "p3-buyer@acme-cement.example"
CLIENT_B = "p3-buyer@gulf-steel.example"


def as_user(user, fn, *args, **kwargs):
	frappe.set_user(user)
	try:
		return fn(*args, **kwargs)
	finally:
		frappe.set_user("Administrator")


def verify_page():
	"""The /verify-certificate page controller (Frappe finds it as verify_certificate.py)."""
	from inspection.www import verify_certificate

	return verify_certificate


def certificate(customer, equipment, valid_until=None, result="Safe", issued=None, status=None):
	"""An issued certificate (what approving an Inspection Record produces), without the field work."""
	eq = frappe.db.get_value("Client Equipment", equipment, ["equipment_type", "serial_no", "site_address"], as_dict=True)
	doc = frappe.get_doc({
		"doctype": "Inspection Certificate",
		"naming_series": "CERT-.YYYY.-.#####" if result == "Safe" else "RPT-.YYYY.-.#####",
		"document_type": "Certificate" if result == "Safe" else "Report",
		"status": status or ("Valid" if result == "Safe" else "Unsafe"), "result": result,
		"customer": customer, "client_equipment": equipment, "equipment_type": eq.equipment_type,
		"serial_no": eq.serial_no, "site_address": eq.site_address, "inspection_type": "PER",
		"inspection_date": issued or today(), "issue_date": issued or today(),
		"valid_until": valid_until if result == "Safe" else None,
		"next_inspection_date": valid_until if result == "Safe" else None,
		"findings": None if result == "Safe" else "Hook throat opening 7 % over limit",
		"verification_key": frappe.generate_hash(length=20),
	})
	doc.flags.issuing = True
	doc.insert(ignore_permissions=True)
	doc.flags.issuing = True
	with patch("inspection.inspection.doctype.inspection_certificate.inspection_certificate.email_certificate"):
		doc.submit()
	return doc.name


class TestPhase3(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		insert({"doctype": "Equipment Category", "category_name": "P3 Lifting"})
		insert({"doctype": "Equipment Type", "type_code": "P3-OHC", "type_name": "P3 Overhead Crane",
				"equipment_category": "P3 Lifting", "default_certificate_period": "12"})
		self.a, self.a_site, self.a_eq = self.client("P3 Acme Cement", CLIENT_A, "P3-ACM-01", "P3A-SN-")
		self.b, self.b_site, self.b_eq = self.client("P3 Gulf Steel", CLIENT_B, "P3-GLF-01", "P3B-SN-")
		self.a_valid = certificate(self.a, self.a_eq[0], add_months(today(), 10))
		self.a_soon = certificate(self.a, self.a_eq[1], add_days(today(), 20))
		self.a_unsafe = certificate(self.a, self.a_eq[2], result="Unsafe")
		self.b_cert = certificate(self.b, self.b_eq[0], add_months(today(), 6))

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def client(self, name, email, project, serial):
		customer = insert({"doctype": "Customer", "customer_name": name, "customer_type": "Company",
						   "email_id": email, "projects": [{"project_code": project, "project_name": f"{name} plant"}]}).name
		site = insert(site_address(customer, f"{name} plant")).name
		address = frappe.get_doc("Address", site)
		address.append("projects", {"project_code": project})
		address.save()
		equipment = [insert({"doctype": "Client Equipment", "customer": customer, "site_address": site,
							 "equipment_type": "P3-OHC", "serial_no": f"{serial}{i}", "equipment_no": f"OHC-{i}"}).name
					 for i in range(1, 4)]
		portal.invite_portal_user(customer, email, name.split()[1], send_welcome_email=0)
		return customer, site, equipment

	# ---------------------------------------------------------------- access
	def test_portal_user_is_linked_with_the_client_role(self):
		self.assertEqual(portal.customer_of(CLIENT_A), self.a)
		self.assertIn("Inspection Client", frappe.get_roles(CLIENT_A))
		self.assertEqual(frappe.db.get_value("User", CLIENT_A, "user_type"), "Website User")
		with self.assertRaises(frappe.ValidationError):  # one portal user, one client
			portal.invite_portal_user(self.b, CLIENT_A, "Someone", send_welcome_email=0)

	def test_client_sees_only_own_certificates(self):
		mine = {c.name for c in as_user(CLIENT_A, portal.certificates, portal.customer_of(CLIENT_A))}
		self.assertEqual(mine, {self.a_valid, self.a_soon, self.a_unsafe})
		self.assertNotIn(self.b_cert, mine)

	def test_another_clients_certificate_cannot_be_reached(self):
		for fn, args in ((portal.download_certificate, (self.b_cert,)),
						 (portal.download_certificates, (f"{self.a_valid},{self.b_cert}",)),
						 (portal.export_report, ("history", 60, None, self.b_eq[0]))):
			with self.assertRaises(frappe.PermissionError):
				as_user(CLIENT_A, fn, *args)
		# nor through the desk API: a client has no rights on the DocType at all
		with self.assertRaises(frappe.PermissionError):
			as_user(CLIENT_A, frappe.client.get, "Inspection Certificate", self.b_cert)
		with self.assertRaises(frappe.PermissionError):
			as_user(CLIENT_A, frappe.client.get, "Inspection Certificate", self.a_valid)

	def test_staff_and_guests_are_not_clients(self):
		with self.assertRaises(frappe.PermissionError):
			as_user("Guest", portal.download_certificate, self.a_valid)
		with self.assertRaises(frappe.PermissionError):
			portal.download_certificate(self.a_valid)  # Administrator is linked to no client

	# ---------------------------------------------------------------- certificates list
	def test_expiry_flags_and_filters(self):
		rows = {c.name: c for c in portal.certificates(self.a)}
		self.assertEqual(rows[self.a_soon].flag, "red")  # 20 days left
		self.assertEqual(rows[self.a_valid].flag, "")
		self.assertEqual([c.name for c in portal.certificates(self.a, expiring=30)], [self.a_soon])
		self.assertEqual([c.name for c in portal.certificates(self.a, status="Unsafe")], [self.a_unsafe])
		self.assertEqual([c.name for c in portal.certificates(self.a, search="p3a-sn-1")], [self.a_valid])
		self.assertEqual(len(portal.certificates(self.a, project="P3-ACM-01")), 3)
		self.assertEqual(portal.certificates(self.a, project="P3-GLF-01"), [])

	def test_bundle_pdf_and_excel(self):
		as_user(CLIENT_A, portal.download_certificates, f"{self.a_valid},{self.a_soon}")
		pdf = PdfReader(io.BytesIO(frappe.local.response.filecontent))
		text = "".join(page.extract_text() for page in pdf.pages)
		self.assertIn(self.a_valid, text)
		self.assertIn(self.a_soon, text)
		as_user(CLIENT_A, portal.export_certificates)
		from openpyxl import load_workbook

		sheet = load_workbook(io.BytesIO(frappe.local.response.filecontent)).active
		names = {row[0].value for row in sheet.iter_rows(min_row=2)}
		self.assertEqual(names, {self.a_valid, self.a_soon, self.a_unsafe})

	# ---------------------------------------------------------------- requests
	def test_client_asks_for_inspection_and_follows_it(self):
		name = as_user(CLIENT_A, portal.submit_request, "New Inspection",
					   [{"equipment_type": "P3-OHC", "qty": 2, "description": "Two new cranes in bay 4"},
						{"client_equipment": self.a_eq[0]}],
					   self.a_site, add_days(today(), 10), "Gate pass needed")
		request = frappe.get_doc("Inspection Request", name)
		self.assertEqual((request.customer, request.request_source, request.portal_user, request.docstatus,
						  request.status), (self.a, "Portal", CLIENT_A, 0, "Draft"))
		self.assertEqual([(r.equipment_type, r.qty) for r in request.items], [("P3-OHC", 2), ("P3-OHC", 1)])
		tracked = as_user(CLIENT_A, portal.requests, self.a)
		self.assertEqual([(r.name, r.stage) for r in tracked], [(name, "Request")])
		self.assertEqual(portal.requests(self.b), [])

	def test_reinspection_of_an_unsafe_crane(self):
		name = as_user(CLIENT_A, portal.submit_request, "Re-inspection", [{"client_equipment": self.a_eq[2]}])
		self.assertEqual(frappe.db.get_value("Inspection Request", name, "request_kind"), "Re-inspection")
		with self.assertRaises(frappe.ValidationError):  # a re-inspection is for equipment on record
			as_user(CLIENT_A, portal.submit_request, "Re-inspection", [{"equipment_type": "P3-OHC"}])

	def test_client_cannot_request_for_others_equipment_or_sites(self):
		with self.assertRaises(frappe.PermissionError):
			as_user(CLIENT_A, portal.submit_request, "New Inspection", [{"client_equipment": self.b_eq[0]}])
		with self.assertRaises(frappe.PermissionError):
			as_user(CLIENT_A, portal.submit_request, "New Inspection", [{"equipment_type": "P3-OHC"}], self.b_site)

	# ---------------------------------------------------------------- public verification
	def verify(self, **args):
		verify_certificate = verify_page()
		frappe.form_dict = frappe._dict(args)
		frappe.local.request_ip = frappe.generate_hash(length=8)  # each check from its own address
		return verify_certificate.get_context(frappe._dict())

	def test_verification_by_qr_or_number_and_serial(self):
		key = frappe.db.get_value("Inspection Certificate", self.a_valid, "verification_key")
		by_qr = self.verify(key=key).certificate
		self.assertEqual((by_qr.name, by_qr.status, by_qr.type_name), (self.a_valid, "Valid", "P3 Overhead Crane"))
		by_no = self.verify(certificate=self.a_valid.lower(), serial=" p3a-sn-1 ").certificate
		self.assertEqual(by_no.name, self.a_valid)
		self.assertIsNone(self.verify(certificate=self.a_valid, serial="P3A-SN-2").certificate)  # wrong serial
		# one thing is enough: the number (full or short) or the serial alone
		year, number = self.a_valid.split("-")[1:]
		for q in (self.a_valid.lower(), f"{year}-{int(number)}", f"{year}{int(number)}"):
			self.assertEqual(self.verify(q=q).certificate.name, self.a_valid)
		self.assertIn(self.a_valid, [c.name for c in self.verify(q="p3a sn1").certificates])
		self.assertIsNone(self.verify(q="P3A-SN").certificate)  # part of a serial matches nothing
		shown = set(by_qr)
		self.assertFalse(shown & {"customer", "customer_name", "findings", "result"})

	def test_old_certificates_verify_with_their_status(self):
		old = certificate(self.a, self.a_eq[0], add_days(today(), -1), issued=add_months(today(), -12))
		frappe.db.set_value("Inspection Certificate", old, "status", "Valid")  # daily job not run yet
		self.assertEqual(self.verify(certificate=old, serial="P3A-SN-1").certificate.status, "Expired")

	def test_verification_is_rate_limited(self):
		verify_certificate = verify_page()
		frappe.local.request_ip = "198.51.100.7"
		frappe.cache.delete_value("inspection:verify:198.51.100.7")
		frappe.form_dict = frappe._dict(certificate="CERT-0000-00000", serial="x")
		for _i in range(verify_certificate.LIMIT_PER_HOUR):
			verify_certificate.get_context(frappe._dict())
		self.assertTrue(verify_certificate.get_context(frappe._dict()).limited)
		frappe.cache.delete_value("inspection:verify:198.51.100.7")

	# ---------------------------------------------------------------- reminders and documents
	def test_expiry_reminders_go_once(self):
		frappe.db.delete("Email Queue")
		portal.send_expiry_reminders()
		portal.send_expiry_reminders()
		queued = frappe.get_all("Email Queue", filters={"reference_name": self.a_soon}, pluck="name")
		self.assertEqual(len(queued), 1)  # 20 days left: only the 30-day reminder, and only once
		self.assertTrue(frappe.db.get_value("Inspection Certificate", self.a_soon, "second_reminder_on"))
		self.assertFalse(frappe.get_all("Email Queue", filters={"reference_name": self.a_valid}))

	def test_documents_library(self):
		def document(title, customer=None):
			file = frappe.get_doc({"doctype": "File", "file_name": f"{title}.txt", "content": title.encode(),
								   "is_private": 1}).insert()
			return insert({"doctype": "Client Document", "title": title, "customer": customer, "file": file.file_url,
						   "category": "Accreditation"}).name

		shared = document("Accreditation certificate")
		own = document("Acme inspection program", self.a)
		other = document("Gulf contract", self.b)
		from inspection.inspection.doctype.client_document.client_document import visible_to

		# documents already on the site (e.g. the demo data's shared ones) are left out of the comparison
		visible = {d.name for d in visible_to(self.a)} & {shared, own, other}
		self.assertEqual(visible, {shared, own})
		as_user(CLIENT_A, portal.download_document, own)
		content = frappe.local.response.filecontent
		self.assertEqual(content.decode() if isinstance(content, bytes) else content, "Acme inspection program")
		with self.assertRaises(frappe.PermissionError):
			as_user(CLIENT_A, portal.download_document, other)

	def test_project_follow_up(self):
		cols, rows = portal.project_followup(self.a)
		status = {row[2]: row[-1] for row in rows}
		self.assertEqual(status, {"OHC-1": "In order", "OHC-2": "Due soon",
								  "OHC-3": "Defective — re-inspection needed"})
		self.assertEqual({row[0] for row in rows}, {"P3-ACM-01"})
		self.assertEqual(len(cols), len(rows[0]))
