"""Customer inspection request: intake (sales), then the service order (technical scope), then the quotation."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, flt, getdate, today


class InspectionRequest(Document):
	def validate(self):
		self.validate_requested_dates()
		self.validate_items()
		if self.contact_person and not self.contact_email:
			self.contact_email = frappe.db.get_value("Contact", self.contact_person, "email_id")
		if self.docstatus == 0:
			self.status = "Technical Review" if self.get("workflow_state") == "Technical Review" else "Draft"

	def validate_requested_dates(self):
		if self.requested_start and self.requested_due:
			if getdate(self.requested_due) < getdate(self.requested_start):
				frappe.throw(_("Requested due date cannot be before the requested start date."))

	def validate_items(self):
		for row in self.items:
			if row.client_equipment:
				equipment = frappe.db.get_value(
					"Client Equipment", row.client_equipment, ["customer", "equipment_type", "status"], as_dict=True
				)
				if equipment.customer != self.customer:
					frappe.throw(_("Row {0}: {1} belongs to another customer.").format(row.idx, row.client_equipment))
				if equipment.status == "Scrapped":
					frappe.throw(_("Row {0}: {1} is scrapped.").format(row.idx, row.client_equipment))
				row.equipment_type = equipment.equipment_type
				row.qty = 1
			if not row.service_item:
				row.service_item = frappe.db.get_value("Equipment Type", row.equipment_type, "service_item")

	def before_submit(self):
		"""Leaving technical review: the service order must be complete."""
		for row in self.items:
			if not row.inspection_type:
				frappe.throw(_("Row {0}: the Technical Manager must set the inspection type.").format(row.idx))
		self.status = "Service Order"

	def on_cancel(self):
		self.db_set("status", "Cancelled")


def set_status(name, status, **values):
	frappe.db.set_value("Inspection Request", name, {"status": status, **values})


@frappe.whitelist()
def make_quotation(source_name):
	"""Quotation for an approved service order: numbered, versioned by amendment, valid N days, VAT applied."""
	request = frappe.get_doc("Inspection Request", source_name)
	request.check_permission("read")
	frappe.has_permission("Quotation", "create", throw=True)
	if request.docstatus != 1:
		frappe.throw(_("Approve the service order before quoting."))
	existing = frappe.db.get_value("Quotation", {"inspection_request": source_name, "docstatus": ("<", 2)})
	if existing:
		frappe.throw(_("Quotation {0} already exists for this request. Amend it for a new version.").format(existing))

	settings = frappe.get_cached_doc("Inspection Settings")
	if not settings.vat_template:
		frappe.throw(_("Set the VAT template in Inspection Settings."))
	quotation = frappe.new_doc("Quotation")
	quotation.update(
		{
			"quotation_to": "Customer",
			"party_name": request.customer,
			"contact_person": request.contact_person,
			"customer_address": request.address,
			"transaction_date": today(),
			"valid_till": add_days(today(), settings.quotation_validity_days or 30),
			"inspection_request": request.name,
			"taxes_and_charges": settings.vat_template,
			"order_type": "Sales",
		}
	)
	for row in request.items:
		if not row.service_item:
			frappe.throw(_("Row {0}: equipment type {1} has no service item.").format(row.idx, row.equipment_type))
		quotation.append(
			"items",
			{
				"item_code": row.service_item,
				"qty": row.qty or 1,
				"rate": flt(row.rate),
				"description": " / ".join(
					filter(None, [row.equipment_type, row.client_equipment, row.inspection_type, row.description])
				),
			},
		)
	quotation.set_missing_values()
	quotation.set_taxes()
	quotation.calculate_taxes_and_totals()
	return quotation


@frappe.whitelist()
def make_work_order(source_name):
	"""Draft job order for the request's registered equipment, for the Technical Manager to schedule."""
	request = frappe.get_doc("Inspection Request", source_name)
	request.check_permission("read")
	if not request.sales_order:
		frappe.throw(_("Record the customer's purchase order as a Sales Order before scheduling."))
	job = frappe.new_doc("Inspection Work Order")
	job.inspection_request = request.name
	job.customer = request.customer
	job.sales_order = request.sales_order
	job.site_address = request.address
	for row in request.items:
		if row.client_equipment:
			job.append(
				"equipment",
				{
					"client_equipment": row.client_equipment,
					"equipment_type": row.equipment_type,
					"inspection_type": row.inspection_type,
					"inspection_method": row.inspection_method,
				},
			)
	return job
