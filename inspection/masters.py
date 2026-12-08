"""Phase 1 rules shared by the master DocTypes and used by Phase 2 (jobs, checklists, certificates)."""

import frappe
from frappe import _
from frappe.utils import add_months, cint, flt, getdate, today

# Versioned, signed documents ------------------------------------------------------


def set_version(doc, code_field):
	"""Version 1, 2, 3... per code. A new version is made by duplicating the current one."""
	if doc.is_new() or not doc.version:
		versions = frappe.get_all(
			doc.doctype, {code_field: doc.get(code_field), "name": ("!=", doc.name)}, pluck="version"
		)
		doc.version = max(map(cint, versions), default=0) + 1


def version_name(doc, code_field):
	return f"{doc.get(code_field)}-v{doc.version}"


def make_current(doc, code_field):
	"""On approval this version replaces every earlier approved one."""
	frappe.db.set_value(
		doc.doctype,
		{code_field: doc.get(code_field), "name": ("!=", doc.name), "is_current": 1},
		"is_current",
		0,
	)
	doc.db_set("is_current", 1)


def drop_current(doc):
	if doc.is_current:
		doc.db_set("is_current", 0)


def require_approved(doctype, name, label):
	if name and frappe.db.get_value(doctype, name, "docstatus") != 1:
		frappe.throw(_("{0} {1} is not approved.").format(_(label), name))


def get_current_template(equipment_type, inspection_method=None):
	"""The approved checklist template a new inspection of this equipment type must use."""
	filters = {"equipment_type": equipment_type, "docstatus": 1, "is_current": 1}
	if inspection_method:
		filters["inspection_method"] = ("in", [inspection_method, "", None])
	names = frappe.get_all(
		"Inspection Checklist Template", filters, pluck="name", order_by="inspection_method desc, version desc"
	)
	return names[0] if names else None


# Attributes ------------------------------------------------------------------


def check_value(data_type, value, label, options=None):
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


# Acceptance limits -------------------------------------------------------------


def check_limits(row, label):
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


# Inspectors ------------------------------------------------------------------


def _covers(value, wanted):
	return not value or value == wanted


def find_competency(employee, equipment_type, inspection_method=None, inspection_type=None, on_date=None):
	"""A competency of the employee valid on the date and covering the scope (empty = any)."""
	on_date = getdate(on_date or today())
	for c in frappe.get_all(
		"Inspector Competency",
		filters={"employee": employee, "issue_date": ("<=", on_date), "expiry_date": (">=", on_date)},
		fields=["name", "equipment_type", "inspection_method", "inspection_type", "expiry_date"],
		order_by="expiry_date desc",
	):
		if (
			_covers(c.equipment_type, equipment_type)
			and _covers(c.inspection_method, inspection_method)
			and _covers(c.inspection_type, inspection_type)
		):
			return c
	return None


def is_authorized(employee, equipment_type, inspection_method=None, inspection_type=None, on_date=None):
	"""True when an approved authorization covers this inspection on that date (used by Phase 2)."""
	on_date = getdate(on_date or today())
	rows = frappe.db.sql(
		"""select s.inspection_method, s.inspection_type
		from `tabInspector Authorization Scope` s
		join `tabInspector Authorization` a on a.name = s.parent
		where a.docstatus = 1 and a.employee = %s and s.equipment_type = %s
			and a.valid_from <= %s and a.valid_to >= %s""",
		(employee, equipment_type, on_date, on_date),
		as_dict=True,
	)
	return any(
		_covers(r.inspection_method, inspection_method) and _covers(r.inspection_type, inspection_type)
		for r in rows
	) and bool(find_competency(employee, equipment_type, inspection_method, inspection_type, on_date))


def competency_expiry_alerts():
	"""Daily: tell the Technical Managers about competencies expiring in the next 30 days."""
	soon = frappe.get_all(
		"Inspector Competency",
		filters={"expiry_date": ("between", [today(), add_months(today(), 1)])},
		fields=["name", "employee_name", "expiry_date"],
	)
	if not soon:
		return
	users = frappe.get_all(
		"Has Role", {"role": "Technical Manager", "parenttype": "User"}, pluck="parent", distinct=True
	)
	for c in soon:
		for user in users:
			subject = _("Competency {0} of {1} expires on {2}").format(c.name, c.employee_name, c.expiry_date)
			if not frappe.db.exists("Notification Log", {"for_user": user, "subject": subject}):
				frappe.get_doc(
					{
						"doctype": "Notification Log",
						"for_user": user,
						"type": "Alert",
						"subject": subject,
						"document_type": "Inspector Competency",
						"document_name": c.name,
					}
				).insert(ignore_permissions=True)


# Company test equipment (Asset) ------------------------------------------------------


def set_calibration_status(doc, method=None):
	"""doc_events Asset.validate."""
	if not doc.get("requires_calibration"):
		doc.calibration_status = "Not Required"
		return
	if not doc.calibration_expiry:
		doc.calibration_status = "Expired"
		return
	if doc.calibration_date and getdate(doc.calibration_expiry) < getdate(doc.calibration_date):
		frappe.throw(_("Calibration expiry cannot be before the calibration date."))
	expiry = getdate(doc.calibration_expiry)
	if expiry < getdate(today()):
		doc.calibration_status = "Expired"
	elif expiry <= getdate(add_months(today(), 3)):
		doc.calibration_status = "Due"
	else:
		doc.calibration_status = "Valid"


def refresh_calibration_status():
	"""Daily: statuses move from Valid to Due to Expired as time passes."""
	for asset in frappe.get_all("Asset", {"requires_calibration": 1}, pluck="name"):
		doc = frappe.get_doc("Asset", asset)
		old = doc.calibration_status
		set_calibration_status(doc)
		if doc.calibration_status != old:
			doc.db_set("calibration_status", doc.calibration_status)


def is_test_equipment_usable(asset, on_date=None):
	"""(usable, reason): in service and, if it needs calibration, calibrated on that date."""
	a = frappe.db.get_value(
		"Asset", asset, ["service_status", "requires_calibration", "calibration_expiry", "docstatus"], as_dict=True
	)
	if not a:
		return False, _("Unknown equipment")
	if a.service_status == "Out of Service":
		return False, _("Out of service")
	if a.requires_calibration and (
		not a.calibration_expiry or getdate(a.calibration_expiry) < getdate(on_date or today())
	):
		return False, _("Calibration expired")
	return True, None
