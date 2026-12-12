"""Risk and opportunity register (ISO/IEC 17020 4.1.3 for impartiality, 8.5.2 m). Likelihood x impact on a 3x3
matrix gives the score: 1-2 Low, 3-4 Medium, 6-9 High. A high risk needs an owner, a due date and a treatment plan,
and may not simply be accepted. An indicator is read every quarter, and the owner is reminded when a quarter
passes without a reading."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, getdate, today

from inspection.inspection.doctype.corrective_action.corrective_action import notify_role

RISK_TREATMENTS = ("Accept", "Reduce", "Avoid", "Transfer")
OPPORTUNITY_TREATMENTS = ("Accept", "Exploit", "Enhance", "Share")


def level(score):
	return "High" if score >= 6 else "Medium" if score >= 3 else "Low"


def quarter_of(date):
	date = getdate(date)
	return date.year, f"Q{(date.month - 1) // 3 + 1}"


class Risk(Document):
	def validate(self):
		self.score = cint(self.likelihood) * cint(self.impact)
		self.level = level(self.score)
		self.residual_score = (cint(self.residual_likelihood) * cint(self.residual_impact)) or None
		allowed = OPPORTUNITY_TREATMENTS if self.register_type == "Opportunity" else RISK_TREATMENTS
		if self.treatment and self.treatment not in allowed:
			frappe.throw(_("A {0} is treated by: {1}.").format(_(self.register_type).lower(), ", ".join(map(_, allowed))))
		if self.level == "High" and self.register_type == "Risk" and self.status != "Closed":
			missing = [_(label) for field, label in (("risk_owner", "Owner"), ("due_date", "Due Date"),
													 ("treatment_plan", "Treatment Plan")) if not self.get(field)]
			if missing:
				frappe.throw(_("A high risk needs: {0}.").format(", ".join(missing)))
			if self.treatment == "Accept":
				frappe.throw(_("A high risk cannot simply be accepted: reduce, avoid or transfer it."))
		self.check_readings()

	def check_readings(self):
		seen = set()
		now = quarter_of(today())
		for r in self.readings:
			key = (cint(r.year), r.quarter)
			if key in seen:
				frappe.throw(_("{0} {1} is recorded twice.").format(r.quarter, r.year))
			if key > (now[0], now[1]):
				frappe.throw(_("{0} {1} has not started yet.").format(r.quarter, r.year))
			seen.add(key)
			if self.target is not None and self.indicator:
				good = flt(r.value) <= flt(self.target) if self.indicator_direction == "Lower" else flt(r.value) >= flt(self.target)
				r.met = "Met" if good else "Not Met"
		if self.readings:
			last = max(self.readings, key=lambda r: (cint(r.year), r.quarter))
			self.last_reading = f"{last.quarter} {last.year}: {flt(last.value):g} ({_(last.met or '')})".replace(" ()", "")


def previous_quarter(on_date=None):
	year, q = quarter_of(on_date or today())
	n = int(q[1]) - 1
	return (year - 1, "Q4") if n == 0 else (year, f"Q{n}")


def indicator_reminders():
	"""Daily: an open risk with an indicator but no reading for the quarter that just ended."""
	year, quarter = previous_quarter()
	for r in frappe.get_all("Risk", filters={"status": ("!=", "Closed"), "indicator": ("is", "set")},
							fields=["name", "title", "risk_owner"]):
		if frappe.db.exists("Risk Indicator Reading", {"parent": r.name, "year": year, "quarter": quarter}):
			continue
		user = frappe.db.get_value("Employee", r.risk_owner, "user_id") if r.risk_owner else None
		notify_role("Quality Manager", _("Record the {0} {1} indicator of {2} ({3})").format(quarter, year, r.name, r.title),
					"Risk", r.name, extra_users=[user])
