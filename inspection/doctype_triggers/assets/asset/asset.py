"""Hooks on ERPNext's Asset: company test equipment and its calibration."""

import frappe
from frappe import _
from frappe.utils import add_days, add_months, getdate, today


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
	"""Daily: statuses move from Valid to Due (three months ahead) to Expired, and the Technical Manager is
	told when an instrument becomes Due or Expired, and when its preventive maintenance is due within a week."""
	for asset in frappe.get_all("Asset", filters={"requires_calibration": 1}, pluck="name"):
		doc = frappe.get_doc("Asset", asset)
		old = doc.calibration_status
		set_calibration_status(doc)
		if doc.calibration_status != old:
			doc.db_set("calibration_status", doc.calibration_status)
			if doc.calibration_status in ("Due", "Expired"):
				_alert(doc, _("Calibration {0} for {1}: expires {2}").format(
					_(doc.calibration_status).lower(), doc.asset_name, doc.calibration_expiry))
	week = add_days(today(), 7)
	for asset in frappe.get_all(
		"Asset", filters={"next_maintenance_date": ("<=", week), "docstatus": ("<", 2)},
		fields=["name", "asset_name", "next_maintenance_date"],
	):
		_alert(frappe._dict(asset, doctype="Asset"),
			   _("Preventive maintenance due for {0} on {1}").format(asset.asset_name, asset.next_maintenance_date))


def _alert(doc, subject):
	from inspection.inspection.doctype.inspection_work_order.inspection_work_order import _users_with_role

	for user in _users_with_role("Technical Manager"):
		if not frappe.db.exists("Notification Log", {"for_user": user, "subject": subject}):
			frappe.get_doc({"doctype": "Notification Log", "for_user": user, "type": "Alert",
							"document_type": "Asset", "document_name": doc.name, "subject": subject}
						   ).insert(ignore_permissions=True)


def get_dashboard_data(data):
	"""Asset form: the equipment file's calibration, service and access records under Connections."""
	data.setdefault("transactions", []).append(
		{"label": _("Test Equipment File"),
		 "items": ["Calibration Record", "Equipment Service Log", "Access Authorization"]}
	)
	data.setdefault("non_standard_fieldnames", {}).update(
		{"Calibration Record": "asset", "Equipment Service Log": "asset", "Access Authorization": "asset"}
	)
	return data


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
