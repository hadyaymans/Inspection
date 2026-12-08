import re

import frappe
from frappe import _
from frappe.model.document import Document


class EquipmentType(Document):
	def validate(self):
		seen = set()
		for row in self.attributes:
			row.attribute_key = (row.attribute_key or "").strip().lower().replace(" ", "_")
			if not re.fullmatch(r"[a-z][a-z0-9_]*", row.attribute_key):
				frappe.throw(_("Row {0}: key must start with a letter and use only a-z, 0-9 and _.").format(row.idx))
			if row.attribute_key in seen:
				frappe.throw(_("Row {0}: key {1} is used twice.").format(row.idx, row.attribute_key))
			seen.add(row.attribute_key)
			if row.data_type == "Select" and not (row.options or "").strip():
				frappe.throw(_("Row {0}: a Select attribute needs options.").format(row.idx))
