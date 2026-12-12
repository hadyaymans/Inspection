"""Initial or annual supplier evaluation. Weighted score out of 100:
80-100 Approved, 65 to under 80 Conditional (approved and watched), under 65 Not Approved.
Submitting it sets the supplier's approval status; purchase orders follow that status."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, flt

DEFAULT_CRITERIA = (
	("Quality of products or services", 30),
	("On-time delivery", 25),
	("Technical capability and accreditation", 20),
	("Price", 15),
	("Response and communication", 10),
)


def grade_for(score):
	score = flt(score, 1)
	if score >= 80:
		return "Approved"
	if score >= 65:
		return "Conditional"
	return "Not Approved"


class SupplierEvaluation(Document):
	def validate(self):
		weights = sum(flt(row.weight) for row in self.criteria)
		if abs(weights - 100) > 0.01:
			frappe.throw(_("The criteria weights must add up to 100 (now {0}).").format(flt(weights, 2)))
		for row in self.criteria:
			if not 0 <= flt(row.score) <= 100:
				frappe.throw(_("Row {0}: score must be between 0 and 100.").format(row.idx))
		self.total_score = flt(sum(flt(r.weight) * flt(r.score) for r in self.criteria) / 100, 1)
		self.grade = grade_for(self.total_score)
		self.next_evaluation_date = add_months(self.evaluation_date, 12)

	def on_submit(self):
		frappe.db.set_value(
			"Supplier",
			self.supplier,
			{
				"approval_status": self.grade,
				"last_evaluation": self.name,
				"last_score": self.total_score,
				"next_evaluation_date": self.next_evaluation_date,
			},
		)

	def on_cancel(self):
		previous = frappe.get_all(
			"Supplier Evaluation",
			filters={"supplier": self.supplier, "docstatus": 1, "name": ("!=", self.name)},
			fields=["name", "grade", "total_score", "next_evaluation_date"],
			order_by="evaluation_date desc, creation desc",
			limit=1,
		)
		p = previous[0] if previous else frappe._dict(grade="Pending")
		frappe.db.set_value(
			"Supplier",
			self.supplier,
			{"approval_status": p.grade, "last_evaluation": p.get("name"), "last_score": p.get("total_score"),
			 "next_evaluation_date": p.get("next_evaluation_date")},
		)
