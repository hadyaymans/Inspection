"""Project follow-up (BR-P3, decision 2026-12-12): every piece of a client's equipment by project and site,
with its last inspection, result, certificate, expiry and next due date. The client sees the same report on
the portal."""

from frappe import _

from inspection.portal import project_followup

WIDTHS = (110, 200, 120, 160, 120, 110, 80, 150, 110, 110, 200)
TYPES = ("Data", "Data", "Link/Client Equipment", "Data", "Data", "Date", "Data",
		 "Link/Inspection Certificate", "Date", "Date", "Data")


def execute(filters=None):
	filters = filters or {}
	if not filters.get("customer"):
		return [], []
	cols, rows = project_followup(filters["customer"], filters.get("project"))
	columns = []
	for label, width, kind in zip(cols, WIDTHS, TYPES, strict=True):
		fieldtype, _sep, options = kind.partition("/")
		columns.append({"label": _(label), "fieldname": label.lower().replace(" ", "_"), "fieldtype": fieldtype,
						"options": options, "width": width})
	return columns, [dict(zip((c["fieldname"] for c in columns), row, strict=True)) for row in rows]
