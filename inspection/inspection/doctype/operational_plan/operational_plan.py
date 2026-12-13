"""Operational Plan (BR-P8): the annual plan, broken down into quarters, months, and half-months or weeks.

Every plan below the annual one is part of an approved plan one level up, covers part of its period and repeats
its activity codes. An activity is measured by approved daily activities (logged against any plan), by the
submitted invoices of the period, or by the certificates issued in it. The progress of a plan's activity is
what was logged against it plus what its child plans achieved for the same code, so approving a daily activity
updates every plan up to the annual one.
"""

import calendar

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, flt, get_first_day, get_last_day, getdate

MONTHS = list(calendar.month_name)[1:]
# plan type -> the type of its parent plan
PARENT_TYPE = {"Quarterly": "Annual", "Monthly": "Quarterly", "Half-Monthly": "Monthly", "Weekly": "Monthly"}
# deepest first, so a refresh of everything reads child plans that are already up to date
LEVELS = ["Weekly", "Half-Monthly", "Monthly", "Quarterly", "Annual"]


def period_of(doc):
	"""(from, to) of a plan from its type and period fields."""
	year = int(doc.year)
	if doc.plan_type == "Annual":
		return getdate(f"{year}-01-01"), getdate(f"{year}-12-31")
	if doc.plan_type == "Quarterly":
		q = int(doc.quarter[1])
		start = getdate(f"{year}-{3 * q - 2:02d}-01")
		return start, get_last_day(add_days(start, 62))
	month = MONTHS.index(doc.month) + 1 if doc.month else None
	if doc.plan_type == "Monthly":
		start = getdate(f"{year}-{month:02d}-01")
		return start, get_last_day(start)
	if doc.plan_type == "Half-Monthly":
		start = getdate(f"{year}-{month:02d}-01")
		if doc.half == "First Half":
			return start, getdate(f"{year}-{month:02d}-15")
		return getdate(f"{year}-{month:02d}-16"), get_last_day(start)
	start = getdate(doc.week_start)
	return start, add_days(start, 6)


class OperationalPlan(Document):
	def before_validate(self):
		self.company = self.company or frappe.defaults.get_user_default("Company") or frappe.db.get_single_value(
			"Global Defaults", "default_company")

	def validate(self):
		self.check_parent()
		self.from_date, self.to_date = period_of(self)
		if self.plan_type == "Weekly" and self.parent_plan:
			self.to_date = min(getdate(self.to_date), getdate(frappe.db.get_value("Operational Plan", self.parent_plan, "to_date")))
		self.title = self.make_title()
		self.check_duplicate()
		self.check_activities()

	def check_parent(self):
		if self.plan_type == "Annual":
			self.parent_plan = None
			return
		if not self.parent_plan:
			frappe.throw(_("A {0} plan is part of an approved {1} plan: choose it in Part Of.").format(
				_(self.plan_type), _(PARENT_TYPE[self.plan_type])))
		parent = frappe.db.get_value("Operational Plan", self.parent_plan,
									 ["plan_type", "docstatus", "year", "from_date", "to_date", "company", "department"], as_dict=True)
		if parent.plan_type != PARENT_TYPE[self.plan_type]:
			frappe.throw(_("A {0} plan is part of a {1} plan, not of a {2} plan.").format(
				_(self.plan_type), _(PARENT_TYPE[self.plan_type]), _(parent.plan_type)))
		if parent.docstatus != 1:
			frappe.throw(_("Plan {0} is not approved yet: break down an approved plan only.").format(self.parent_plan))
		self.year, self.company = parent.year, parent.company
		self.department = self.department or parent.department
		start, end = period_of(self)
		if self.plan_type == "Weekly":
			if not (getdate(parent.from_date) <= getdate(start) <= getdate(parent.to_date)):
				frappe.throw(_("The week must start within {0} ({1} to {2}).").format(
					self.parent_plan, frappe.format(parent.from_date, "Date"), frappe.format(parent.to_date, "Date")))
		elif not (getdate(parent.from_date) <= getdate(start) and getdate(end) <= getdate(parent.to_date)):
			frappe.throw(_("The period {0} to {1} is outside {2} ({3} to {4}).").format(
				frappe.format(start, "Date"), frappe.format(end, "Date"), self.parent_plan,
				frappe.format(parent.from_date, "Date"), frappe.format(parent.to_date, "Date")))

	def make_title(self):
		period = {
			"Annual": str(self.year),
			"Quarterly": f"{self.quarter} {self.year}",
			"Monthly": f"{_(self.month)} {self.year}",
			"Half-Monthly": f"{_(self.half)} {_(self.month)} {self.year}",
			"Weekly": _("Week of {0}").format(frappe.format(self.from_date, "Date")),
		}[self.plan_type]
		department = f" · {self.department}" if self.department else ""
		return f"{_(self.plan_type)} {period}{department}"

	def check_duplicate(self):
		same = frappe.db.get_value("Operational Plan", {
			"name": ("!=", self.name), "docstatus": ("<", 2), "plan_type": self.plan_type, "company": self.company,
			"department": self.department or ("is", "not set"), "from_date": self.from_date,
			"parent_plan": self.parent_plan or ("is", "not set")})
		if same:
			frappe.throw(_("{0} already plans this period: {1}.").format(same, self.title))

	def check_activities(self):
		codes = [row.activity_code.strip() for row in self.activities]
		for row, code in zip(self.activities, codes, strict=True):
			row.activity_code = code
			if codes.count(code) > 1:
				frappe.throw(_("Activity code {0} is used twice.").format(code))
			if flt(row.target) <= 0:
				frappe.throw(_("Row {0}: give {1} a target above zero.").format(row.idx, row.activity))
			if row.measure != "Invoiced Amount":
				row.service = None
		if not self.parent_plan:
			return
		parent = {r.activity_code: r for r in frappe.get_doc("Operational Plan", self.parent_plan).activities}
		for row in self.activities:
			source = parent.get(row.activity_code)
			if not source:
				frappe.throw(_("Row {0}: {1} has no activity {2}. A plan breaks down its parent's activities; add new ones to the annual plan.").format(
					row.idx, self.parent_plan, row.activity_code))
			row.measure, row.service = source.measure, source.service

	def on_submit(self):
		self.warn_over_parent()
		refresh_plan(self.name)

	def on_cancel(self):
		if frappe.db.exists("Operational Plan", {"parent_plan": self.name, "docstatus": 1}):
			frappe.throw(_("Cancel the plans that are part of {0} first.").format(self.name))
		if self.parent_plan:
			refresh_plan(self.parent_plan)

	def warn_over_parent(self):
		"""The child plans' targets should add up to the parent's; more is allowed, but said."""
		if not self.parent_plan:
			return
		parent = {r.activity_code: r for r in frappe.get_doc("Operational Plan", self.parent_plan).activities}
		for row in self.activities:
			planned = frappe.db.sql(
				"""select coalesce(sum(a.target), 0) from `tabOperational Plan Activity` a
				join `tabOperational Plan` p on p.name = a.parent
				where p.parent_plan = %s and p.plan_type = %s and p.docstatus = 1 and a.activity_code = %s""",
				(self.parent_plan, self.plan_type, row.activity_code))[0][0] + flt(row.target)
			if planned > flt(parent[row.activity_code].target) + 0.001:
				frappe.msgprint(_("{0}: the {1} plans of {2} now target {3}, more than its {4}.").format(
					row.activity_code, _(self.plan_type), self.parent_plan, flt(planned, 2), parent[row.activity_code].target),
					indicator="orange", alert=True)


# ---------------------------------------------------------------- progress
def achieved(plan, row):
	"""What one activity of a plan has achieved so far."""
	if row.measure == "Invoiced Amount":
		item = "and i.item_code = %(service)s" if row.service else ""
		return flt(frappe.db.sql(
			f"""select coalesce(sum(i.base_net_amount), 0) from `tabSales Invoice Item` i
			join `tabSales Invoice` s on s.name = i.parent
			where s.docstatus = 1 and s.company = %(company)s and s.posting_date between %(from)s and %(to)s {item}""",
			{"company": plan.company, "from": plan.from_date, "to": plan.to_date, "service": row.service})[0][0])
	if row.measure == "Certificates Issued":
		return frappe.db.count("Inspection Certificate", {
			"docstatus": 1, "document_type": "Certificate", "issue_date": ("between", (plan.from_date, plan.to_date))})
	logged = frappe.db.sql(
		"""select coalesce(sum(e.quantity), 0) from `tabDaily Activity Entry` e
		join `tabDaily Activity` d on d.name = e.parent
		where d.docstatus = 1 and e.operational_plan = %s and e.activity_code = %s and e.status != 'Not Done'""",
		(plan.name, row.activity_code))[0][0]
	children = frappe.db.sql(
		"""select coalesce(sum(a.achieved), 0) from `tabOperational Plan Activity` a
		join `tabOperational Plan` p on p.name = a.parent
		where p.parent_plan = %s and p.docstatus = 1 and a.activity_code = %s""",
		(plan.name, row.activity_code))[0][0]
	return flt(logged) + flt(children)


def progress_of(row_achieved, target):
	return flt(100 * flt(row_achieved) / flt(target), 1) if flt(target) else 0


def refresh_plan(name, up=True):
	"""Recompute a plan's activities, then the plans above it."""
	plan = frappe.get_doc("Operational Plan", name)
	if plan.docstatus == 1:
		percents = []
		for row in plan.activities:
			value = achieved(plan, row)
			percent = progress_of(value, row.target)
			frappe.db.set_value("Operational Plan Activity", row.name, {"achieved": value, "progress": percent},
								update_modified=False)
			percents.append(min(percent, 100))
		plan.db_set("progress", flt(sum(percents) / len(percents), 1) if percents else 0, update_modified=False)
	if up and plan.parent_plan:
		refresh_plan(plan.parent_plan)


def refresh_all():
	"""Daily: invoices and certificates change without touching the plans, so the open plans are recomputed."""
	start = getdate(f"{getdate().year - 1}-01-01")
	for level in LEVELS:
		for name in frappe.get_all("Operational Plan", filters={"docstatus": 1, "plan_type": level, "to_date": (">=", start)},
								   pluck="name"):
			refresh_plan(name, up=False)


@frappe.whitelist()
def refresh(plan):
	frappe.get_doc("Operational Plan", plan).check_permission("read")
	refresh_plan(plan)
	return frappe.db.get_value("Operational Plan", plan, "progress")


# ---------------------------------------------------------------- break down
def child_periods(plan, into):
	"""The period fields of each plan one level below."""
	if plan.plan_type == "Annual":
		return [{"plan_type": "Quarterly", "quarter": f"Q{q}"} for q in range(1, 5)]
	if plan.plan_type == "Quarterly":
		first = int(plan.quarter[1]) * 3 - 3
		return [{"plan_type": "Monthly", "month": MONTHS[first + m]} for m in range(3)]
	if plan.plan_type == "Monthly":
		if into == "Weekly":
			last = getdate(plan.to_date).day
			return [{"plan_type": "Weekly", "month": plan.month,
					 "week_start": add_days(get_first_day(plan.from_date), day - 1)} for day in range(1, last + 1, 7)]
		return [{"plan_type": "Half-Monthly", "month": plan.month, "half": h} for h in ("First Half", "Second Half")]
	frappe.throw(_("A {0} plan is not broken down further.").format(_(plan.plan_type)))


@frappe.whitelist()
def break_down(plan, into=None):
	"""Draft the plans one level below, with each activity's target shared equally between them."""
	doc = frappe.get_doc("Operational Plan", plan)
	doc.check_permission("read")
	if doc.docstatus != 1:
		frappe.throw(_("Approve {0} before breaking it down.").format(plan))
	periods = child_periods(doc, into)
	made = []
	for n, period in enumerate(periods):
		child = frappe.get_doc({"doctype": "Operational Plan", "parent_plan": doc.name, "year": doc.year,
								"company": doc.company, "department": doc.department, **period})
		child.from_date, _to = period_of(child)
		if frappe.db.exists("Operational Plan", {"parent_plan": doc.name, "docstatus": ("<", 2),
												 "plan_type": child.plan_type, "from_date": child.from_date}):
			continue
		for row in doc.activities:
			share = flt(flt(row.target) / len(periods), 2)
			last = n == len(periods) - 1
			child.append("activities", {
				"activity_code": row.activity_code, "activity": row.activity, "objective": row.objective,
				"responsible": row.responsible, "measure": row.measure, "service": row.service, "unit": row.unit,
				"target": flt(flt(row.target) - share * (len(periods) - 1), 2) if last else share,
				"budget": flt(flt(row.budget) / len(periods), 2) if row.budget else None,
			})
		child.insert()
		made.append(child.name)
	return made
