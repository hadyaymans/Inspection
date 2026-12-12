"""Public check of a certificate: from its QR code (key), or by certificate number together with the serial
number written on the equipment. Shows the least needed (decision 2026-12-12): number, status, issue and
expiry dates, equipment type and serial. Never the client's name or the findings."""

import frappe
from frappe import _
from frappe.utils import getdate, today

no_cache = 1
FIELDS = ["name", "document_type", "status", "equipment_type", "serial_no", "issue_date", "valid_until",
		  "superseded_by"]
LIMIT_PER_HOUR = 30
STATUS_AR = {"Valid": "سارية", "Expired": "منتهية", "Superseded": "استُبدلت بشهادة أحدث",
			 "Withdrawn": "مسحوبة", "Unsafe": "غير آمنة"}


def get_context(context):
	args = frappe.form_dict
	context.no_breadcrumbs = True
	context.certificate = None
	context.searched = False
	context.number = (args.get("certificate") or "").strip().upper()
	context.serial = (args.get("serial") or "").strip()
	key = (args.get("key") or "").strip()
	if key or (context.number and context.serial):
		context.searched = True
		if too_many_lookups():
			context.limited = True
			return context
		if key and len(key) == 20:
			context.certificate = lookup({"verification_key": key})
		elif context.number and context.serial:
			context.certificate = lookup({"name": context.number})
			if context.certificate and normal(context.certificate.serial_no) != normal(context.serial):
				context.certificate = None  # the serial must match: a number alone proves nothing
	if context.certificate:
		c = context.certificate
		if c.status == "Valid" and c.valid_until and getdate(c.valid_until) < getdate(today()):
			c.status = "Expired"  # the daily job has not run yet: never show an expired certificate as valid
		context.certificate.type_name = frappe.db.get_value(
			"Equipment Type", context.certificate.equipment_type, "type_name") or context.certificate.equipment_type
		context.certificate.status_ar = STATUS_AR.get(context.certificate.status, "")
	return context


def lookup(filters):
	return frappe.db.get_value("Inspection Certificate", {**filters, "docstatus": 1}, FIELDS, as_dict=True)


def normal(serial):
	return "".join((serial or "").split()).upper()


def too_many_lookups():
	"""At most LIMIT_PER_HOUR lookups per visitor address per hour, so numbers cannot be tried in bulk."""
	ip = getattr(frappe.local, "request_ip", None) or "local"
	cache_key = f"inspection:verify:{ip}"
	count = frappe.cache.incr(cache_key)
	if count == 1:
		frappe.cache.expire(cache_key, 3600)
	return count > LIMIT_PER_HOUR
