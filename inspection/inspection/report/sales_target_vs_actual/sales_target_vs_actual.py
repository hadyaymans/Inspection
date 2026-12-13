"""Sales Target vs Actual (BR-P8): the plans' sales targets (activities measured by invoiced amount) against the
net amount of the submitted invoices of each period, so the actual always matches the invoices."""

from frappe import _

from inspection.inspection.report.plan_performance import plan_performance


def execute(filters=None):
	filters = dict(filters or {}, measure="Invoiced Amount")
	columns, data, message, chart, summary = plan_performance.execute(filters)
	for column in columns:
		if column["fieldname"] in ("target", "achieved", "deviation"):
			column["fieldtype"] = "Currency"
		if column["fieldname"] == "achieved":
			column["label"] = _("Invoiced")
	return [c for c in columns if c["fieldname"] != "measure"], data, message, chart, summary
