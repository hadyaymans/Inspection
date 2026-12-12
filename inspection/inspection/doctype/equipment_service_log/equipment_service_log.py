"""The life of a piece of test equipment: maintenance, checks, going out to site and back, faults,
out-of-service notices, repairs and return to service.

Submit applies the entry to the equipment: a fault, an out-of-service notice or a failed check takes it out
of service (job orders then refuse it); only the Technical Manager returns it to service, after a passed check.
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months

NEEDS_RESULT = ("Intermediate Check", "Check-out", "Check-in", "Return to Service")
TAKES_OUT = ("Fault", "Out of Service")


class EquipmentServiceLog(Document):
	def validate(self):
		if self.log_type in NEEDS_RESULT and not self.result:
			frappe.throw(_("{0} needs a result (OK or Not OK).").format(_(self.log_type)))

	def before_submit(self):
		from inspection.doctype_triggers.assets.asset.asset import is_test_equipment_usable

		if self.log_type == "Check-out":
			usable, reason = is_test_equipment_usable(self.asset, self.log_date)
			if not usable:
				frappe.throw(_("{0} cannot leave for site: {1}.").format(self.asset_name or self.asset, reason))
		if self.log_type == "Return to Service":
			if not ({"Technical Manager", "System Manager"} & set(frappe.get_roles())):
				frappe.throw(_("Only the Technical Manager returns equipment to service."), frappe.PermissionError)
			if self.result != "OK":
				frappe.throw(_("Equipment returns to service only after a check with result OK."))
			usable_calibration = frappe.db.get_value("Asset", self.asset, "calibration_status") != "Expired"
			if not usable_calibration:
				frappe.throw(_("Calibrate the equipment before returning it to service."))

	def on_submit(self):
		status = None
		if self.log_type in TAKES_OUT or (self.log_type in NEEDS_RESULT and self.result == "Not OK"):
			status = "Out of Service"
		elif self.log_type == "Return to Service":
			status = "In Service"
		if status:
			frappe.db.set_value("Asset", self.asset, "service_status", status)
			if status == "Out of Service":
				notify_technical_managers(
					_("{0} taken out of service ({1}): {2}").format(
						self.asset_name or self.asset, _(self.log_type), self.description
					),
					self,
				)
		if self.log_type == "Preventive Maintenance":
			months = frappe.db.get_value("Asset", self.asset, "maintenance_frequency_months")
			frappe.db.set_value(
				"Asset",
				self.asset,
				{
					"last_maintenance_date": self.log_date,
					"next_maintenance_date": add_months(self.log_date, months) if months else None,
				},
			)
		self.db_set("service_status_after", frappe.db.get_value("Asset", self.asset, "service_status"))


def notify_technical_managers(subject, doc):
	from inspection.inspection.doctype.inspection_work_order.inspection_work_order import _users_with_role

	for user in _users_with_role("Technical Manager"):
		frappe.get_doc(
			{
				"doctype": "Notification Log",
				"for_user": user,
				"type": "Alert",
				"document_type": doc.doctype,
				"document_name": doc.name,
				"subject": subject,
			}
		).insert(ignore_permissions=True)
