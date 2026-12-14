"""Phase 8: plans and performance. The annual plan is broken down into quarters, months and weeks; an approved
daily activity updates every plan up to the annual one; only the employee's own manager or the General Manager
approves the day; the sales reports match the invoices. Everything rolls back."""

import frappe
from frappe.model.workflow import apply_workflow
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, add_to_date, flt, getdate, today

from inspection.tests import test_phase2
from inspection.tests.test_phase1 import insert, make_user
from inspection.tests.test_phase2 import as_user

GM = "p8-general@example.com"
SALES = "p8-sales@example.com"
HEAD = "p8-head@example.com"  # Technical Manager the staff member reports to
OTHER = "p8-quality@example.com"  # a manager, but not this employee's
STAFF = "p8-staff@example.com"
PLAN = "inspection.inspection.doctype.operational_plan.operational_plan"
YEAR = getdate(today()).year


def act(doc, user, action):
	frappe.set_user(user)
	try:
		return apply_workflow(frappe.get_doc(doc.doctype, doc.name), action)
	finally:
		frappe.set_user("Administrator")


def achieved(plan, code="V01"):
	return frappe.db.get_value("Operational Plan Activity", {"parent": plan, "activity_code": code}, "achieved")


class TestPhase8(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		make_user(GM, "General Manager")
		make_user(SALES, "Sales Manager", "Employee")
		make_user(HEAD, "Technical Manager", "Employee")
		make_user(OTHER, "Quality Manager", "Employee")
		make_user(STAFF, "Employee")
		self.company = frappe.defaults.get_global_default("company")
		self.head = self.employee("P8 Head", HEAD)
		self.staff = self.employee("P8 Staff", STAFF, reports_to=self.head)
		self.employee("P8 Quality", OTHER)
		# its own department, so the tests never clash with the company's real plans on the site
		self.department = frappe.db.get_value("Department", {"department_name": "P8 Operations"}) or insert({
			"doctype": "Department", "department_name": "P8 Operations", "company": self.company}).name
		group = frappe.db.get_value("Item Group", {"is_group": 0}) or "All Item Groups"
		insert({"doctype": "Item", "item_code": "P8-SVC", "item_name": "P8 Crane inspection", "item_group": group,
				"is_stock_item": 0, "stock_uom": "Nos"})
		self.customer = insert({"doctype": "Customer", "customer_name": "P8 Customer", "customer_type": "Company"}).name

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	# ---------------------------------------------------------------- helpers
	def employee(self, name, user, reports_to=None):
		return insert({"doctype": "Employee", "first_name": name, "gender": frappe.get_all("Gender", pluck="name", limit=1)[0],
					   "date_of_birth": "1990-01-01", "date_of_joining": "2020-01-01", "company": self.company,
					   "user_id": user, "reports_to": reports_to}).name

	def annual(self, rows=None):
		doc = as_user(SALES, insert, {"doctype": "Operational Plan", "plan_type": "Annual", "year": YEAR,
									  "company": self.company, "department": self.department, "objectives": "P8 grow periodic inspections",
									  "activities": rows or [
										  {"activity_code": "V01", "activity": "Client visits", "unit": "visits",
										   "responsible": self.staff, "target": 96},
										  {"activity_code": "S01", "activity": "Crane inspection sales",
										   "measure": "Invoiced Amount", "service": "P8-SVC", "target": 120000},
										  {"activity_code": "T01", "activity": "Training sessions", "unit": "sessions",
										   "responsible": self.head, "target": 12}]})
		return self.approve(doc)

	def approve(self, doc):
		act(doc, SALES, "Prepare")
		act(doc, GM, "Approve")
		return frappe.get_doc("Operational Plan", doc.name)

	def covering(self, children, day=None):
		day = getdate(day or today())
		return next(frappe.get_doc("Operational Plan", c) for c in children if
					getdate(frappe.db.get_value("Operational Plan", c, "from_date")) <= day
					<= getdate(frappe.db.get_value("Operational Plan", c, "to_date")))

	def down_to_week(self):
		"""Annual -> the quarter, month and week of today, each approved."""
		plans = [self.annual()]
		for into in (None, None, "Weekly"):
			children = as_user(SALES, frappe.get_attr(f"{PLAN}.break_down"), plans[-1].name, into)
			plans.append(self.approve(self.covering(children)))
		return plans

	def day(self, plan, quantity=3, user=STAFF, **values):
		return as_user(user, insert, {"doctype": "Daily Activity", "activity_date": today(), **values, "entries": [
			{"operational_plan": plan, "activity_code": "V01", "quantity": quantity, "hours": 6},
			{"activity": "P8 Report writing (unplanned)", "hours": 2}]})

	def refused(self, fn, *args, **kwargs):
		frappe.db.savepoint("p8")
		try:
			fn(*args, **kwargs)
		except (frappe.ValidationError, frappe.PermissionError) as e:
			frappe.db.rollback(save_point="p8")
			frappe.set_user("Administrator")
			shown = frappe.message_log[-1] if frappe.message_log else {}
			return str(e) or str(shown.get("message", shown))
		self.fail(f"{fn} was not refused")

	def invoice(self, qty, rate):
		doc = frappe.get_doc({"doctype": "Sales Invoice", "customer": self.customer, "company": self.company,
							  "posting_date": today(), "due_date": today(), "set_posting_time": 1,
							  "items": [{"item_code": "P8-SVC", "qty": qty, "rate": rate}]})
		doc.insert()
		doc.submit()
		return doc

	# ---------------------------------------------------------------- tests
	def test_annual_plan_breaks_down_and_keeps_its_levels(self):
		annual = self.annual()
		quarters = as_user(SALES, frappe.get_attr(f"{PLAN}.break_down"), annual.name)
		self.assertEqual(len(quarters), 4)
		q4 = frappe.get_doc("Operational Plan", quarters[3])
		self.assertEqual((str(q4.from_date), str(q4.to_date)), (f"{YEAR}-10-01", f"{YEAR}-12-31"))
		self.assertEqual(sum(flt(achieved_row.target) for q in quarters for achieved_row in
							 frappe.get_doc("Operational Plan", q).activities if achieved_row.activity_code == "V01"), 96)
		self.assertEqual(as_user(SALES, frappe.get_attr(f"{PLAN}.break_down"), annual.name), [])  # once only
		# a draft quarter cannot be broken down, and a month is not part of a year directly
		self.assertIn("Approve", self.refused(as_user, SALES, frappe.get_attr(f"{PLAN}.break_down"), quarters[0]))
		self.assertIn("part of a Quarterly plan", self.refused(as_user, SALES, insert, {
			"doctype": "Operational Plan", "plan_type": "Monthly", "parent_plan": annual.name, "month": "March",
			"year": YEAR, "company": self.company, "activities": [{"activity_code": "V01", "activity": "x", "target": 1}]}))
		quarter = self.approve(self.covering(quarters))
		self.assertIn("outside", self.refused(as_user, SALES, insert, {
			"doctype": "Operational Plan", "plan_type": "Monthly", "parent_plan": quarter.name,
			"month": "January" if quarter.quarter != "Q1" else "June", "company": self.company, "year": YEAR,
			"activities": [{"activity_code": "V01", "activity": "x", "target": 1}]}))
		self.assertIn("no activity", self.refused(as_user, SALES, insert, {
			"doctype": "Operational Plan", "plan_type": "Monthly", "parent_plan": quarter.name, "company": self.company,
			"month": frappe.get_attr(f"{PLAN}.MONTHS")[getdate(today()).month - 1], "year": YEAR,
			"activities": [{"activity_code": "X99", "activity": "Not in the quarter", "target": 1}]}))
		months = as_user(SALES, frappe.get_attr(f"{PLAN}.break_down"), quarter.name)
		month = self.approve(self.covering(months))
		weeks = as_user(SALES, frappe.get_attr(f"{PLAN}.break_down"), month.name, "Weekly")
		self.assertIn(len(weeks), (4, 5))
		self.assertEqual(str(frappe.db.get_value("Operational Plan", weeks[-1], "to_date")), str(month.to_date))

	def test_approved_day_updates_every_plan_up_to_the_annual_one(self):
		annual, quarter, month, week = self.down_to_week()
		# the staff member reads the plans although another person is responsible for some rows
		codes = as_user(STAFF, frappe.get_attr("inspection.inspection.doctype.daily_activity.daily_activity.plan_activities"),
						week.name)
		self.assertEqual([c.activity_code for c in codes], ["V01", "T01"])
		day = self.day(week.name)
		self.assertEqual(day.approver, HEAD)
		self.assertEqual(day.total_hours, 8)
		act(day, STAFF, "Send for Approval")
		self.assertTrue(frappe.db.exists("Notification Log", {"for_user": HEAD, "document_name": day.name}))
		self.refused(act, day, STAFF, "Approve")  # an employee never approves their own day
		# a manager of another team cannot open the day at all; the manager's own manager is not the approver either
		self.assertIn("not allowed to access", self.refused(act, day, OTHER, "Approve"))
		act(day, HEAD, "Approve")
		self.assertEqual(frappe.db.get_value("Daily Activity", day.name, "approved_by"), HEAD)
		for plan in (week, month, quarter, annual):
			self.assertEqual(achieved(plan.name), 3, plan.plan_type)
		self.assertEqual(frappe.db.get_value("Operational Plan Activity", {"parent": annual.name, "activity_code": "V01"},
											 "progress"), 3.1)  # 3 of 96
		# another day logged straight against the month counts once, in the month and above
		if getdate(add_days(today(), -1)) >= getdate(month.from_date):
			other = self.day(month.name, quantity=2, activity_date=add_days(today(), -1))
			act(other, STAFF, "Send for Approval")
			act(other, GM, "Approve")
			self.assertEqual((achieved(week.name), achieved(month.name), achieved(annual.name)), (3, 5, 5))
			act(other, GM, "Cancel")
		act(day, GM, "Cancel")
		self.assertEqual((achieved(week.name), achieved(annual.name)), (0, 0))

	def test_daily_activity_rules(self):
		annual, _quarter, month, week = self.down_to_week()
		self.assertIn("before it happens", self.refused(self.day, week.name, activity_date=add_days(today(), 1)))
		self.assertIn("does not cover", self.refused(self.day, annual.name, activity_date=f"{YEAR - 1}-12-31"))
		self.assertIn("measured from the invoiced amount", self.refused(as_user, STAFF, insert, {
			"doctype": "Daily Activity", "activity_date": today(),
			"entries": [{"operational_plan": week.name, "activity_code": "S01", "quantity": 1}]}))
		self.assertIn("describe the unplanned work", self.refused(as_user, STAFF, insert, {
			"doctype": "Daily Activity", "activity_date": today(), "entries": [{"hours": 1}]}))
		self.assertIn("not allowed to access", self.refused(as_user, OTHER, insert, {
			"doctype": "Daily Activity", "employee": self.staff, "activity_date": today(),
			"entries": [{"activity": "On someone's behalf"}]}))
		self.day(week.name)
		self.assertIn("already logged", self.refused(self.day, month.name))
		draft = as_user(SALES, insert, {
			"doctype": "Operational Plan", "plan_type": "Annual", "year": YEAR + 1, "company": self.company,
			"department": self.department,
			"activities": [{"activity_code": "V01", "activity": "Client visits", "target": 10}]})
		self.assertIn("not an approved plan", self.refused(as_user, HEAD, insert, {
			"doctype": "Daily Activity", "activity_date": today(),
			"entries": [{"operational_plan": draft.name, "activity_code": "V01"}]}))

	def test_sales_reports_match_the_invoices(self):
		from inspection.inspection.report.inspection_sales_analysis import inspection_sales_analysis as analysis
		from inspection.inspection.report.sales_target_vs_actual import sales_target_vs_actual as target

		annual = self.annual()
		self.invoice(2, 1500)
		self.invoice(1, 2000)
		_c, rows, _m, _chart, _s = target.execute({"operational_plan": annual.name})
		self.assertEqual([(r["activity_code"], r["achieved"]) for r in rows], [("S01", 5000)])
		self.assertEqual(rows[0]["deviation"], 5000 - 120000)
		frappe.get_attr(f"{PLAN}.refresh_all")()
		self.assertEqual(achieved(annual.name, "S01"), 5000)

		filters = {"company": self.company, "from_date": today(), "to_date": today(), "group_by": "Customer"}
		_c, rows, _m, _chart, cards = analysis.execute(filters)
		ours = next(r for r in rows if r.key == self.customer)
		self.assertEqual((ours.invoices, ours.net_amount), (2, 5000))
		self.assertEqual([flt(r.net_amount) for r in rows], sorted((flt(r.net_amount) for r in rows), reverse=True))
		self.assertEqual(cards[0]["value"], sum(flt(r.net_amount) for r in rows))
		self.assertEqual(cards[1]["value"], "Yes")
		_c, rows, _m, _chart, _cards = analysis.execute({**filters, "group_by": "Service", "top": 1})
		self.assertEqual(len(rows), 1)

		from frappe.desk.query_report import run

		result = as_user(GM, run, "Inspection Sales Analysis", filters={"company": self.company})
		self.assertTrue(result["result"])


class TestInspectionCost(IntegrationTestCase):
	"""Cost and profit from what the system already records: the job's times, the inspectors' category rate, the
	site's travel cost and the service's equipment cost. Nobody types a cost on a job."""

	setUp = test_phase2.TestPhase2.setUp
	tearDown = test_phase2.TestPhase2.tearDown
	inspector = test_phase2.TestPhase2.inspector
	ordered_request = test_phase2.TestPhase2.ordered_request
	job = test_phase2.TestPhase2.job

	def test_working_hours_between(self):
		from datetime import time

		from inspection.working_hours import working_hours_between

		calendar = (set(), time(8), time(17))
		self.assertEqual(working_hours_between("2027-01-05 09:00", "2027-01-05 19:30", calendar), 10.5)  # late on site
		self.assertEqual(working_hours_between("2027-01-05 15:00", "2027-01-06 10:00", calendar), 4)  # 2 + 2, no night
		self.assertEqual(working_hours_between("2027-01-05 15:00", "2027-01-07 10:00",
											   ({getdate("2027-01-06")}, time(8), time(17))), 4)  # holiday skipped
		self.assertEqual(working_hours_between("2027-01-05 10:00", "2027-01-05 09:00", calendar), 0)

	def test_job_cost_and_invoice_profit(self):
		from erpnext.selling.doctype.sales_order.sales_order import make_sales_invoice

		from inspection import costing

		frappe.db.set_value("Inspector Category", "Senior", "hourly_cost", 100)
		frappe.db.set_value("Address", self.site, "travel_cost", 300)
		frappe.db.set_value("Item", "P2-SVC", "equipment_cost", 50)
		request = self.ordered_request()
		job = self.job(request)  # planned 4 hours, the lead inspector is Senior
		self.assertEqual(costing.job_cost(job.name), (4, 400, 300))  # visit not closed: the plan is used
		frappe.db.set_value("Inspection Work Order", job.name, {
			"started_on": self.start, "completed_on": add_to_date(self.start, hours=3)})
		self.assertEqual(costing.job_cost(job.name), (3, 300, 300))  # the recorded time
		frappe.db.set_value("Inspection Work Order", job.name, "completed_on", add_to_date(self.start, hours=13))
		self.assertEqual(costing.job_cost(job.name)[0], 4)  # 13 hours for a 4-hour plan: Complete was forgotten

		frappe.db.set_value("Inspection Work Order", job.name, "completed_on", add_to_date(self.start, hours=3))
		invoice = make_sales_invoice(request.sales_order)
		invoice.inspection_request = request.name
		self.assertEqual(costing.line_costs(invoice), [650])  # 3 h x 100 + travel 300 + equipment 50

		# a plain invoice: equipment cost per unit only; kept on the invoice and its line when submitted
		manual = frappe.get_doc({"doctype": "Sales Invoice", "customer": self.customer, "company": self.company,
								 "posting_date": today(), "due_date": today(), "set_posting_time": 1,
								 "items": [{"item_code": "P2-SVC", "qty": 2, "rate": 1500}]}).insert()
		manual.submit()
		manual.reload()
		self.assertEqual((manual.inspection_cost, manual.inspection_profit, manual.items[0].inspection_cost),
						 (100, 2900, 100))
		frappe.db.set_value("Item", "P2-SVC", "equipment_cost", 500)  # a later rate does not rewrite the past
		costing.backfill()
		self.assertEqual(frappe.db.get_value("Sales Invoice", manual.name, "inspection_cost"), 100)

		from inspection.inspection.report.inspection_sales_analysis import inspection_sales_analysis as analysis

		_c, rows, _m, _chart, cards = analysis.execute({"company": self.company, "from_date": today(),
														"to_date": today(), "group_by": "Customer"})
		ours = next(r for r in rows if r.key == self.customer)
		self.assertEqual((ours.cost, ours.profit, ours.margin), (100, 2900, 96.7))
		self.assertEqual([flt(r.profit) for r in rows], sorted((flt(r.profit) for r in rows), reverse=True))
		self.assertIn("Profit", [c["label"] for c in cards])
