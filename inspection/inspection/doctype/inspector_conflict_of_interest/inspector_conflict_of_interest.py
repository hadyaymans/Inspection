import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, today


class InspectorConflictofInterest(Document):
	def validate(self):
		if self.party_type == "Supplier":
			self.customer = None
		else:
			self.party_type, self.supplier = "Customer", None
		if self.valid_to and getdate(self.valid_to) < getdate(self.declared_on):
			frappe.throw(_("Valid To cannot be before the declaration date."))


def has_conflict(employee, customer, on_date=None):
	"""The declaration that bars this inspector from this customer's work on that date, if any."""
	on_date = getdate(on_date or today())
	for row in frappe.get_all(
		"Inspector Conflict of Interest",
		{"employee": employee, "customer": customer, "declared_on": ("<=", on_date)},
		["name", "valid_to"],
	):
		if not row.valid_to or getdate(row.valid_to) >= on_date:
			return row.name
	return None
