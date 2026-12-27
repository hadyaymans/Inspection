"""Inspector Qualification: the trainee's file before authorization (ISO/IEC 17020 clause 6.1).

Orientation training, supervised jobs scored by the supervisor, and the supervisor's recommendation.
Only a submitted record with status Qualified lets an Inspector Authorization be issued (Phase 5).
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, getdate

from inspection.inspection.doctype.inspector_competency.inspector_competency import _covers, clean_types, covers_type

DEFAULT_PASS_SCORE = 76


def pass_score():
	return flt(frappe.db.get_single_value("Inspection Settings", "qualification_pass_score")) or DEFAULT_PASS_SCORE


class InspectorQualification(Document):
	def validate(self):
		for row in self.scope:
			row.inspection_type = clean_types(row.inspection_type, row.idx)
		if self.supervisor == self.employee:
			frappe.throw(_("The supervisor cannot qualify themselves."))
		for row in self.orientation:
			if row.training_event and not attended(self.employee, row.training_event):
				frappe.throw(
					_("Orientation row {0}: {1} is not marked Present in training event {2}.").format(
						row.idx, self.employee_name or self.employee, row.training_event
					)
				)
		scores = [flt(r.score) for r in self.supervised_work]
		for row in self.supervised_work:
			if not 0 <= flt(row.score) <= 100:
				frappe.throw(_("Supervised job row {0}: the score must be between 0 and 100.").format(row.idx))
		self.average_score = flt(sum(scores) / len(scores), 1) if scores else 0
		self.score_band = band(self.average_score) if scores else ""
		if self.docstatus == 0:
			self.status = "Under Training"

	def before_submit(self):
		if self.recommendation == "Qualify":
			if self.average_score < pass_score():
				frappe.throw(
					_("Average score {0}% is below the {1}% needed to qualify. Recommend Extend or Not Qualify.").format(
						self.average_score, pass_score()
					)
				)
			weak = [r.idx for r in self.orientation if r.evaluation == "Unsatisfactory"]
			if weak:
				frappe.throw(_("Orientation rows {0} are Unsatisfactory: the trainee cannot qualify yet.").format(
					", ".join(map(str, weak))))
		self.status = {"Qualify": "Qualified", "Not Qualify": "Not Qualified", "Extend": "Extended"}[self.recommendation]

	def on_submit(self):
		if self.status == "Qualified":
			employee = frappe.get_doc("Employee", self.employee)
			changes = {"is_inspector": 1}
			if not employee.inspector_category or level(self.inspector_category) > level(employee.inspector_category):
				changes["inspector_category"] = self.inspector_category
			frappe.db.set_value("Employee", self.employee, changes)

	def on_cancel(self):
		self.db_set("status", "Under Training")


def band(score):
	return "76-100%" if score >= 76 else "51-75%" if score > 50 else "0-50%"


def level(category):
	return cint(frappe.db.get_value("Inspector Category", category, "level")) if category else 0


def attended(employee, training_event):
	return bool(frappe.db.exists(
		"Training Event Employee", {"parent": training_event, "employee": employee, "attendance": "Present"}
	))


def find_qualification(employee, equipment_type, inspection_method=None, inspection_type=None, category=None):
	"""The submitted Qualified record of the employee covering this scope (empty = any) and category."""
	rows = frappe.db.sql(
		"""select q.name, q.inspector_category, s.inspection_method, s.inspection_type
		from `tabInspector Qualification` q join `tabQualification Scope` s on s.parent = q.name
		where q.docstatus = 1 and q.status = 'Qualified' and q.employee = %s and s.equipment_type = %s
		order by q.start_date desc""",
		(employee, equipment_type),
		as_dict=True,
	)
	for r in rows:
		if (
			_covers(r.inspection_method, inspection_method)
			and covers_type(r.inspection_type, inspection_type)
			and level(r.inspector_category) >= level(category)
		):
			return r.name
	return None


def qualify(employee, equipment_types, category="Senior", supervisor=None, start_date=None):
	"""Create a submitted Qualified record (used by the demo data, the green scenarios and tests)."""
	if isinstance(equipment_types, str):
		equipment_types = [equipment_types]
	if not supervisor:
		supervisor = frappe.db.get_value("Employee", {"name": ("!=", employee), "status": "Active"}, "name")
	doc = frappe.get_doc({
		"doctype": "Inspector Qualification",
		"employee": employee,
		"inspector_category": category,
		"supervisor": supervisor,
		"start_date": getdate(start_date) if start_date else None,
		"scope": [{"equipment_type": e} for e in equipment_types],
		"supervised_work": [{"activity": f"Supervised inspection of {e}", "work_date": start_date or frappe.utils.today(),
							 "score": 85} for e in equipment_types],
		"recommendation": "Qualify",
	})
	doc.flags.ignore_permissions = True
	doc.insert()
	doc.submit()
	return doc
