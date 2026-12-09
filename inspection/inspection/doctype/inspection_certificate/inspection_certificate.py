"""Inspection certificate (Safe, CERT-YYYY-#####) or inspection report (Unsafe, RPT-YYYY-#####).

Issued only by approving an Inspection Record, and never edited afterwards. A correction withdraws the
record, amends and re-approves it; the new certificate supersedes the old one.
"""

import base64
import io

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, cint, get_url, getdate, now_datetime, today

SERIES = {"Safe": "CERT-.YYYY.-.#####", "Unsafe": "RPT-.YYYY.-.#####"}


class InspectionCertificate(Document):
	def validate(self):
		if not self.flags.issuing:
			frappe.throw(_("Certificates are issued by approving an Inspection Record."), frappe.PermissionError)

	def on_submit(self):
		if self.supersedes:
			frappe.db.set_value(
				"Inspection Certificate", self.supersedes, {"status": "Superseded", "superseded_by": self.name}
			)
		self.update_equipment()
		method = "inspection.inspection.doctype.inspection_certificate.inspection_certificate.email_certificate"
		if frappe.in_test:
			email_certificate(self.name)
			return
		try:
			frappe.enqueue(method, name=self.name, enqueue_after_commit=True)
		except Exception:
			# no background workers (Redis down): send it in this request once the certificate is saved
			frappe.db.after_commit.add(lambda: _email_and_commit(self.name))

	def before_cancel(self):
		frappe.throw(_("A certificate cannot be cancelled. Withdraw its inspection record and reissue it."))

	def update_equipment(self):
		values = {"last_inspection_date": self.inspection_date}
		if self.result == "Safe":
			values.update(current_certificate=self.name, next_inspection_date=self.next_inspection_date)
		else:
			values.update(current_certificate=None, next_inspection_date=None)
		frappe.db.set_value("Client Equipment", self.client_equipment, values)

	def verification_url(self):
		return get_url(f"/verify-certificate?key={self.verification_key}")

	def qr_data_uri(self):
		import pyqrcode

		buffer = io.BytesIO()
		pyqrcode.create(self.verification_url()).png(buffer, scale=4)
		return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def issue(record):
	"""Certificate or report for an approved Inspection Record."""
	previous = None
	if record.amended_from:
		previous = frappe.db.get_value("Inspection Record", record.amended_from, "certificate")
	period = cint(record.certificate_period) if record.result == "Safe" else 0
	if record.result == "Safe" and period not in (1, 3, 6, 12):
		frappe.throw(_("Choose a certificate period of 1, 3, 6 or 12 months."))
	issued_on = getdate(today())
	equipment = frappe.db.get_value(
		"Client Equipment", record.client_equipment, ["serial_no", "site_address"], as_dict=True
	)
	certificate = frappe.get_doc(
		{
			"doctype": "Inspection Certificate",
			"naming_series": SERIES[record.result],
			"document_type": "Certificate" if record.result == "Safe" else "Report",
			"status": "Valid" if record.result == "Safe" else "Unsafe",
			"result": record.result,
			"customer": record.customer,
			"issue_date": issued_on,
			"period_months": period,
			"valid_until": add_months(record.inspection_date, period) if period else None,
			"next_inspection_date": add_months(record.inspection_date, period) if period else None,
			"client_equipment": record.client_equipment,
			"equipment_type": record.equipment_type,
			"serial_no": equipment.serial_no,
			"site_address": equipment.site_address,
			"inspection_record": record.name,
			"work_order": record.work_order,
			"inspection_type": record.inspection_type,
			"inspection_date": record.inspection_date,
			"findings": record.findings,
			"supersedes": previous,
			"verification_key": frappe.generate_hash(length=20),
		}
	)
	certificate.flags.issuing = True
	certificate.insert(ignore_permissions=True)
	certificate.flags.issuing = True
	certificate.submit()
	return certificate


def email_certificate(name):
	certificate = frappe.get_doc("Inspection Certificate", name)
	request = frappe.db.get_value("Inspection Work Order", certificate.work_order, "inspection_request")
	recipient = frappe.db.get_value("Inspection Request", request, "contact_email") or frappe.db.get_value(
		"Customer", certificate.customer, "email_id"
	)
	if not recipient:
		certificate.add_comment("Comment", _("Not emailed: the customer has no email address."))
		return
	label = _("Inspection Certificate") if certificate.result == "Safe" else _("Inspection Report")
	try:
		frappe.sendmail(
			recipients=[recipient],
			subject=f"{label} {certificate.name}",
			message=_("Please find attached {0} {1} for {2} (serial {3}).").format(
				label, certificate.name, certificate.equipment_type, certificate.serial_no or "-"
			),
			attachments=[frappe.attach_print("Inspection Certificate", name, print_format="Inspection Certificate")],
			reference_doctype="Inspection Certificate",
			reference_name=name,
		)
	except frappe.OutgoingEmailError:
		certificate.add_comment("Comment", _("Not emailed: no outgoing email account is set up."))
		return
	frappe.db.set_value("Inspection Certificate", name, {"emailed_to": recipient, "emailed_on": now_datetime()})


def _email_and_commit(name):
	email_certificate(name)
	frappe.db.commit()


def expire_certificates():
	"""Daily: valid certificates past their date become Expired."""
	for name in frappe.get_all(
		"Inspection Certificate", {"docstatus": 1, "status": "Valid", "valid_until": ("<", today())}, pluck="name"
	):
		frappe.db.set_value("Inspection Certificate", name, "status", "Expired")
