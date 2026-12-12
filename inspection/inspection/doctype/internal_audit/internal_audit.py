"""Internal Audit (ISO/IEC 17020 8.6): the checklist, the evidence seen and the findings. The auditor may not audit
their own department or themselves. Submitting the audit raises one nonconformity report per nonconformity found
and marks the plan row done."""

import frappe
from frappe import _
from frappe.model.document import Document

from inspection.inspection.doctype.internal_audit_plan.internal_audit_plan import check_independence


class InternalAudit(Document):
	def validate(self):
		check_independence(self.auditor, self.department, self.auditee)
		results = [r.result for r in self.checklist]
		self.nonconformities = results.count("Nonconformity")
		self.observations = results.count("Observation")
		self.conforming = results.count("Conforming")

	def before_submit(self):
		missing = [str(r.idx) for r in self.checklist if not r.result]
		if missing:
			frappe.throw(_("Give a result for every checklist row (rows {0}).").format(", ".join(missing)))
		if not self.conclusion:
			frappe.throw(_("Write the conclusion of the audit before submitting it."))

	def on_submit(self):
		raised_by = frappe.db.get_value("Employee", self.auditor, "name")
		for row in self.checklist:
			if row.result != "Nonconformity" or row.nonconformity:
				continue
			ncr = frappe.get_doc({
				"doctype": "Nonconformity Report",
				"title": _("Internal audit {0}: {1}").format(self.name, (row.finding or row.question)[:80]),
				"source": "Internal Audit",
				"reference": self.name,
				"raised_by": raised_by,
				"department": self.department,
				"iso_clause": row.iso_clause,
				"severity": "Minor",
				"description": row.finding,
			}).insert(ignore_permissions=True)
			row.db_set("nonconformity", ncr.name)
		self.update_plan("Done", self.name)

	def on_cancel(self):
		self.update_plan("Notified", None)

	def update_plan(self, status, audit):
		if not (self.audit_plan and self.plan_item):
			return
		frappe.db.set_value("Internal Audit Plan Item", self.plan_item, {"status": status, "internal_audit": audit})
		plan = frappe.get_doc("Internal Audit Plan", self.audit_plan)
		done = [r for r in plan.items if r.status == "Done"]
		plan.db_set("completed", round(100 * len(done) / len(plan.items), 1))

	@frappe.whitelist()
	def get_clauses(self, clauses=None):
		"""Fill the checklist with the standard's clauses (all of them, or those listed like '7.1, 8.3')."""
		wanted = [c.strip() for c in (clauses or "").replace(";", ",").split(",") if c.strip()]
		rows = frappe.get_all(
			"ISO Clause", filters={"standard": self.iso_standard}, fields=["name", "clause_no", "title"],
			order_by="clause_no",
		)
		have = {r.iso_clause for r in self.checklist}
		for r in rows:
			sub = "." in r.clause_no
			if (wanted and not any(r.clause_no == w or r.clause_no.startswith(w + ".") for w in wanted)) or (not wanted and not sub):
				continue
			if r.name not in have:
				self.append("checklist", {"iso_clause": r.name, "question": _("{0} {1}: is it met?").format(r.clause_no, r.title)})
