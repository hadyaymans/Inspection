"""Phase 8 green scenario: plans and performance. The year's plan is approved and broken down into the quarter,
month and week; an inspector's approved day moves every plan up to the annual one; only their own manager or the
General Manager approves it; the General Manager reads planned against achieved and writes why it differs; an
invoice moves the sales target, and the sales reports agree with the invoices; accounts post as usual.
"""

import frappe
from frappe.model.workflow import apply_workflow
from frappe.utils import flt, getdate, today

from inspection.doc_builder.stories import STORIES, STORIES_AR

TITLE = "Phase 8: Plans, performance and sales reports"
TITLE_AR = "المرحلة 8: الخطط والأداء وتقارير المبيعات"
DOC_CODE = "QF-GS-8"
FILE_NAME = "GS-P8-Plans-Finance.pdf"
SCOPE = ("BR-P8: annual plan broken down into quarterly, monthly, half-monthly and weekly plans; daily activity "
		 "logged by each employee and approved by their manager, which updates the progress of every plan up to the "
		 "annual one; plan performance (planned against achieved, deviation and its reason); sales target against "
		 "invoiced, sales, inspection cost and profit by service and by customer that match the invoices; accounts and payroll in ERPNext and "
		 "HRMS as they are. E-invoicing (ZATCA) is out of scope by decision.")

GM, SALES, HEAD, OTHER, STAFF, ACCOUNTS = (
	"gs8-general@example.com", "gs8-sales@example.com", "gs8-technical@example.com", "gs8-quality@example.com",
	"gs8-inspector@example.com", "gs8-accounts@example.com")
ROLES = {GM: ("General Manager",), SALES: ("Sales Manager", "Employee"), HEAD: ("Technical Manager", "Employee"),
		 OTHER: ("Quality Manager", "Employee"), STAFF: ("Inspector", "Employee"), ACCOUNTS: ("Accounts User",)}
USERS = {"General Manager": GM, "Sales Manager": SALES, "Technical Manager": HEAD, "Quality Manager": OTHER,
		 "Inspector": STAFF, "Accounts": ACCOUNTS}
PLAN = "inspection.inspection.doctype.operational_plan.operational_plan"


def run():
	from inspection.inspection.report.inspection_sales_analysis import inspection_sales_analysis as analysis
	from inspection.inspection.report.plan_performance import plan_performance
	from inspection.inspection.report.sales_target_vs_actual import sales_target_vs_actual

	frappe.set_user("Administrator")
	for email, roles in ROLES.items():
		if not frappe.db.exists("User", email):
			frappe.get_doc({"doctype": "User", "email": email, "first_name": "GS " + email.split("@")[0][4:].title(),
							"send_welcome_email": 0}).insert(ignore_permissions=True)
		frappe.get_doc("User", email).add_roles(*roles)
	company = frappe.defaults.get_global_default("company")
	gender = frappe.get_all("Gender", pluck="name", limit=1)[0]
	year = getdate(today()).year
	ctx = frappe._dict()
	steps = []
	stories = iter(zip(STORIES["8"], STORIES_AR["8"], strict=True))

	def step(role, action, expected, check):
		story, story_ar = next(stories)
		try:
			actual, passed = check()
		except Exception as e:
			actual, passed = f"Refused: {frappe.utils.strip_html(str(e))}", False
		frappe.set_user("Administrator")
		steps.append({"role": role, "action": action, "story": story, "story_ar": story_ar,
					  "expected": expected, "actual": actual, "passed": passed})

	def as_user(user, fn, *args, **kwargs):
		frappe.set_user(user)
		try:
			return fn(*args, **kwargs)
		finally:
			frappe.set_user("Administrator")

	def refused(user, fn, *args):
		frappe.db.savepoint("gs8")
		try:
			as_user(user, fn, *args)
		except (frappe.ValidationError, frappe.PermissionError) as e:
			frappe.db.rollback(save_point="gs8")
			shown = frappe.message_log[-1] if frappe.message_log else {}
			return frappe.utils.strip_html(str(e) or str(shown.get("message", shown))) or type(e).__name__
		return None

	def act(user, doc, action):
		return as_user(user, apply_workflow, frappe.get_doc(doc.doctype, doc.name), action)

	def approve(name):
		doc = frappe.get_doc("Operational Plan", name)
		act(SALES, doc, "Prepare")
		act(GM, doc, "Approve")
		return frappe.get_doc("Operational Plan", name)

	def employee(name, user, reports_to=None):
		return frappe.db.get_value("Employee", {"user_id": user}) or frappe.get_doc({
			"doctype": "Employee", "first_name": name, "gender": gender, "date_of_birth": "1990-01-01",
			"date_of_joining": "2020-01-01", "company": company, "user_id": user,
			"reports_to": reports_to}).insert(ignore_permissions=True).name

	def covering(names):
		day = getdate(today())
		return next(n for n in names if getdate(frappe.db.get_value("Operational Plan", n, "from_date")) <= day
					<= getdate(frappe.db.get_value("Operational Plan", n, "to_date")))

	def achieved(plan, code="V01"):
		return flt(frappe.db.get_value("Operational Plan Activity", {"parent": plan, "activity_code": code}, "achieved"))

	def break_down(plan, into=None):
		return as_user(SALES, frappe.get_attr(f"{PLAN}.break_down"), plan, into)

	# its own department, so the scenario never clashes with the company's real annual plan
	ctx.department = frappe.db.get_value("Department", {"department_name": "GS8 Operations"}) or frappe.get_doc({
		"doctype": "Department", "department_name": "GS8 Operations", "company": company}).insert(
		ignore_permissions=True).name
	ctx.head = employee("GS8 Khaled Fouad", HEAD)
	ctx.staff = employee("GS8 Yasser Ali", STAFF, ctx.head)
	employee("GS8 Mona Salem", OTHER)
	employee("GS8 Sara Nour", SALES)
	group = frappe.db.get_value("Item Group", {"is_group": 0}) or "All Item Groups"
	if not frappe.db.exists("Item", "GS8-SVC"):
		frappe.get_doc({"doctype": "Item", "item_code": "GS8-SVC", "item_name": "GS8 Overhead crane inspection",
						"item_group": group, "is_stock_item": 0, "stock_uom": "Nos"}).insert(ignore_permissions=True)
	ctx.customer = frappe.db.get_value("Customer", {"customer_name": "GS8 Delta Cement"}) or frappe.get_doc({
		"doctype": "Customer", "customer_name": "GS8 Delta Cement", "customer_type": "Company"}).insert(
		ignore_permissions=True).name

	# ------------------------------------------------------------------ 1. the year's plan
	def annual():
		doc = as_user(SALES, frappe.get_doc({
			"doctype": "Operational Plan", "plan_type": "Annual", "year": year, "company": company,
			"department": ctx.department, "objectives": "Grow periodic crane inspections and keep every client visited.",
			"activities": [
				{"activity_code": "V01", "activity": "Client site visits", "unit": "visits", "responsible": ctx.staff,
				 "target": 96},
				{"activity_code": "S01", "activity": "Overhead crane inspection sales", "measure": "Invoiced Amount",
				 "service": "GS8-SVC", "unit": "SAR", "target": 240000},
				{"activity_code": "C01", "activity": "Certificates issued", "measure": "Certificates Issued",
				 "unit": "certificates", "target": 600}]}).insert)
		ctx.annual = approve(doc.name)
		return (f"{ctx.annual.name} «{ctx.annual.title}» is {ctx.annual.workflow_state} with "
				f"{len(ctx.annual.activities)} activities: visits (daily logs), sales (invoices), certificates"), (
			ctx.annual.docstatus == 1 and ctx.annual.from_date == getdate(f"{year}-01-01"))

	step("Sales Manager, General Manager", "Plans and Performance › Operational Plan › + Add (Annual) › Prepare › Approve",
		 "Annual plan approved with a target for each activity", annual)

	# ------------------------------------------------------------------ 2. quarters
	def quarters():
		made = break_down(ctx.annual.name)
		ctx.quarter = approve(covering(made))
		again = break_down(ctx.annual.name)
		targets = sum(flt(frappe.db.get_value("Operational Plan Activity", {"parent": q, "activity_code": "V01"}, "target"))
					  for q in made)
		return (f"{len(made)} quarters drafted, visit targets add up to {targets:g}; {ctx.quarter.title} approved; "
				f"breaking down again makes {len(again)} more"), len(made) == 4 and targets == 96 and not again

	step("Sales Manager", "Operational Plan › Break Down › Quarters; open this quarter › Prepare › Approve",
		 "Four quarters with the annual targets shared out, made once", quarters)

	# ------------------------------------------------------------------ 3. months, and a stray activity refused
	def months():
		made = break_down(ctx.quarter.name)
		ctx.month = approve(covering(made))
		from inspection.inspection.doctype.operational_plan.operational_plan import MONTHS

		error = refused(SALES, frappe.get_doc({
			"doctype": "Operational Plan", "plan_type": "Half-Monthly", "parent_plan": ctx.month.name,
			"month": MONTHS[getdate(today()).month - 1], "half": "First Half", "year": year, "company": company,
			"department": ctx.department,
			"activities": [{"activity_code": "X01", "activity": "Trade fair", "target": 1}]}).insert)
		return (f"{len(made)} months; {ctx.month.title} approved. An activity the month does not have: "
				f"{error or 'accepted'}"), len(made) == 3 and bool(error)

	step("Sales Manager", "Quarter › Break Down › Months › Prepare › Approve",
		 "Three months; a plan cannot add an activity its parent lacks", months)

	# ------------------------------------------------------------------ 4. weeks
	def weeks():
		made = break_down(ctx.month.name, "Weekly")
		ctx.week = approve(covering(made))
		return f"{len(made)} weeks; this week is {ctx.week.title} ({ctx.week.name})", len(made) in (4, 5)

	step("Sales Manager", "Month › Break Down › Weeks › Prepare › Approve", "The month's weeks, this one approved", weeks)

	# ------------------------------------------------------------------ 5. the day is logged
	def log_day():
		ctx.day = as_user(STAFF, frappe.get_doc({
			"doctype": "Daily Activity", "activity_date": today(), "entries": [
				{"operational_plan": ctx.week.name, "activity_code": "V01", "quantity": 3, "hours": 6,
				 "notes": "Three plants on the east road"},
				{"activity": "Writing up yesterday's findings (unplanned)", "hours": 2}]}).insert)
		act(STAFF, ctx.day, "Send for Approval")
		told = frappe.db.exists("Notification Log", {"for_user": HEAD, "document_name": ctx.day.name})
		return (f"{ctx.day.name}: 3 visits against {ctx.week.name} and 1 unplanned task, {ctx.day.total_hours:g} hours; "
				f"approver {ctx.day.approver}, notified: {bool(told)}"), ctx.day.approver == HEAD and bool(told)

	step("Inspector", "Plans and Performance › Daily Activity › + Add › Send for Approval",
		 "Day logged against the week; the manager is notified", log_day)

	# ------------------------------------------------------------------ 6. approval moves every plan
	def approve_day():
		wrong = refused(OTHER, apply_workflow, frappe.get_doc("Daily Activity", ctx.day.name), "Approve")
		act(HEAD, ctx.day, "Approve")
		levels = [(p.plan_type, achieved(p.name)) for p in (ctx.week, ctx.month, ctx.quarter, ctx.annual)]
		progress = frappe.db.get_value("Operational Plan", ctx.annual.name, "progress")
		return (f"Another manager: {wrong or 'accepted'}. Approved by the inspector's manager: "
				f"{', '.join(f'{t} {v:g}' for t, v in levels)}; annual plan progress {progress}%"), (
			bool(wrong) and all(v == 3 for _t, v in levels))

	step("Technical Manager", "My notifications › Daily Activity › Approve",
		 "Only the employee's manager approves; the 3 visits count in the week, month, quarter and year", approve_day)

	# ------------------------------------------------------------------ 7. performance and the reason for a deviation
	def performance():
		doc = frappe.get_doc("Operational Plan", ctx.week.name)
		row = next(r for r in doc.activities if r.activity_code == "V01")
		row.deviation_reason = "Three plants on the east road were visited in one trip."
		as_user(SALES, doc.save)
		_c, rows, _m, _chart, cards = plan_performance.execute({"operational_plan": ctx.week.name})
		visits = next(r for r in rows if r["activity_code"] == "V01")
		return (f"Week, visits: target {visits['target']:g}, achieved {visits['achieved']:g}, deviation "
				f"{visits['deviation']:g}, reason «{visits['deviation_reason']}»; {cards[2]['value']} activities behind"), (
			visits["achieved"] == 3 and visits["deviation"] == visits["achieved"] - visits["target"]
			and bool(visits["deviation_reason"]))

	step("General Manager, Sales Manager", "Plans and Performance › Plan Performance; plan › Reason for Deviation",
		 "Planned against achieved with the deviation and its reason", performance)

	# ------------------------------------------------------------------ 8. an invoice moves the sales target
	def invoice():
		inv = frappe.get_doc({"doctype": "Sales Invoice", "customer": ctx.customer, "company": company,
							  "posting_date": today(), "due_date": today(), "set_posting_time": 1,
							  "items": [{"item_code": "GS8-SVC", "qty": 4, "rate": 2500}]})
		as_user(ACCOUNTS, inv.insert)
		as_user(ACCOUNTS, inv.submit)
		ctx.invoice = inv
		_c, rows, _m, _chart, _cards = sales_target_vs_actual.execute({"operational_plan": ctx.annual.name})
		sales = next(r for r in rows if r["activity_code"] == "S01")
		return (f"{inv.name} for {inv.base_net_total:g} {inv.currency}; Sales Target vs Actual: target {sales['target']:g}, "
				f"invoiced {sales['achieved']:g} ({sales['progress']}%)"), sales["achieved"] == inv.base_net_total

	step("Accounts, Sales Manager", "Sales Invoice › Submit; Plans and Performance › Sales Target vs Actual",
		 "The invoiced amount of the service counts against its target", invoice)

	# ------------------------------------------------------------------ 9. sales analysis matches the invoices
	def analysis_matches():
		filters = {"company": company, "from_date": today(), "to_date": today()}
		_c, by_service, _m, _chart, cards = analysis.execute({**filters, "group_by": "Service"})
		_c, by_customer, _m, _chart, _cards = analysis.execute({**filters, "group_by": "Customer", "top": 5})
		ours = next(r for r in by_customer if r.key == ctx.customer)
		return (f"Top service {by_service[0].key} {flt(by_service[0].net_amount):g}; {ours.key} "
				f"{flt(ours.net_amount):g} ({ours.share}%); total {cards[0]['value']:g}; matches the invoices: "
				f"{cards[1]['value']}"), cards[1]["value"] == "Yes" and flt(ours.net_amount) == ctx.invoice.base_net_total

	step("General Manager", "Plans and Performance › Inspection Sales Analysis › Group By Service / Customer",
		 "Largest services and customers first; the total matches the invoices", analysis_matches)

	# ------------------------------------------------------------------ 10. accounts as they are
	def ledger():
		gl = frappe.get_all("GL Entry", filters={"voucher_no": ctx.invoice.name, "is_cancelled": 0},
							fields=["account", "debit", "credit"])
		debit, credit = sum(flt(g.debit) for g in gl), sum(flt(g.credit) for g in gl)
		return (f"{len(gl)} ledger entries for {ctx.invoice.name}: debit {debit:g} = credit {credit:g} "
				f"({', '.join(sorted({g.account for g in gl}))}); payroll screens: "
				f"{all(frappe.db.exists('DocType', d) for d in ('Salary Structure', 'Payroll Entry', 'Salary Slip'))}"), (
			bool(gl) and abs(debit - credit) < 0.01)

	step("Accounts", "Accounts and Payroll › General Ledger; Salary Structure, Payroll Entry",
		 "The invoice posts balanced entries; payroll runs in HRMS as it is", ledger)

	# ------------------------------------------------------------------ 11. cost and profit, nothing typed on the job
	def profit():
		from inspection import costing

		frappe.db.set_value("Inspector Category", "Senior", "hourly_cost", 90)
		frappe.db.set_value("Item", "GS8-SVC", "equipment_cost", 120)
		inv = frappe.get_doc({"doctype": "Sales Invoice", "customer": ctx.customer, "company": company,
							  "posting_date": today(), "due_date": today(), "set_posting_time": 1,
							  "items": [{"item_code": "GS8-SVC", "qty": 2, "rate": 2500}]})
		as_user(ACCOUNTS, inv.insert)
		as_user(ACCOUNTS, inv.submit)
		inv.reload()
		_c, rows, _m, _chart, cards = analysis.execute({"company": company, "from_date": today(), "to_date": today(),
														"group_by": "Service"})
		svc = next(r for r in rows if r.key == "GS8-SVC")
		margin = next(c["value"] for c in cards if c["label"] == "Margin")
		return (f"{inv.name}: net {inv.base_net_total:g}, inspection cost {inv.inspection_cost:g} (2 x equipment 120), "
				f"profit {inv.inspection_profit:g}; GS8-SVC this day: sales {flt(svc.net_amount):g}, cost {flt(svc.cost):g}, "
				f"profit {flt(svc.profit):g} ({svc.margin}%); overall margin {margin}%; Senior hour costs 90, used for "
				f"job orders from their recorded times"), (
			inv.inspection_cost == 240 and inv.inspection_profit == 4760
			and flt(svc.profit) == flt(svc.net_amount) - flt(svc.cost))

	step("Accounts, General Manager", "Inspector Category › Hourly Cost; Item › Equipment Cost; Sales Invoice › Submit; "
		 "Inspection Sales Analysis › Order By Profit",
		 "Each invoice keeps its inspection cost and profit; the services are ranked by profit", profit)

	frappe.set_user("Administrator")
	return steps, []
