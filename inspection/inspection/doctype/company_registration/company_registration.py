"""Company registrations (commercial register, licences, accreditation) with an alert before each expires."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, date_diff, getdate, today

from inspection.inspection.doctype.corrective_action.corrective_action import notify_role


def status_of(expiry, notice):
	left = date_diff(expiry, today())
	return "Expired" if left < 0 else "Expiring Soon" if left <= cint(notice) else "Valid"


class CompanyRegistration(Document):
	def validate(self):
		if self.issue_date and getdate(self.expiry_date) <= getdate(self.issue_date):
			frappe.throw(_("The expiry date must be after the issue date."))
		if self.notice_days is None:
			self.notice_days = cint(frappe.db.get_single_value("Inspection Settings", "registration_notice_days")) or 60
		self.company = self.company or frappe.defaults.get_global_default("company")
		self.status = status_of(self.expiry_date, self.notice_days)


def expiry_alerts():
	"""Daily: refresh the status and tell the General Manager, Quality Manager and Admin Officers."""
	for r in frappe.get_all("Company Registration", fields=["name", "registration_type", "registration_no",
															 "expiry_date", "notice_days", "status", "responsible"]):
		status = status_of(r.expiry_date, r.notice_days)
		if status != r.status:
			frappe.db.set_value("Company Registration", r.name, "status", status, update_modified=False)
		if status == "Valid":
			continue
		subject = (_("{0} {1} expires on {2}") if status == "Expiring Soon" else _("{0} {1} expired on {2}")).format(
			_(r.registration_type), r.registration_no, frappe.format(r.expiry_date, "Date"))
		user = frappe.db.get_value("Employee", r.responsible, "user_id") if r.responsible else None
		for role in ("General Manager", "Quality Manager", "Admin Officer"):
			notify_role(role, subject, "Company Registration", r.name, extra_users=[user])
