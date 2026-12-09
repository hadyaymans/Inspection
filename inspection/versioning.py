"""Versioned, signed documents (Inspection Procedure, Inspection Checklist Template).

Version 1, 2, 3... per code; a new version is made by duplicating the current one,
and on approval it replaces every earlier approved one.
"""

import frappe
from frappe import _
from frappe.utils import cint


def set_version(doc, code_field):
	if doc.is_new() or not doc.version:
		versions = frappe.get_all(
			doc.doctype, {code_field: doc.get(code_field), "name": ("!=", doc.name)}, pluck="version"
		)
		doc.version = max(map(cint, versions), default=0) + 1


def version_name(doc, code_field):
	return f"{doc.get(code_field)}-v{doc.version}"


def make_current(doc, code_field):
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
