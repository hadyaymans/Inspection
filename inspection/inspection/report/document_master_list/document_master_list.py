"""Master list of controlled documents (ISO/IEC 17020 8.3): every document, its issue/revision, when it was
approved, when it is next reviewed, how many copies are out, and until when an obsolete one is kept."""

import frappe
from frappe import _
from frappe.utils import getdate, today


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"fieldname": "doc_code", "label": _("Code"), "fieldtype": "Data", "width": 120},
		{"fieldname": "name", "label": _("Version"), "fieldtype": "Link", "options": "Quality Document", "width": 150},
		{"fieldname": "title", "label": _("Title"), "fieldtype": "Data", "width": 220},
		{"fieldname": "document_type", "label": _("Type"), "fieldtype": "Data", "width": 120},
		{"fieldname": "department", "label": _("Department"), "fieldtype": "Link", "options": "Department", "width": 130},
		{"fieldname": "issue_revision", "label": _("Issue / Rev."), "fieldtype": "Data", "width": 90},
		{"fieldname": "document_status", "label": _("Status"), "fieldtype": "Data", "width": 100},
		{"fieldname": "approved_on", "label": _("Approved On"), "fieldtype": "Date", "width": 100},
		{"fieldname": "next_review_date", "label": _("Next Review"), "fieldtype": "Date", "width": 100},
		{"fieldname": "review", "label": _("Review"), "fieldtype": "Data", "width": 90},
		{"fieldname": "copies", "label": _("Copies Out"), "fieldtype": "Int", "width": 90},
		{"fieldname": "unconfirmed", "label": _("Not Yet Received"), "fieldtype": "Int", "width": 110},
		{"fieldname": "archive_until", "label": _("Archive Until"), "fieldtype": "Date", "width": 100},
	]
	conditions = {"docstatus": ("in", (1, 2))}
	for key in ("document_type", "department"):
		if filters.get(key):
			conditions[key] = filters[key]
	status = filters.get("status") or "Current"
	if status != "All":
		conditions["document_status"] = status
	docs = frappe.get_all(
		"Quality Document",
		filters=conditions,
		fields=["name", "doc_code", "title", "document_type", "department", "issue_revision", "document_status",
				"approved_on", "next_review_date", "archive_until"],
		order_by="doc_code, issue_no, revision_no",
	)
	for d in docs:
		rows = frappe.get_all("Quality Document Distribution", filters={"parent": d.name}, fields=["received_on", "withdrawn_on"])
		out = [r for r in rows if not r.withdrawn_on]
		d.copies = len(out)
		d.unconfirmed = sum(1 for r in out if not r.received_on)
		if d.document_status == "Current" and d.next_review_date:
			d.review = _("Overdue") if getdate(d.next_review_date) < getdate(today()) else _("On time")
	return columns, docs
