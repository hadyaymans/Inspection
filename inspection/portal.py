"""Client portal (BR-P3): a client signs in and sees only their own certificates, equipment, requests,
reports and documents; downloads them; and asks for a new inspection or a re-inspection.

Every function works out the customer from the signed-in user (Customer > Portal Users). Nothing takes a
customer from the browser, so a client cannot reach another client's data whatever they send.
"""

import io
import os

import frappe
from frappe import _
from frappe.utils import add_days, cint, date_diff, getdate, today

CLIENT_ROLE = "Inspection Client"
LPO_TYPES = {".pdf": b"%PDF", ".png": b"\x89PNG", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff"}
LPO_MAX_BYTES = 10 * 1024 * 1024


# ------------------------------------------------------------------ who is asking
def customer_of(user=None):
	user = user or frappe.session.user
	if user == "Guest":
		return None
	return frappe.db.get_value("Portal User", {"user": user, "parenttype": "Customer"}, "parent")


def require_customer():
	customer = customer_of()
	if not customer:
		frappe.throw(_("This account is not linked to a client."), frappe.PermissionError)
	return customer


def _own_certificate(name, customer):
	cert = frappe.db.get_value(
		"Inspection Certificate", {"name": name, "docstatus": 1}, ["name", "customer"], as_dict=True
	)
	if not cert or cert.customer != customer:
		frappe.throw(_("Certificate {0} was not found.").format(name), frappe.PermissionError)
	return cert.name


# ------------------------------------------------------------------ data
def certificates(customer, search=None, status=None, expiring=None, project=None, equipment=None):
	"""The customer's certificates and reports, newest first, with an expiry flag (30 / 60 days)."""
	settings = frappe.get_cached_doc("Inspection Settings")
	first, second = cint(settings.first_reminder_days) or 60, cint(settings.second_reminder_days) or 30
	filters = {"customer": customer, "docstatus": 1, "status": ("!=", "Withdrawn")}
	if status:
		filters["status"] = status
	elif not equipment:
		filters["status"] = ("not in", ("Withdrawn", "Superseded"))
	if expiring:
		filters.update(status="Valid", valid_until=("<=", add_days(today(), cint(expiring))))
	if equipment:
		filters["client_equipment"] = equipment
	rows = frappe.get_all(
		"Inspection Certificate",
		filters=filters,
		fields=["name", "document_type", "status", "result", "client_equipment", "equipment_type", "serial_no",
				"site_address", "inspection_date", "issue_date", "valid_until", "next_inspection_date",
				"inspection_type", "superseded_by"],
		order_by="issue_date desc, name desc",
	)
	sites = _site_projects(customer)
	type_names = dict(frappe.get_all("Equipment Type", fields=["name", "type_name"], as_list=True))
	equipment_no = dict(
		frappe.get_all("Client Equipment", filters={"customer": customer}, fields=["name", "equipment_no"],
					   as_list=True)
	)
	needle = (search or "").strip().lower()
	out = []
	for row in rows:
		row.type_name = type_names.get(row.equipment_type, row.equipment_type)
		row.equipment_no = equipment_no.get(row.client_equipment) or ""
		row.site, row.projects = sites.get(row.site_address, (row.site_address or "", []))
		row.days_left = date_diff(row.valid_until, today()) if row.valid_until else None
		row.flag = ""
		if row.status == "Valid" and row.days_left is not None:
			row.flag = "red" if row.days_left <= second else "amber" if row.days_left <= first else ""
		if project and project not in row.projects:
			continue
		if needle and needle not in " ".join(
			str(x or "") for x in (row.name, row.serial_no, row.equipment_no, row.type_name, row.site,
								   " ".join(row.projects))
		).lower():
			continue
		out.append(row)
	return out


def equipment(customer):
	sites = _site_projects(customer)
	type_names = dict(frappe.get_all("Equipment Type", fields=["name", "type_name"], as_list=True))
	rows = frappe.get_all(
		"Client Equipment",
		filters={"customer": customer, "status": ("!=", "Scrapped")},
		fields=["name", "equipment_no", "equipment_type", "serial_no", "manufacturer", "model", "status",
				"site_address", "last_inspection_date", "next_inspection_date", "current_certificate"],
		order_by="site_address, equipment_type, serial_no",
	)
	for row in rows:
		row.type_name = type_names.get(row.equipment_type, row.equipment_type)
		row.site, row.projects = sites.get(row.site_address, (row.site_address or "", []))
		row.days_left = date_diff(row.next_inspection_date, today()) if row.next_inspection_date else None
	return rows


def requests(customer):
	from inspection.inspection.doctype.inspection_request.inspection_request import (
		STAGE_OF_STATUS,
		submitted_quotation,
	)

	rows = frappe.get_all(
		"Inspection Request",
		filters={"customer": customer},
		fields=["name", "request_date", "request_kind", "request_source", "status", "requested_start", "po_no",
				"address", "docstatus", "sales_order", "lpo_status", "client_po_no", "lpo_return_reason"],
		order_by="creation desc",
	)
	for row in rows:
		row.quotation = row.docstatus == 1 and submitted_quotation(row.name)
		row.quotation_total = row.valid_till = None
		row.can_send_lpo = False
		if row.quotation:
			q = frappe.db.get_value(
				"Quotation", row.quotation, ["grand_total", "currency", "valid_till", "status"], as_dict=True
			)
			row.quotation_total = frappe.utils.fmt_money(q.grand_total, currency=q.currency)
			row.valid_till = q.valid_till
			row.can_send_lpo = _takes_lpo(row, q.valid_till, q.status)
		row.stage = STAGE_OF_STATUS.get(row.status, row.status)
		row.items = frappe.get_all(
			"Inspection Request Item",
			filters={"parent": row.name, "parenttype": "Inspection Request"},
			fields=["equipment_type", "client_equipment", "qty", "description"],
			order_by="idx",
		)
	return rows


def sites_of(customer):
	return [{"name": name, "title": title} for name, (title, _p) in _site_projects(customer).items()]


def _site_projects(customer):
	addresses = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Address", "link_doctype": "Customer", "link_name": customer},
		pluck="parent",
	)
	out = {}
	for a in frappe.get_all("Address", filters={"name": ("in", addresses or [""])},
							fields=["name", "address_title", "city"]):
		projects = frappe.get_all(
			"Address Project", filters={"parent": a.name, "parenttype": "Address"}, pluck="project_code",
			order_by="idx",
		)
		out[a.name] = (" — ".join(x for x in (a.address_title, a.city) if x), projects)
	return out


# ------------------------------------------------------------------ reports
REPORTS = {
	"defective": "Defective equipment",
	"due": "Inspections due",
	"followup": "Project follow-up",
	"history": "Equipment history",
}


def report(customer, kind, days=60, project=None, equipment_name=None):
	"""(columns, rows) of a portal report. Each row is a list in the order of the columns."""
	if kind == "defective":
		cols = ["Report No", "Equipment", "Serial No", "Site", "Inspected", "Findings"]
		rows = frappe.get_all(
			"Inspection Certificate",
			filters={"customer": customer, "docstatus": 1, "status": "Unsafe"},
			fields=["name", "equipment_type", "serial_no", "site_address", "inspection_date", "findings"],
			order_by="inspection_date desc",
		)
		sites = _site_projects(customer)
		return cols, [[r.name, r.equipment_type, r.serial_no, sites.get(r.site_address, ("",))[0],
					   r.inspection_date, r.findings or ""] for r in rows]
	if kind == "due":
		cols = ["Equipment", "Type", "Serial No", "Site", "Last Inspection", "Next Due", "Days Left", "Certificate"]
		limit = getdate(add_days(today(), cint(days) or 60))
		rows = [e for e in equipment(customer) if e.next_inspection_date and getdate(e.next_inspection_date) <= limit]
		rows.sort(key=lambda e: e.next_inspection_date)
		return cols, [[e.equipment_no or e.name, e.type_name, e.serial_no, e.site, e.last_inspection_date,
					   e.next_inspection_date, e.days_left, e.current_certificate or ""] for e in rows]
	if kind == "followup":
		return project_followup(customer, project)
	if kind == "history":
		cols = ["Document", "Status", "Result", "Inspection Type", "Inspected", "Issued", "Valid Until"]
		if not equipment_name:
			return cols, []
		if frappe.db.get_value("Client Equipment", equipment_name, "customer") != customer:
			frappe.throw(_("Equipment {0} was not found.").format(equipment_name), frappe.PermissionError)
		rows = certificates(customer, equipment=equipment_name)
		return cols, [[r.name, r.status, r.result, r.inspection_type, r.inspection_date, r.issue_date,
					   r.valid_until] for r in rows]
	frappe.throw(_("Unknown report."))


def project_followup(customer, project=None):
	"""One line per equipment, grouped by project and site: the last inspection, its result and certificate,
	expiry and the next inspection (decision 2026-12-12: general, for every client)."""
	cols = ["Project", "Site", "Equipment", "Type", "Serial No", "Last Inspection", "Result", "Document",
			"Valid Until", "Next Due", "Status"]
	latest = {}
	for c in frappe.get_all(
		"Inspection Certificate",
		filters={"customer": customer, "docstatus": 1, "status": ("not in", ("Withdrawn", "Superseded"))},
		fields=["name", "client_equipment", "result", "status", "inspection_date", "valid_until"],
		order_by="inspection_date asc, creation asc",
	):
		latest[c.client_equipment] = c
	out = []
	for e in equipment(customer):
		for code in e.projects or [""]:
			if project and code != project:
				continue
			c = latest.get(e.name) or frappe._dict()
			if not c:
				state = "Not inspected yet"
			elif c.status == "Unsafe":
				state = "Defective — re-inspection needed"
			elif e.days_left is not None and e.days_left < 0:
				state = "Overdue"
			elif e.days_left is not None and e.days_left <= 60:
				state = "Due soon"
			else:
				state = "In order"
			out.append([code, e.site, e.equipment_no or e.name, e.type_name, e.serial_no, c.get("inspection_date"),
						c.get("result") or "", c.get("name") or "", c.get("valid_until"), e.next_inspection_date,
						state])
	out.sort(key=lambda r: (r[0], r[1], r[2]))
	return cols, out


# ------------------------------------------------------------------ downloads
def _send(content, filename, content_type):
	frappe.local.response.filename = filename
	frappe.local.response.filecontent = content
	frappe.local.response.type = "download"
	frappe.local.response.content_type = content_type


def _certificate_pdf(name):
	return frappe.attach_print("Inspection Certificate", name, print_format="Inspection Certificate")["fcontent"]


@frappe.whitelist()
def download_certificate(name):
	customer = require_customer()
	name = _own_certificate(name, customer)
	_send(_certificate_pdf(name), f"{name}.pdf", "application/pdf")


@frappe.whitelist()
def download_certificates(names):
	"""Several certificates merged into one PDF, in the order chosen."""
	from pypdf import PdfReader, PdfWriter

	customer = require_customer()
	names = [n.strip() for n in (frappe.parse_json(names) if str(names).startswith("[") else str(names).split(","))
			 if n and n.strip()]
	if not names:
		frappe.throw(_("Choose at least one certificate."))
	if len(names) > 100:
		frappe.throw(_("Download at most 100 certificates at a time."))
	writer = PdfWriter()
	for name in names:
		writer.append(PdfReader(io.BytesIO(_certificate_pdf(_own_certificate(name, customer)))))
	out = io.BytesIO()
	writer.write(out)
	_send(out.getvalue(), f"Certificates-{today()}.pdf", "application/pdf")


@frappe.whitelist()
def export_certificates(search=None, status=None, expiring=None, project=None):
	from frappe.utils.xlsxutils import make_xlsx

	customer = require_customer()
	rows = certificates(customer, search, status, expiring, project)
	data = [["Document", "Type", "Status", "Equipment", "Serial No", "Site", "Projects", "Inspected", "Issued",
			 "Valid Until", "Days Left"]]
	data += [[r.name, r.document_type, r.status, r.type_name, r.serial_no, r.site, ", ".join(r.projects),
			  r.inspection_date, r.issue_date, r.valid_until, r.days_left] for r in rows]
	_send(make_xlsx(data, "Certificates").getvalue(), f"Certificates-{today()}.xlsx",
		  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@frappe.whitelist()
def export_report(kind, days=60, project=None, equipment_name=None):
	from frappe.utils.xlsxutils import make_xlsx

	customer = require_customer()
	cols, rows = report(customer, kind, days, project, equipment_name)
	title = REPORTS.get(kind, kind)
	_send(make_xlsx([cols, *rows], title[:30]).getvalue(), f"{title.replace(' ', '-')}-{today()}.xlsx",
		  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@frappe.whitelist()
def download_document(name):
	from inspection.inspection.doctype.client_document.client_document import visible_to

	customer = require_customer()
	doc = next((d for d in visible_to(customer) if d.name == name), None)
	if not doc:
		frappe.throw(_("Document {0} was not found.").format(name), frappe.PermissionError)
	import mimetypes

	file = frappe.get_doc("File", {"file_url": doc.file})
	_send(file.get_content(), file.file_name,
		  mimetypes.guess_type(file.file_name)[0] or "application/octet-stream")


# ------------------------------------------------------------------ requests from the portal
@frappe.whitelist(methods=["POST"])
def submit_request(kind, items, address=None, requested_start=None, notes=None):
	"""A new inspection or a re-inspection asked for on the portal. It reaches Sales as a Draft request."""
	customer = require_customer()
	items = frappe.parse_json(items) if isinstance(items, str) else items
	if kind not in ("New Inspection", "Re-inspection"):
		frappe.throw(_("Choose a new inspection or a re-inspection."))
	if not items:
		frappe.throw(_("Add at least one piece of equipment."))
	if address and address not in _site_projects(customer):
		frappe.throw(_("Site {0} was not found.").format(address), frappe.PermissionError)
	rows = []
	for i, item in enumerate(items, 1):
		equipment_name = (item.get("client_equipment") or "").strip()
		if equipment_name:
			owner = frappe.db.get_value("Client Equipment", equipment_name, "customer")
			if owner != customer:
				frappe.throw(_("Equipment {0} was not found.").format(equipment_name), frappe.PermissionError)
			rows.append({"client_equipment": equipment_name, "qty": 1, "description": item.get("description")})
		else:
			if kind == "Re-inspection":
				frappe.throw(_("Line {0}: a re-inspection is for equipment already on record.").format(i))
			if not item.get("equipment_type") or not frappe.db.exists("Equipment Type", item.get("equipment_type")):
				frappe.throw(_("Line {0}: choose the kind of equipment.").format(i))
			rows.append({"equipment_type": item["equipment_type"], "qty": max(cint(item.get("qty")), 1),
						 "description": item.get("description")})
	user = frappe.session.user
	contact = frappe.db.get_value("Contact", {"user": user}, "name") or frappe.db.get_value(
		"Contact Email", {"email_id": user, "parenttype": "Contact"}, "parent"
	)
	request = frappe.get_doc(
		{
			"doctype": "Inspection Request",
			"customer": customer,
			"request_source": "Portal",
			"request_kind": kind,
			"portal_user": user,
			"request_date": today(),
			"requested_start": requested_start or None,
			"address": address or None,
			"contact_person": contact,
			"contact_email": user,
			"customer_requirements": frappe.utils.escape_html(notes or ""),
			"items": rows,
		}
	)
	request.flags.ignore_permissions = True
	request.insert()
	_tell_sales(request.name, _("{0} asked for a {1} on the portal ({2})").format(
		request.customer_name or customer, _(kind).lower(), request.name
	))
	return request.name


# ------------------------------------------------------------------ quotation and LPO
def _takes_lpo(request, valid_till, quotation_status):
	"""A quotation the client declined (Lost) or one past its validity takes no purchase order."""
	return (request.status == "Quoted" and not request.sales_order and quotation_status != "Lost"
			and not (valid_till and getdate(valid_till) < getdate(today())))


def _own_request(name, customer):
	request = frappe.db.get_value(
		"Inspection Request", name,
		["name", "customer", "customer_name", "docstatus", "status", "sales_order"], as_dict=True,
	)
	if not request or request.customer != customer or request.docstatus != 1:
		frappe.throw(_("Request {0} was not found.").format(name), frappe.PermissionError)
	return request


@frappe.whitelist()
def download_quotation(request):
	from inspection.inspection.doctype.inspection_request.inspection_request import submitted_quotation

	name = _own_request(request, require_customer()).name
	quotation = submitted_quotation(name)
	if not quotation:
		frappe.throw(_("There is no quotation for this request yet."))
	frappe.flags.ignore_print_permissions = True
	_send(frappe.attach_print("Quotation", quotation)["fcontent"], f"{quotation}.pdf", "application/pdf")


@frappe.whitelist(methods=["POST"])
def submit_lpo(request, po_no, po_date):
	"""The client sends their purchase order. It waits for Sales: no Sales Order is made from the portal."""
	from inspection.inspection.doctype.inspection_request.inspection_request import submitted_quotation

	customer = require_customer()
	request = _own_request(request, customer)
	quotation = submitted_quotation(request.name)
	if not quotation or not _takes_lpo(
		request, *frappe.db.get_value("Quotation", quotation, ["valid_till", "status"])
	):
		frappe.throw(_("A purchase order cannot be sent for this request now. Please contact us."))
	po_no = (po_no or "").strip()
	if not po_no or len(po_no) > 140 or not po_date:
		frappe.throw(_("Enter the customer's purchase order (LPO) number and date."))
	po_date = getdate(po_date)
	upload = frappe.request.files.get("file")
	if not upload or not upload.filename:
		frappe.throw(_("Attach a copy of the purchase order."))
	extension = os.path.splitext(upload.filename)[1].lower()
	content = upload.stream.read(LPO_MAX_BYTES + 1)
	if len(content) > LPO_MAX_BYTES:
		frappe.throw(_("The file is larger than 10 MB."))
	if extension not in LPO_TYPES or not content.startswith(LPO_TYPES[extension]):
		frappe.throw(_("Send the purchase order as a PDF, PNG or JPG file."))
	if extension == ".pdf":
		_check_pdf_opens(content)
	file = frappe.get_doc({
		"doctype": "File",
		"file_name": f"LPO-{request.name}{extension}",
		"content": content,
		"is_private": 1,
		"attached_to_doctype": "Inspection Request",
		"attached_to_name": request.name,
	}).insert(ignore_permissions=True)
	frappe.db.set_value("Inspection Request", request.name, {
		"lpo_status": "Pending Review", "client_po_no": po_no, "client_po_date": po_date,
		"client_po_file": file.file_url, "lpo_return_reason": None,
	})
	_tell_sales(request.name, _("{0} sent purchase order {1} on the portal ({2})").format(
		request.customer_name or customer, frappe.utils.escape_html(po_no), request.name
	))
	return request.name


def _check_pdf_opens(content):
	"""Frappe parses every PDF it saves; a damaged one would end in a server error."""
	from frappe.utils.pdf import pdf_contains_js

	try:
		pdf_contains_js(content)
	except Exception:
		frappe.throw(_("This PDF file is damaged and cannot be opened. Please send another copy."))


def _tell_sales(request, subject):
	from inspection.inspection.doctype.inspection_work_order.inspection_work_order import _users_with_role

	for user in _users_with_role("Sales User"):
		frappe.get_doc({
			"doctype": "Notification Log", "for_user": user, "type": "Alert",
			"document_type": "Inspection Request", "document_name": request, "subject": subject,
		}).insert(ignore_permissions=True)


# ------------------------------------------------------------------ reminders
def send_expiry_reminders():
	"""Daily: e-mail each client once when a certificate is N1 days (default 60) and N2 days (30) from expiry."""
	settings = frappe.get_cached_doc("Inspection Settings")
	for days, field in ((cint(settings.first_reminder_days) or 60, "first_reminder_on"),
						(cint(settings.second_reminder_days) or 30, "second_reminder_on")):
		due = frappe.get_all(
			"Inspection Certificate",
			filters={"docstatus": 1, "status": "Valid", "valid_until": ("between", (today(), add_days(today(), days))),
					 field: ("is", "not set")},
			fields=["name", "customer", "equipment_type", "serial_no", "valid_until"],
		)
		for cert in due:
			if field == "first_reminder_on" and date_diff(cert.valid_until, today()) <= (
				cint(settings.second_reminder_days) or 30
			):
				# found late (e.g. issued for a short period): only the second, closer reminder is sent
				frappe.db.set_value("Inspection Certificate", cert.name, field, frappe.utils.now_datetime())
				continue
			_remind(cert, field)


def _remind(cert, field):
	recipients = set(
		frappe.get_all("Portal User", filters={"parent": cert.customer, "parenttype": "Customer"}, pluck="user")
	)
	email = frappe.db.get_value("Customer", cert.customer, "email_id")
	if email:
		recipients.add(email)
	if recipients:
		frappe.sendmail(
			recipients=sorted(recipients),
			subject=_("Certificate {0} expires on {1}").format(cert.name, frappe.utils.formatdate(cert.valid_until)),
			message=_(
				"Certificate {0} for {1} (serial {2}) expires on {3}. Book the next inspection from the client "
				"portal: {4}"
			).format(cert.name, cert.equipment_type, cert.serial_no or "-", frappe.utils.formatdate(cert.valid_until),
					 frappe.utils.get_url("/client")),
			reference_doctype="Inspection Certificate",
			reference_name=cert.name,
		)
	frappe.db.set_value("Inspection Certificate", cert.name, field, frappe.utils.now_datetime())


# ------------------------------------------------------------------ staff: give a client portal access
@frappe.whitelist()
def invite_portal_user(customer, email, first_name, last_name=None, send_welcome_email=1):
	"""Create (or reuse) the client's website user and link it to the customer."""
	frappe.has_permission("Customer", "write", customer, throw=True)
	email = (email or "").strip().lower()
	frappe.utils.validate_email_address(email, throw=True)
	owner = customer_of(email)
	if owner and owner != customer:
		frappe.throw(_("{0} already has portal access for {1}.").format(email, owner))
	if frappe.db.exists("User", email):
		user = frappe.get_doc("User", email)
		if user.user_type == "System User":
			frappe.throw(_("{0} is a staff account; use a separate e-mail for the client.").format(email))
	else:
		user = frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": first_name, "last_name": last_name,
			 "user_type": "Website User", "send_welcome_email": cint(send_welcome_email)}
		)
		user.flags.ignore_permissions = True
		user.insert()
	user.add_roles(CLIENT_ROLE)
	doc = frappe.get_doc("Customer", customer)
	if not any(row.user == email for row in doc.portal_users):
		doc.append("portal_users", {"user": email})
		doc.save()
	return email
