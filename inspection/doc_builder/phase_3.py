"""Phase 3 green scenario: a client uses the portal. Two clients with certificates from phase 2; each sees only
their own, downloads them, asks for work and follows it; anyone can verify a certificate.
"""

import io

import frappe
from frappe.utils import add_days, add_months, today

from inspection.doc_builder.stories import STORIES, STORIES_AR

TITLE = "Phase 3: Client portal"
TITLE_AR = "المرحلة 3: بوابة العميل"
DOC_CODE = "QF-GS-3"
FILE_NAME = "GS-P3-Client-Portal.pdf"
SCOPE = ("BR-P3: secure client sign-in, certificate list with search, filters and 30/60-day expiry flags, one PDF, "
		 "a bundle PDF and Excel, reports (defective, due, project follow-up, history), new inspection and "
		 "re-inspection requests with tracking, documents library, expiry reminders, public verification by QR or by "
		 "number and serial. Decisions of 2026-12-12 applied.")

SALES = "gs3-sales@example.com"
CLIENT = "gs3-buyer@client-a.example"
OTHER = "gs3-buyer@client-b.example"
USERS = {"Sales": SALES, "Client A (portal)": CLIENT, "Client B (portal)": OTHER}


def _setup():
	from inspection.tests.test_phase3 import certificate

	if not frappe.db.exists("User", SALES):
		frappe.get_doc({"doctype": "User", "email": SALES, "first_name": "GS Sales", "send_welcome_email": 0}).insert(
			ignore_permissions=True)
	frappe.get_doc("User", SALES).add_roles("Sales User")
	ins = lambda v: frappe.get_doc(v).insert(ignore_permissions=True)  # noqa: E731
	ins({"doctype": "Equipment Category", "category_name": "GS3 Lifting"})
	ins({"doctype": "Equipment Type", "type_code": "GS3-OHC", "type_name": "GS3 Overhead Crane",
		 "equipment_category": "GS3 Lifting", "default_certificate_period": "12"})
	data = frappe._dict()
	for key, name, project in (("a", "GS3 Cement Co.", "GS3-CEM"), ("b", "GS3 Steel Co.", "GS3-STL")):
		cust = ins({"doctype": "Customer", "customer_name": name, "customer_type": "Company",
					"email_id": f"info@{key}.example", "projects": [{"project_code": project, "project_name": f"{name} plant"}]})
		site = ins({"doctype": "Address", "address_title": f"{name} plant", "address_type": "Site", "address_line1": "Plant",
					"city": "Yanbu", "country": "Saudi Arabia", "links": [{"link_doctype": "Customer", "link_name": cust.name}],
					"projects": [{"project_code": project}]})
		eq = [ins({"doctype": "Client Equipment", "customer": cust.name, "site_address": site.name, "equipment_no": f"OHC-{i}",
				   "equipment_type": "GS3-OHC", "serial_no": f"GS3{key.upper()}-SN-{i}"}).name for i in (1, 2, 3)]
		data[key] = frappe._dict(customer=cust.name, site=site.name, eq=eq)
	a, b = data.a, data.b
	data.valid = certificate(a.customer, a.eq[0], add_months(today(), 10))
	data.soon = certificate(a.customer, a.eq[1], add_days(today(), 20))
	data.unsafe = certificate(a.customer, a.eq[2], result="Unsafe")
	data.other = certificate(b.customer, b.eq[0], add_months(today(), 6))
	return data


def run():
	from inspection import portal
	from inspection.inspection.doctype.client_document.client_document import visible_to
	from inspection.tests.test_phase3 import verify_page

	data = _setup()
	steps = []
	stories = iter(zip(STORIES["3"], STORIES_AR["3"], strict=True))

	def step(role, action, expected, check):
		story, story_ar = next(stories)
		try:
			actual, passed = check()
		except Exception as e:
			actual, passed = f"Refused: {frappe.utils.strip_html(str(e))}", False
		frappe.set_user("Administrator")
		steps.append({"role": role, "action": action, "story": story, "story_ar": story_ar,
					  "expected": expected, "actual": actual, "passed": passed})

	def as_user(user, fn, *args, **kwargs):
		frappe.set_user(user)
		try:
			return fn(*args, **kwargs)
		finally:
			frappe.set_user("Administrator")

	def refused(user, fn, *args):
		frappe.db.savepoint("gs3")
		try:
			as_user(user, fn, *args)
		except (frappe.ValidationError, frappe.PermissionError) as e:
			frappe.db.rollback(save_point="gs3")
			return frappe.utils.strip_html(str(e)) or type(e).__name__
		return None

	a, b = data.a, data.b

	def access():
		as_user(SALES, portal.invite_portal_user, a.customer, CLIENT, "Faisal", send_welcome_email=0)
		portal.invite_portal_user(b.customer, OTHER, "Saeed", send_welcome_email=0)
		roles = frappe.get_roles(CLIENT)
		kind = frappe.db.get_value("User", CLIENT, "user_type")
		return (f"{CLIENT} created as {kind} with role Inspection Client, linked to {portal.customer_of(CLIENT)}"), (
			kind == "Website User" and "Inspection Client" in roles and portal.customer_of(CLIENT) == a.customer)

	step("Sales", "Open the customer › Add Portal User › e-mail and name › Give Access",
		 "A website login linked to this customer only, with the Inspection Client role", access)

	def own_list():
		rows = as_user(CLIENT, portal.certificates, portal.customer_of(CLIENT))
		flags = {r.name: r.flag or "-" for r in rows}
		return (f"{len(rows)} documents: {flags}; {data.other} (other client) not listed"), (
			set(flags) == {data.valid, data.soon, data.unsafe} and flags[data.soon] == "red")

	step("Client", "Sign in › the portal opens on Certificates",
		 "Only the client's own three documents; the one expiring in 20 days is flagged red", own_list)

	def filters():
		soon = [r.name for r in portal.certificates(a.customer, expiring=30)]
		unsafe = [r.name for r in portal.certificates(a.customer, status="Unsafe")]
		found = [r.name for r in portal.certificates(a.customer, search="gs3a-sn-1")]
		return f"Expiring ≤30 days: {soon}; Unsafe: {unsafe}; search by serial: {found}", (
			soon == [data.soon] and unsafe == [data.unsafe] and found == [data.valid])

	step("Client", "Use the tiles, the status and expiry filters, and search by serial number",
		 "Each filter returns exactly the matching certificate", filters)

	def downloads():
		from openpyxl import load_workbook
		from pypdf import PdfReader

		as_user(CLIENT, portal.download_certificates, f"{data.valid},{data.soon}")
		pages = PdfReader(io.BytesIO(frappe.local.response.filecontent)).pages
		text = "".join(p.extract_text() for p in pages)
		as_user(CLIENT, portal.export_certificates)
		sheet = load_workbook(io.BytesIO(frappe.local.response.filecontent)).active
		return (f"Bundle PDF of {len(pages)} pages with both numbers; Excel with {sheet.max_row - 1} rows"), (
			data.valid in text and data.soon in text and sheet.max_row - 1 == 3)

	step("Client", "Tick two certificates › PDF of selected; then Excel",
		 "One PDF holding both certificates; an Excel list of the client's documents", downloads)

	def isolation():
		r1 = refused(CLIENT, portal.download_certificate, data.other)
		r2 = refused(CLIENT, frappe.client.get, "Inspection Certificate", data.other)
		return f"Download refused ({r1}); desk API refused ({r2})", bool(r1) and bool(r2)

	step("Client", "Change the address bar to another client's certificate number",
		 "Refused, both through the portal and through the desk API", isolation)

	def ask():
		new = as_user(CLIENT, portal.submit_request, "New Inspection",
					  [{"equipment_type": "GS3-OHC", "qty": 2, "description": "Two new cranes, bay 4"}], a.site,
					  str(add_days(today(), 7)), "Gate pass needed")
		again = as_user(CLIENT, portal.submit_request, "Re-inspection", [{"client_equipment": a.eq[2]}])
		other = refused(CLIENT, portal.submit_request, "New Inspection", [{"client_equipment": b.eq[0]}])
		req = frappe.db.get_value("Inspection Request", new, ["status", "request_source", "customer"], as_dict=True)
		return (f"{new} ({req.request_source}, {req.status}) and re-inspection {again}; the other client's crane "
				f"refused ({other}); Sales notified"), (
			req.status == "Draft" and req.customer == a.customer and bool(other)
			and frappe.db.exists("Notification Log", {"for_user": SALES, "document_name": new}))

	step("Client", "Request Inspection › new equipment line; then Re-inspection for the unsafe crane › Send",
		 "Two Draft requests from the Portal for this client; Sales is alerted; other clients' equipment refused", ask)

	def track():
		rows = as_user(CLIENT, portal.requests, a.customer)
		return f"{[(r.name, r.request_kind, r.stage) for r in rows]}", len(rows) == 2 and all(r.stage == "Request" for r in rows)

	step("Client", "Open Requests", "Both requests listed with their stage on the progress bar", track)

	def reports():
		_c, follow = portal.project_followup(a.customer)
		_c, defective = portal.report(a.customer, "defective")
		_c, due = portal.report(a.customer, "due", 60)
		states = {row[2]: row[-1] for row in follow}
		return f"Follow-up {states}; defective {len(defective)}; due in 60 days {len(due)}", (
			states == {"OHC-1": "In order", "OHC-2": "Due soon", "OHC-3": "Defective — re-inspection needed"}
			and len(defective) == 1 and len(due) == 1)

	step("Client", "Reports › Project follow-up, Defective equipment, Inspections due › Excel",
		 "One line per crane with its state; one defective; one due", reports)

	def library():
		def doc(title, customer=None):
			url = frappe.get_doc({"doctype": "File", "file_name": f"{frappe.scrub(title)}.txt", "content": title,
								  "is_private": 1}).insert(ignore_permissions=True).file_url
			return frappe.get_doc({"doctype": "Client Document", "title": title, "customer": customer, "file": url}).insert(
				ignore_permissions=True).name

		shared, own, other = doc("Accreditation certificate"), doc("Inspection programme", a.customer), doc("Steel contract", b.customer)
		# only this run's documents count; the site's own demo documents are left out
		seen = {d.name for d in visible_to(a.customer)} & {shared, own, other}
		blocked = refused(CLIENT, portal.download_document, other)
		return f"Visible {sorted(seen)}; other client's document refused ({blocked})", (
			seen == {shared, own} and bool(blocked))

	step("Client", "Open Documents › Download", "The shared and the client's own documents only", library)

	def reminders():
		frappe.db.delete("Email Queue", {"reference_name": data.soon})
		portal.send_expiry_reminders()
		portal.send_expiry_reminders()
		sent = frappe.db.count("Email Queue", {"reference_name": data.soon})
		return f"{sent} reminder e-mail for {data.soon} after two daily runs", sent == 1

	step("System", "Daily job: expiry reminders", "One reminder 30 days before expiry, never repeated", reminders)

	def verify():
		page = verify_page()
		key = frappe.db.get_value("Inspection Certificate", data.valid, "verification_key")

		def check(**args):
			frappe.form_dict = frappe._dict(args)
			frappe.local.request_ip = frappe.generate_hash(length=8)
			return page.get_context(frappe._dict()).certificate

		saved = frappe.form_dict
		try:
			by_qr = check(key=key)
			by_no = check(certificate=data.valid, serial="GS3A-SN-1")
			wrong = check(certificate=data.valid, serial="GS3A-SN-2")
			alone = check(q="gs3asn1")
		finally:
			frappe.form_dict = saved  # later scenarios print documents and read form_dict
		hidden = {"customer", "customer_name", "findings", "result"} & set(by_qr)
		return (f"QR: {by_qr.name} {by_qr.status} {by_qr.type_name}; number+serial: {by_no.name}; wrong serial: "
				f"{'no match' if not wrong else wrong.name}; serial alone: {alone.name if alone else 'no match'}; client data shown: {sorted(hidden) or 'none'}"), (
			by_qr.status == "Valid" and by_no.name == data.valid and not wrong and bool(alone) and not hidden)

	step("Anyone", "Scan the QR, or open /verify-certificate and type the certificate number or the serial",
		 "Number, status, dates, equipment type and serial only; a wrong serial matches nothing; number (or 20262) or serial alone is enough", verify)

	frappe.set_user("Administrator")
	return steps, []
