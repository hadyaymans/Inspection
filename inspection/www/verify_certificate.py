"""Public check of a certificate: from its QR code (key), or by typing one thing: the certificate number
(full, or short like 20262) or the serial number written on the equipment (user, 2026-12-13). Shows the least needed (decision 2026-12-12): number, status, issue and
expiry dates, equipment type and serial. Never the client's name or the findings."""

import re

import frappe
from frappe.utils import getdate, today

no_cache = 1
FIELDS = ["name", "document_type", "status", "equipment_type", "serial_no", "issue_date", "valid_until",
		  "superseded_by"]
LIMIT_PER_HOUR = 30
MAX_RESULTS = 10
STATUS_AR = {"Valid": "سارية", "Expired": "منتهية", "Superseded": "استُبدلت بشهادة أحدث",
			 "Withdrawn": "مسحوبة", "Unsafe": "غير آمنة"}


def get_context(context):
	args = frappe.form_dict
	context.no_breadcrumbs = True
	context.certificates = []
	context.searched = False
	number = (args.get("certificate") or "").strip()
	serial = (args.get("serial") or "").strip()
	context.q = (args.get("q") or "").strip() or number or serial
	key = (args.get("key") or "").strip()
	if key or context.q:
		context.searched = True
		if too_many_lookups():
			context.limited = True
		elif key:
			context.certificates = lookup({"verification_key": key}) if len(key) == 20 else []
		elif number and serial:  # links with both values: they must belong together
			context.certificates = [c for c in by_number(number) if normal(c.serial_no) == normal(serial)]
		else:
			context.certificates = by_number(context.q) or by_serial(context.q)
	for c in context.certificates:
		if c.status == "Valid" and c.valid_until and getdate(c.valid_until) < getdate(today()):
			c.status = "Expired"  # the daily job has not run yet: never show an expired certificate as valid
		c.type_name = frappe.db.get_value("Equipment Type", c.equipment_type, "type_name") or c.equipment_type
		c.status_ar = STATUS_AR.get(c.status, "")
	context.certificate = context.certificates[0] if context.certificates else None
	return context


def by_number(text):
	"""CERT-2026-00002 in full, or short: 20262 or 2026-2 (the year then the number, with or without CERT / RPT)."""
	text = "".join(text.split()).upper()
	short = re.fullmatch(r"(CERT|RPT)?-?(20\d{2})-?(\d{1,5})", text)
	if not short:
		return lookup({"name": text})
	prefix, year, number = short.groups()
	names = [f"{p}-{year}-{int(number):05d}" for p in ([prefix] if prefix else ["CERT", "RPT"])]
	return lookup({"name": ["in", names]})


def by_serial(text):
	"""The whole serial, ignoring spaces, dashes and letter case. No part matches: they would list others' equipment."""
	wanted = normal(text)
	if not wanted:
		return []
	names = frappe.db.sql_list(
		"""select name from `tabInspection Certificate`
		where docstatus = 1 and upper(replace(replace(serial_no, ' ', ''), '-', '')) = %s""", wanted)
	return lookup({"name": ["in", names]}) if names else []


def lookup(filters):
	"""Submitted certificates, the newest first."""
	return frappe.get_all("Inspection Certificate", filters={**filters, "docstatus": 1}, fields=FIELDS,
						  order_by="issue_date desc, creation desc", limit=MAX_RESULTS)


def normal(serial):
	return "".join((serial or "").split()).replace("-", "").upper()


def too_many_lookups():
	"""At most LIMIT_PER_HOUR lookups per visitor address per hour, so numbers cannot be tried in bulk."""
	ip = getattr(frappe.local, "request_ip", None) or "local"
	cache_key = f"inspection:verify:{ip}"
	count = frappe.cache.incr(cache_key)
	if count == 1:
		frappe.cache.expire(cache_key, 3600)
	return count > LIMIT_PER_HOUR
