"""Hooks on ERPNext's Asset: company test equipment and its calibration."""

import frappe
from frappe import _
from frappe.utils import add_months, getdate, today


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
