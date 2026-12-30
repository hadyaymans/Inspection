"""Customer inspection request: intake (sales), then the service order (technical scope), then the quotation.

The request is also the hub of the job (phase 2b): from it the client's acceptance creates the Sales Order,
one dialog schedules every piece of equipment, and the invoice is raised, without opening those documents.
"""

import json

import erpnext
import frappe
from erpnext.accounts.party import get_party_account_currency
from erpnext.setup.utils import get_exchange_rate
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, add_to_date, cint, flt, get_datetime, getdate, today

from inspection.inspection.doctype.inspection_checklist_template.inspection_checklist_template import (
	get_current_template,
	template_method,
)

STAGES = ("Request", "Service Order", "Quoted", "Ordered", "Scheduled", "Certified", "Invoiced")
STAGE_OF_STATUS = {
	"Draft": "Request",
	"Technical Review": "Request",
	"Service Order": "Service Order",
	"Quoted": "Quoted",
	"Ordered": "Ordered",
	"Scheduled": "Scheduled",
	"Inspected": "Scheduled",
	"Certified": "Certified",
	"Invoiced": "Invoiced",
}


class InspectionRequest(Document):
	def validate(self):
		self.validate_requested_dates()
		self.validate_items()
		self.set_totals()
		if self.contact_person and not self.contact_email:
			self.contact_email = frappe.db.get_value("Contact", self.contact_person, "email_id")
		if self.docstatus == 0:
			self.status = "Technical Review" if self.get("workflow_state") == "Technical Review" else "Draft"

	def set_totals(self):
		self.total_qty = sum(cint(row.qty) for row in self.items)
		self.total_rate = sum(flt(row.rate) for row in self.items)
		self.total_amount = sum(cint(row.qty) * flt(row.rate) for row in self.items)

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
			# the current approved checklist of the type brings its method; the Technical Manager may change it
			if not row.inspection_method:
				row.inspection_method = template_method(get_current_template(row.equipment_type))

	def before_submit(self):
		"""Leaving technical review: the service order must be complete."""
		for row in self.items:
			if not row.inspection_type:
				frappe.throw(_("Row {0}: the Technical Manager must set the inspection type.").format(row.idx))
		from inspection.inspection.doctype.capability_review.capability_review import check_request

		check_request(self)
		self.status = "Service Order"

	def before_cancel(self):
		# The request and its quotation link to each other, so neither could ever be cancelled.
		# A quotation the client declined (Lost) no longer holds the request.
		quotation = frappe.db.get_value(
			"Quotation",
			{"inspection_request": self.name, "docstatus": 1, "status": ("!=", "Lost")},
			["name", "status"],
			as_dict=True,
		)
		if quotation:
			frappe.throw(
				_("Quotation {0} is {1}. Only a request whose quotation the client declined (Lost) can be cancelled.").format(
					quotation.name, _(quotation.status)
				)
			)
		self.ignore_linked_doctypes = ("Quotation",)

	def on_cancel(self):
		self.db_set("status", "Cancelled")


def set_status(name, status, **values):
	frappe.db.set_value("Inspection Request", name, {"status": status, **values})


def get_customer_currency(customer, company):
	"""Currency to quote the customer in.

	A foreign receivable account binds the customer's invoices to its currency, so it comes first. ERPNext falls
	back to the company's default receivable account, so an account in the company currency says nothing and the
	Billing Currency decides; else the company currency.
	"""
	company_currency = erpnext.get_company_currency(company)
	account_currency = get_party_account_currency("Customer", customer, company)
	if account_currency and account_currency != company_currency:
		return account_currency
	return frappe.db.get_value("Customer", customer, "default_currency") or company_currency


def get_selling_price_list(customer, *currencies):
	"""First selling price list in the first of currencies that has one.

	For each currency: the customer's price list, the customer group's, then Selling Settings' default, if in that
	currency; else any enabled selling price list in it. None if no currency has one.
	"""
	customer_list, group = frappe.db.get_value("Customer", customer, ["default_price_list", "customer_group"])
	preferred = [
		customer_list,
		frappe.db.get_value("Customer Group", group, "default_price_list"),
		frappe.db.get_single_value("Selling Settings", "selling_price_list"),
	]
	for currency in currencies:
		for price_list in filter(None, preferred):
			if frappe.db.get_value("Price List", {"name": price_list, "enabled": 1, "selling": 1}, "currency") == currency:
				return price_list
		price_list = frappe.db.get_value("Price List", {"selling": 1, "enabled": 1, "currency": currency})
		if price_list:
			return price_list
	return None


def get_quotation_company(vat_template):
	return (
		frappe.db.get_value("Sales Taxes and Charges Template", vat_template, "company")
		or frappe.defaults.get_user_default("Company")
		or frappe.db.get_single_value("Global Defaults", "default_company")
	)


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
	company = get_quotation_company(settings.vat_template)
	company_currency = erpnext.get_company_currency(company)
	currency = get_customer_currency(request.customer, company)
	conversion_rate = 1
	if currency != company_currency:
		conversion_rate = get_exchange_rate(currency, company_currency, today(), "for_selling")
		if not conversion_rate:
			frappe.throw(
				_(
					"There is no exchange rate from {0} to {1} for today. Add a Currency Exchange record, or enable "
					"automatic rates in Currency Exchange Settings, then create the quotation again."
				).format(currency, company_currency),
				title=_("Exchange Rate Missing"),
			)
	quotation = frappe.new_doc("Quotation")
	# preset before set_missing_values: ERPNext fills the customer's details only where still empty
	quotation.update(
		{
			"company": company,
			"currency": currency,
			"conversion_rate": conversion_rate,
			"selling_price_list": get_selling_price_list(request.customer, currency, company_currency),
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
				"rate": flt(row.rate),  # already in the customer's currency: no conversion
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


# ---------------------------------------------------------------------- the hub (phase 2b)
@frappe.whitelist()
def get_progress(name):
	"""Everything the request's hub shows: the stage, the linked documents and each machine's progress."""
	request = frappe.get_doc("Inspection Request", name)
	request.check_permission("read")
	stage = STAGE_OF_STATUS.get(request.status)
	quotation = frappe.db.get_value(
		"Quotation", {"inspection_request": name, "docstatus": ("<", 2)}, ["name", "docstatus", "valid_till"],
		as_dict=True, order_by="creation desc",
	)
	jobs = frappe.get_all(
		"Inspection Work Order",
		{"inspection_request": name, "docstatus": ("<", 2)},
		["name", "status", "docstatus", "scheduled_start", "lead_inspector_name", "report_status"],
		order_by="scheduled_start",
	)
	rows = []
	scheduled = {}
	for job in jobs:
		for row in frappe.get_all(
			"Job Order Equipment",
			{"parent": job.name, "parenttype": "Inspection Work Order"},
			["client_equipment", "inspection_record"],
		):
			scheduled[row.client_equipment] = (job, row.inspection_record)
	for item in request.items:
		job, record_name = scheduled.get(item.client_equipment, (None, None))
		record = certificate = None
		if record_name:
			record = frappe.db.get_value(
				"Inspection Record", record_name, ["name", "workflow_state", "result", "certificate"], as_dict=True
			)
			if record and record.certificate:
				certificate = frappe.db.get_value(
					"Inspection Certificate", record.certificate, ["name", "document_type", "status"], as_dict=True
				)
		rows.append(
			{
				"equipment_type": item.equipment_type,
				"client_equipment": item.client_equipment,
				"qty": item.qty,
				"inspection_type": item.inspection_type,
				"job": job,
				"record": record,
				"certificate": certificate,
			}
		)
	return {
		"stages": STAGES,
		"stage": stage,
		"status": request.status,
		"quotation": quotation,
		"sales_order": request.sales_order,
		"lpo": {
			"status": request.lpo_status,
			"po_no": request.client_po_no,
			"po_date": request.client_po_date,
			"po_file": request.client_po_file,
		},
		"po_no": request.po_no,
		"sales_invoice": request.sales_invoice,
		"jobs": jobs,
		"rows": rows,
		"unscheduled": [
			r["client_equipment"] for r in rows if r["client_equipment"] and not r["job"]
		],
		"unregistered": sum(1 for r in rows if not r["client_equipment"]),
	}


def submitted_quotation(request_name):
	return frappe.db.get_value(
		"Quotation", {"inspection_request": request_name, "docstatus": 1}, "name", order_by="creation desc"
	)


@frappe.whitelist()
def accept_quotation(request, po_no, po_date, po_file=None):
	"""The client accepted: record their purchase order (LPO) and create the Sales Order behind the scenes."""
	doc = frappe.get_doc("Inspection Request", request)
	doc.check_permission("read")
	frappe.has_permission("Sales Order", "create", throw=True)
	if doc.sales_order:
		frappe.throw(_("Sales Order {0} already exists for this request.").format(doc.sales_order))
	if not (po_no or "").strip() or not po_date:
		frappe.throw(_("Enter the customer's purchase order (LPO) number and date."))
	quotation = submitted_quotation(doc.name)
	if not quotation:
		frappe.throw(_("Submit the quotation before recording the client's acceptance."))

	from erpnext.selling.doctype.quotation.quotation import make_sales_order

	order = make_sales_order(quotation)
	order.po_no = po_no.strip()
	order.po_date = po_date
	order.inspection_request = doc.name
	due = doc.requested_due and getdate(doc.requested_due)
	order.delivery_date = due if due and due >= getdate(today()) else add_days(today(), 30)
	order.insert()
	order.submit()
	if po_file:
		frappe.get_doc(
			{
				"doctype": "File",
				"file_url": po_file,
				"attached_to_doctype": "Sales Order",
				"attached_to_name": order.name,
			}
		).insert()
	return order.name


@frappe.whitelist(methods=["POST"])
def return_lpo(request, reason):
	"""Sales sends the client's uploaded LPO back: the client sees the reason on the portal and sends it again."""
	doc = frappe.get_doc("Inspection Request", request)
	doc.check_permission("read")
	frappe.has_permission("Sales Order", "create", throw=True)
	if doc.lpo_status != "Pending Review":
		frappe.throw(_("There is no purchase order from the client waiting for review."))
	if not (reason or "").strip():
		frappe.throw(_("Write why the purchase order is returned."))
	doc.db_set({"lpo_status": "Returned", "lpo_return_reason": reason.strip()})
	doc.add_comment("Info", _("LPO {0} returned to the client: {1}").format(
		frappe.utils.escape_html(doc.client_po_no), frappe.utils.escape_html(reason.strip())
	))


@frappe.whitelist()
def get_schedule_defaults(request):
	"""Rows for the scheduling dialog: the registered equipment not yet on a job order."""
	progress = get_progress(request)
	lead_days = frappe.get_cached_doc("Inspection Settings").min_scheduling_lead_days or 0
	start = add_to_date(getdate(add_days(today(), max(lead_days, 1))), hours=9)
	types = {r["client_equipment"]: r for r in progress["rows"]}
	methods = dict(frappe.get_all(
		"Inspection Request Item", {"parent": request}, ["client_equipment", "inspection_method"], as_list=True
	))
	return {
		"start": str(start),
		"end": str(add_to_date(start, hours=4)),
		"rows": [
			{
				"client_equipment": name,
				"equipment_type": types[name]["equipment_type"],
				"inspection_type": types[name]["inspection_type"],
				"inspection_method": methods.get(name),
				"serial_no": frappe.db.get_value("Client Equipment", name, "serial_no"),
			}
			for name in progress["unscheduled"]
		],
	}


@frappe.whitelist()
def schedule_jobs(request, rows, test_equipment=None):
	"""One dialog, every machine: rows sharing inspectors and times become one scheduled job order.

	Each job order is inserted and submitted, so every phase 2 check (authorization, double booking,
	conflict of interest, calibration, lead days) still applies. Any refusal rolls the whole dialog back.
	"""
	rows = json.loads(rows) if isinstance(rows, str) else rows
	test_equipment = json.loads(test_equipment) if isinstance(test_equipment, str) else (test_equipment or [])
	frappe.has_permission("Inspection Work Order", "submit", throw=True)
	if not rows:
		frappe.throw(_("Add at least one piece of equipment to schedule."))

	groups = {}
	for idx, row in enumerate(rows, 1):
		row = frappe._dict(row)
		if not (row.client_equipment and row.lead_inspector and row.scheduled_start and row.scheduled_end):
			frappe.throw(_("Row {0}: equipment, lead inspector, start and end are required.").format(idx))
		if row.assistant == row.lead_inspector:
			row.assistant = None
		key = (row.lead_inspector, row.assistant or "", str(get_datetime(row.scheduled_start)),
			   str(get_datetime(row.scheduled_end)))
		groups.setdefault(key, []).append(row.client_equipment)

	assets = [a.get("asset") if isinstance(a, dict) else a for a in test_equipment]
	created = []
	for (lead, assistant, start, end), equipment in groups.items():
		job = make_work_order(request)
		job.equipment = [r for r in job.equipment if r.client_equipment in equipment]
		missing = set(equipment) - {r.client_equipment for r in job.equipment}
		if missing:
			frappe.throw(_("{0} is not on this request.").format(", ".join(sorted(missing))))
		job.scheduled_start, job.scheduled_end = start, end
		job.append("inspectors", {"employee": lead, "team_role": "Lead"})
		if assistant:
			job.append("inspectors", {"employee": assistant, "team_role": "Assistant"})
		for asset in filter(None, assets):
			job.append("test_equipment", {"asset": asset})
		job.insert()
		job.submit()
		created.append(job.name)
	return created


@frappe.whitelist()
def make_sales_invoice(source_name):
	"""Invoice from the hub: built from the Sales Order once every job order is reported."""
	request = frappe.get_doc("Inspection Request", source_name)
	request.check_permission("read")
	if request.sales_invoice:
		frappe.throw(_("Sales Invoice {0} already exists for this request.").format(request.sales_invoice))
	if request.status != "Certified":
		frappe.throw(_("Invoice the inspection after its certificates or reports are issued."))

	from erpnext.selling.doctype.sales_order.sales_order import make_sales_invoice as from_order

	invoice = from_order(request.sales_order)
	invoice.inspection_request = request.name
	return invoice
