"""A temperature and humidity reading where test equipment is stored. The limits come from Inspection
Settings; a reading outside them needs the action taken and alerts the Quality Manager."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class StorageConditionLog(Document):
	def validate(self):
		settings = frappe.get_cached_doc("Inspection Settings")
		low, high = flt(settings.storage_min_temp or 15), flt(settings.storage_max_temp or 30)
		humid = flt(settings.storage_max_humidity or 70)
		self.limits = f"{low:g} to {high:g} °C, humidity up to {humid:g} %"
		self.within_limits = int(low <= flt(self.temperature) <= high and 0 <= flt(self.humidity) <= humid)
		if not self.within_limits and not (self.action_taken or "").strip():
			frappe.throw(_("The reading is outside the limits ({0}). Write the action taken.").format(self.limits))

	def after_insert(self):
		if self.within_limits:
			return
		from inspection.inspection.doctype.inspection_work_order.inspection_work_order import _users_with_role

		for user in _users_with_role("Quality Manager"):
			frappe.get_doc(
				{
					"doctype": "Notification Log",
					"for_user": user,
					"type": "Alert",
					"document_type": self.doctype,
					"document_name": self.name,
					"subject": _("Storage out of limits at {0}: {1} °C, {2} %").format(
						self.location, self.temperature, self.humidity
					),
				}
			).insert(ignore_permissions=True)
