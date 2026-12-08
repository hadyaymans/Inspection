"""Clause of an ISO standard, linked from documents, audits, NCRs and risks."""

import frappe
from frappe import _
from frappe.model.document import Document


class ISOClause(Document):
	def validate(self):
		if self.parent_clause and frappe.db.get_value("ISO Clause", self.parent_clause, "standard") != self.standard:
			frappe.throw(_("The parent clause must belong to the same standard."))
