"""Hooks on ERPNext's Department."""

import re


def department_initials(name):
	"""First letter of each word, upper-cased: "General Mechanical" -> "GM"."""
	return "".join(w[0] for w in re.findall(r"[A-Za-z0-9]+", name or "")).upper()


def set_short_code(doc, method=None):
	"""doc_events Department.before_validate."""
	if not doc.get("short_code"):
		doc.short_code = department_initials(doc.department_name)
