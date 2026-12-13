"""Inspection cost and profit (BR-P8, «most profitable services»), from data the system already has.

Nobody types a cost on a job. Per job order of the invoiced request:
- inspectors' hours: from Start Job to Complete Site Visit; the planned times when the visit was not closed, or
  when the recorded time is more than three times the plan; across days only working hours count;
- each inspector's hour costs the Hourly Cost of their Inspector Category (set once by Accounts);
- travel: the Travel Cost per Visit of the job's site (set once per site).
Per invoice line: the Equipment Cost per Inspection of the service, times the quantity.
The jobs' cost is shared between the invoice lines by their net amount. It is worked out when the invoice is
submitted and kept on it, so later changes to the rates do not rewrite past profit.
"""

import frappe
from frappe.utils import flt, get_datetime

from inspection.working_hours import working_hours_between

TOO_LONG = 3  # a recorded visit longer than three times the plan is taken as a forgotten Complete Site Visit


def job_hours(job):
	planned = working_hours_between(job.scheduled_start, job.scheduled_end) if job.scheduled_start and job.scheduled_end else 0
	if job.started_on and job.completed_on and get_datetime(job.completed_on) > get_datetime(job.started_on):
		actual = working_hours_between(job.started_on, job.completed_on)
		if not planned or actual <= TOO_LONG * planned:
			return actual
	return planned


def job_cost(job_name):
	"""(hours, labour, travel) of one job order."""
	job = frappe.get_doc("Inspection Work Order", job_name)
	hours = job_hours(job)
	people = {row.employee for row in job.inspectors if row.employee} | ({job.lead_inspector} if job.lead_inspector else set())
	rate = 0.0
	for employee in people:
		category = frappe.db.get_value("Employee", employee, "inspector_category")
		rate += flt(frappe.db.get_value("Inspector Category", category, "hourly_cost")) if category else 0
	travel = flt(frappe.db.get_value("Address", job.site_address, "travel_cost")) if job.site_address else 0
	return hours, hours * rate, travel


def request_cost(request):
	"""Labour and travel of every job order of a request that was not cancelled."""
	total = 0.0
	for name in frappe.get_all("Inspection Work Order", filters={"inspection_request": request, "docstatus": 1}, pluck="name"):
		_hours, labour, travel = job_cost(name)
		total += labour + travel
	return total


def line_costs(invoice):
	"""Cost of each line of an invoice, in its order: the line's equipment cost plus its share of the jobs' cost."""
	shared = request_cost(invoice.inspection_request) if invoice.get("inspection_request") else 0.0
	net = sum(flt(row.base_net_amount) for row in invoice.items)
	costs = []
	for row in invoice.items:
		equipment = flt(frappe.db.get_value("Item", row.item_code, "equipment_cost")) * flt(row.qty) if row.item_code else 0
		share = shared * flt(row.base_net_amount) / net if net else shared / len(invoice.items)
		costs.append(flt(equipment + share, 2))
	return costs


def set_invoice_cost(invoice):
	"""Keep the cost and profit on a submitted invoice and its lines."""
	costs = line_costs(invoice)
	for row, cost in zip(invoice.items, costs, strict=True):
		row.db_set("inspection_cost", cost, update_modified=False)
	total = flt(sum(costs), 2)
	invoice.db_set({"inspection_cost": total, "inspection_profit": flt(flt(invoice.base_net_total) - total, 2)},
				   update_modified=False)


def backfill():
	"""Work out the cost of submitted invoices that do not have it yet (those raised before costing existed).

	    bench --site <site> execute inspection.costing.backfill
	"""
	names = frappe.get_all("Sales Invoice", filters={"docstatus": 1, "inspection_cost": 0}, pluck="name")
	for name in names:
		set_invoice_cost(frappe.get_doc("Sales Invoice", name))
	return len(names)
