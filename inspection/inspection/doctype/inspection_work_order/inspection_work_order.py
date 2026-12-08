"""Scheduled inspection work linked to a customer request."""

import frappe
from frappe.model.document import Document
from frappe.utils import get_datetime


class InspectionWorkOrder(Document):
	def validate(self):
		self.validate_request()
		self.validate_schedule()

	def validate_request(self):
		if not self.inspection_request:
			return

		request = frappe.db.get_value(
			"Inspection Request",
			self.inspection_request,
			["customer", "equipment_description"],
			as_dict=True,
		)
		if not request:
			frappe.throw(frappe._("Inspection Request {0} does not exist.").format(self.inspection_request))

		if self.customer and self.customer != request.customer:
			frappe.throw(frappe._("The job order customer must match its Inspection Request."))
		if self.equipment_description and self.equipment_description != request.equipment_description:
			frappe.throw(frappe._("Equipment description must match its Inspection Request."))

		self.customer = request.customer
		self.equipment_description = request.equipment_description

	def validate_schedule(self):
		if self.scheduled_start and self.scheduled_end:
			if get_datetime(self.scheduled_end) < get_datetime(self.scheduled_start):
				frappe.throw(frappe._("Scheduled end cannot be before scheduled start."))
