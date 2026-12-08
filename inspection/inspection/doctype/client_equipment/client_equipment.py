import frappe
from frappe import _
from frappe.model.document import Document

from inspection.masters import check_value


class ClientEquipment(Document):
	def validate(self):
		if self.customer_site and frappe.db.get_value("Customer Site", self.customer_site, "customer") != self.customer:
			frappe.throw(_("Site {0} does not belong to customer {1}.").format(self.customer_site, self.customer))
		duplicate = frappe.db.exists(
			"Client Equipment",
			{"serial_no": self.serial_no, "equipment_type": self.equipment_type, "name": ("!=", self.name)},
		)
		if duplicate:
			frappe.throw(_("Serial No. {0} is already registered as {1}.").format(self.serial_no, duplicate))
		self.sync_attributes()

	def sync_attributes(self):
		"""Rows follow the equipment type; values already entered are kept."""
		values = {row.attribute_key: row.value for row in self.attributes}
		self.set("attributes", [])
		for attr in frappe.get_doc("Equipment Type", self.equipment_type).attributes:
			value = values.get(attr.attribute_key)
			if attr.is_mandatory and value in (None, ""):
				frappe.throw(_("{0} is required for this equipment type.").format(_(attr.label)))
			check_value(attr.data_type, value, attr.label, attr.options)
			self.append(
				"attributes",
				{
					"attribute_key": attr.attribute_key,
					"label": attr.label,
					"value": value,
					"unit": attr.unit,
					"data_type": attr.data_type,
					"is_mandatory": attr.is_mandatory,
				},
			)


@frappe.whitelist()
def get_attribute_rows(equipment_type):
	"""Empty attribute rows for the form, when the equipment type is chosen."""
	frappe.has_permission("Equipment Type", "read", equipment_type, throw=True)
	return [
		{"attribute_key": a.attribute_key, "label": a.label, "unit": a.unit, "data_type": a.data_type,
		 "is_mandatory": a.is_mandatory}
		for a in frappe.get_doc("Equipment Type", equipment_type).attributes
	]
