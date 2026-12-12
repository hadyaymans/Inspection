"""Software used for inspection results. It is Validated only while its current version has passed a
validation; a new version needs a new validation. Its password is stored encrypted (decision 2026-12-12)."""

import frappe
from frappe import _
from frappe.model.document import Document

REVEAL_ROLES = {"Technical Manager", "System Manager"}


class LabSoftware(Document):
	def validate(self):
		if self.status == "Retired":
			return
		runs = sorted(
			(row for row in self.validations if row.version == self.version),
			key=lambda row: str(row.validated_on),
		)
		if runs and runs[-1].result == "Pass":
			self.status, self.last_validated_on = "Validated", runs[-1].validated_on
		else:
			self.status = "Not Validated"


@frappe.whitelist()
def reveal_password(doctype, name):
	"""The stored password of a Lab Software or device (Asset), for the Technical Manager only."""
	fields = {"Lab Software": "password", "Asset": "device_password"}
	if doctype not in fields:
		frappe.throw(_("Not a record with a stored password."))
	if not REVEAL_ROLES & set(frappe.get_roles()):
		frappe.throw(_("Only the Technical Manager can see stored passwords."), frappe.PermissionError)
	doc = frappe.get_doc(doctype, name)
	doc.check_permission("read")
	password = doc.get_password(fields[doctype], raise_exception=False)
	doc.add_comment("Info", _("Password revealed by {0}").format(frappe.session.user))
	return password
