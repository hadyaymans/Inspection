import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_first_day, getdate


MONTH_FIELDS = ("manufacture_date", "installation_date", "operation_start_date")


class ClientEquipment(Document):
	def get_formatted(self, fieldname, *args, **kwargs):
		"""Print shows month and year only, like the form."""
		if fieldname in MONTH_FIELDS and self.get(fieldname):
			return getdate(self.get(fieldname)).strftime("%m-%Y")
		return super().get_formatted(fieldname, *args, **kwargs)

	def validate(self):
		for fieldname in MONTH_FIELDS:
			if self.get(fieldname):
				self.set(fieldname, get_first_day(self.get(fieldname)))
		if self.site_address and not frappe.db.exists(
			"Dynamic Link",
			{"parenttype": "Address", "parent": self.site_address, "link_doctype": "Customer", "link_name": self.customer},
		):
			frappe.throw(_("Address {0} does not belong to customer {1}.").format(self.site_address, self.customer))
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


def check_value(data_type, value, label, options=None):
	"""An attribute value must match its data type (and options, for Select)."""
	if value in (None, ""):
		return
	try:
		if data_type == "Int":
			int(str(value))
		elif data_type == "Float":
			float(str(value))
		elif data_type == "Date":
			getdate(value)
		elif data_type == "Check" and str(value) not in ("0", "1"):
			raise ValueError
	except Exception:
		frappe.throw(_("{0}: {1} is not a valid {2}.").format(_(label), value, _(data_type)))
	if data_type == "Select" and options and str(value) not in options.split("\n"):
		frappe.throw(_("{0}: {1} is not one of the allowed options.").format(_(label), value))
