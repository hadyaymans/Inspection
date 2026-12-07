"""Customer inspection intake record."""

import frappe
from frappe.model.document import Document
from frappe.utils import getdate


class InspectionRequest(Document):
	def validate(self):
		self.validate_requested_dates()
		self.validate_commercial_links()

	def validate_requested_dates(self):
		if self.requested_start and self.requested_due:
			if getdate(self.requested_due) < getdate(self.requested_start):
				frappe.throw(frappe._("Requested due date cannot be before the requested start date."))

	def validate_commercial_links(self):
		if self.quotation:
			quotation = frappe.db.get_value(
				"Quotation", self.quotation, ["quotation_to", "party_name"], as_dict=True
			)
			if not quotation:
				frappe.throw(frappe._("Quotation {0} does not exist.").format(self.quotation))
			if quotation.quotation_to != "Customer" or quotation.party_name != self.customer:
				frappe.throw(
					frappe._("The linked quotation must belong to the customer on this request.")
				)

		if self.sales_order:
			customer = frappe.db.get_value("Sales Order", self.sales_order, "customer")
			if not customer:
				frappe.throw(frappe._("Sales Order {0} does not exist.").format(self.sales_order))
			if customer != self.customer:
				frappe.throw(
					frappe._("The linked sales order must belong to the customer on this request.")
				)
