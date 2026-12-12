"""Annual training plan: what is planned, approved by HR/GM on submit, followed by the Training Events."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class TrainingPlan(Document):
	def validate(self):
		filters = {"year": self.year, "docstatus": ("<", 2)}  # named TPL-{year}: one plan a year
		if not self.is_new():
			filters["name"] = ("!=", self.name)
		if frappe.db.exists("Training Plan", filters):
			frappe.throw(_("There is already a training plan for {0}.").format(self.year))
		self.total_cost = sum(flt(r.estimated_cost) for r in self.items)
		self.refresh_progress()

	def refresh_progress(self):
		"""Match each planned line to a Training Event of the same program in the plan's year."""
		for row in self.items:
			event = frappe.db.sql(
				"""select name, event_status from `tabTraining Event`
				where training_program = %s and year(start_time) = %s and docstatus < 2 and event_status != 'Cancelled'
				order by field(event_status, 'Completed', 'Scheduled'), start_time limit 1""",
				(row.training_program, self.year),
				as_dict=True,
			)
			row.training_event = event[0].name if event else None
			row.status = ("Done" if event[0].event_status == "Completed" else "Scheduled") if event else "Planned"
		done = sum(1 for r in self.items if r.status == "Done")
		self.progress = flt(100.0 * done / len(self.items), 1) if self.items else 0


def refresh_plans(year):
	"""Called when a Training Event changes: update the year's submitted plan lines."""
	for name in frappe.get_all("Training Plan", {"year": year, "docstatus": 1}, pluck="name"):
		plan = frappe.get_doc("Training Plan", name)
		plan.refresh_progress()
		for row in plan.items:
			row.db_update()
		plan.db_set("progress", plan.progress)
