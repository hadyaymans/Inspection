"""Formal change to an ordered inspection: Sales records it, the Technical Manager approves it."""

import frappe
from frappe import _
from frappe.model.document import Document


class InspectionChangeRequest(Document):
	# the Technical Manager records his decision while the request waits for him (after Sales signed it)
	editable_after_signing = ("decision_notes",)

	def validate(self):
		if frappe.db.get_value("Inspection Request", self.inspection_request, "docstatus") != 1:
			frappe.throw(_("Changes are raised against an approved service order."))
		if self.revised_quotation:
			quotation = frappe.db.get_value(
				"Quotation", self.revised_quotation, ["inspection_request", "docstatus"], as_dict=True
			)
			if quotation.inspection_request != self.inspection_request:
				frappe.throw(_("The revised quotation belongs to another request."))

	def before_submit(self):
		if self.price_impact and not self.revised_quotation:
			frappe.throw(_("A change with a price impact needs the revised quotation (an amended version)."))

	def on_submit(self):
		request = frappe.get_doc("Inspection Request", self.inspection_request)
		request.add_comment(
			"Info", _("Change {0} approved ({1}): {2}").format(self.name, _(self.change_type), self.description)
		)
		if self.revised_quotation:
			frappe.db.set_value("Inspection Request", self.inspection_request, "quotation", self.revised_quotation)
