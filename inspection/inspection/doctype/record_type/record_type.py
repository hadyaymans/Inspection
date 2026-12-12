"""Record Type: one line of the records register (ISO/IEC 17020 8.4). The defaults are seeded at install and
the Quality Manager edits them afterwards."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint


class RecordType(Document):
	def validate(self):
		if self.disposal_method != "Keep permanently" and cint(self.retention_years) < 1:
			frappe.throw(_("Keep the record at least one year, or choose Keep permanently."))
