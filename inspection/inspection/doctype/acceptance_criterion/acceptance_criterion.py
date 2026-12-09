import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class AcceptanceCriterion(Document):
	pass


def check_limits(row, label):
	"""Used by Acceptance Criterion rows and checklist template items."""
	if row.min_value is not None and row.max_value is not None and flt(row.max_value) and (
		flt(row.min_value) > flt(row.max_value)
	):
		frappe.throw(_("{0}: Min cannot be greater than Max.").format(label))


def find_criterion(reference_standard, parameter, equipment_type=None, inspection_type=None):
	"""The most specific matching acceptance criterion of a standard."""
	rows = frappe.get_all(
		"Acceptance Criterion",
		filters={"parent": reference_standard, "parenttype": "Reference Standard", "parameter": parameter},
		fields=["equipment_type", "inspection_type", "min_value", "max_value", "unit", "is_mandatory"],
	)
	matches = [
		r
		for r in rows
		if r.equipment_type in (None, "", equipment_type) and r.inspection_type in (None, "", inspection_type)
	]
	matches.sort(key=lambda r: (bool(r.equipment_type), bool(r.inspection_type)), reverse=True)
	return matches[0] if matches else None
