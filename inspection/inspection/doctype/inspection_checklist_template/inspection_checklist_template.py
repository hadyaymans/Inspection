import json

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from inspection import versioning
from inspection.inspection.doctype.acceptance_criterion.acceptance_criterion import (
	check_limits,
	find_criterion,
)

MEASURED_FIELDS = ("reference_standard", "parameter", "min_value", "max_value", "unit")


class InspectionChecklistTemplate(Document):
	def autoname(self):
		self.template_code = clean(self.template_code).upper()
		versioning.set_version(self, "template_code")
		self.name = versioning.version_name(self, "template_code")

	def validate(self):
		self.template_name = clean(self.template_name)
		versioning.set_version(self, "template_code")
		self.check_equipment_type()
		self.check_method()
		versioning.require_approved("Inspection Procedure", self.inspection_procedure, "Inspection Procedure")
		self.check_procedure()
		self.clean_items()
		for row in self.items:
			if row.result_type == "Measured Value":
				self.fill_limits(row)
			check_limits(row, _("Row {0}").format(row.idx))

	def check_equipment_type(self):
		if frappe.db.get_value("Equipment Type", self.equipment_type, "disabled"):
			frappe.throw(_("Equipment Type {0} is disabled.").format(self.equipment_type))

	def check_method(self):
		if self.inspection_method and not method_covers(self.inspection_method, self.equipment_type):
			frappe.throw(
				_("Inspection Method {0} is not used for Equipment Type {1}.").format(
					self.inspection_method, self.equipment_type
				)
			)

	def check_procedure(self):
		if not self.inspection_procedure:
			return
		method = frappe.db.get_value("Inspection Procedure", self.inspection_procedure, "inspection_method")
		if method and method != self.inspection_method:
			frappe.throw(
				_("Inspection Procedure {0} belongs to Inspection Method {1}.").format(
					self.inspection_procedure, method
				)
			)

	def clean_items(self):
		"""Trim text, keep one spelling per section, refuse repeated items, drop limits a row cannot use."""
		sections, seen = {}, set()
		for row in self.items:
			row.section = sections.setdefault(clean(row.section).lower(), clean(row.section))
			row.sub_section = clean(row.sub_section)
			row.item_text = clean(row.item_text)
			if not row.section or not row.item_text:
				frappe.throw(_("Row {0}: Section and Item are required.").format(row.idx))
			key = (row.section.lower(), row.sub_section.lower(), row.item_text.lower())
			if key in seen:
				frappe.throw(_("Row {0}: item {1} is already in section {2}.").format(row.idx, row.item_text, row.section))
			seen.add(key)
			if row.result_type != "Measured Value":
				for field in MEASURED_FIELDS:
					row.set(field, None)

	def fill_limits(self, row):
		row.parameter = clean(row.parameter)
		if row.parameter and not row.reference_standard:
			frappe.throw(_("Row {0}: choose the Reference Standard of parameter {1}.").format(row.idx, row.parameter))
		if row.reference_standard and row.parameter:
			criterion = find_criterion(row.reference_standard, row.parameter, self.equipment_type)
			if not criterion:
				frappe.throw(
					_("Row {0}: {1} has no acceptance criterion {2} for this equipment type.").format(
						row.idx, row.reference_standard, row.parameter
					)
				)
			row.min_value, row.max_value, row.unit = criterion.min_value, criterion.max_value, criterion.unit
			return
		if not flt(row.min_value) and not flt(row.max_value):
			frappe.throw(_("Row {0}: a measured value needs limits or an acceptance criterion.").format(row.idx))
		row.unit = clean(row.unit)
		if not row.unit:
			frappe.throw(_("Row {0}: a measured value needs a unit.").format(row.idx))

	def on_submit(self):
		versioning.make_current(self, "template_code")

	def on_cancel(self):
		versioning.drop_current(self)


def clean(text):
	"""Trim and collapse repeated spaces."""
	return " ".join((text or "").split())


def method_covers(method, equipment_type):
	"""A method with no equipment types listed is used for every type."""
	types = frappe.get_all(
		"Inspection Method Equipment Type", filters={"parent": method, "parenttype": "Inspection Method"}, pluck="equipment_type"
	)
	return not types or equipment_type in types


def get_current_template(equipment_type, inspection_method=None):
	"""The approved checklist template a new inspection of this equipment type must use."""
	filters = {"equipment_type": equipment_type, "docstatus": 1, "is_current": 1}
	if inspection_method:
		filters["inspection_method"] = ("in", [inspection_method, "", None])
	names = frappe.get_all(
		"Inspection Checklist Template", filters, pluck="name", order_by="inspection_method desc, version desc"
	)
	return names[0] if names else None


def template_method(template):
	"""The inspection method a checklist template is written for, if it names one."""
	return frappe.db.get_value("Inspection Checklist Template", template, "inspection_method") if template else None


# --- pick lists for the form ---------------------------------------------------


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def method_query(doctype, txt, searchfield, start, page_len, filters):
	"""Inspection methods used for the chosen equipment type."""
	equipment_type = (filters or {}).get("equipment_type")
	methods = frappe.get_all(
		"Inspection Method",
		or_filters={"name": ("like", f"%{txt}%"), "method_name": ("like", f"%{txt}%")},
		fields=["name", "method_name"],
		order_by="name",
	)
	rows = [(m.name, m.method_name) for m in methods if not equipment_type or method_covers(m.name, equipment_type)]
	return rows[start : start + page_len]


@frappe.whitelist()
def parameter_options(txt="", reference_standard=None, equipment_type=None, **kwargs):
	"""Acceptance criteria of a standard that apply to the equipment type."""
	if not reference_standard:
		return []
	rows = frappe.get_all(
		"Acceptance Criterion",
		filters={"parent": reference_standard, "parenttype": "Reference Standard"},
		fields=["parameter", "equipment_type"],
		order_by="idx",
	)
	txt = (txt or "").lower()
	names = [r.parameter for r in rows if r.equipment_type in (None, "", equipment_type)]
	return [p for p in dict.fromkeys(names) if txt in p.lower()]


@frappe.whitelist()
def section_options(txt="", equipment_type=None, current=None, **kwargs):
	"""Sections already in this template, then those used by other templates of the type."""
	names = [s for s in json.loads(current or "[]") if s]
	if equipment_type:
		templates = frappe.get_all("Inspection Checklist Template", filters={"equipment_type": equipment_type}, pluck="name")
		if templates:
			names += frappe.get_all(
				"Checklist Template Item",
				filters={"parent": ("in", templates), "parenttype": "Inspection Checklist Template"},
				pluck="section",
				distinct=True,
				order_by="section",
			)
	txt = (txt or "").lower()
	return [s for s in dict.fromkeys(names) if txt in s.lower()][:50]


@frappe.whitelist()
def get_limits(reference_standard, parameter, equipment_type=None):
	"""The limits a criterion gives, shown as soon as the parameter is picked."""
	criterion = find_criterion(reference_standard, parameter, equipment_type)
	return criterion and {"min_value": criterion.min_value, "max_value": criterion.max_value, "unit": criterion.unit}
