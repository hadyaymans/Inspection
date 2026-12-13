"""Phase 8 costing: give the invoices submitted before it their cost and profit, once."""

from frappe.modules.utils import sync_customizations


def execute():
	sync_customizations("inspection")  # the cost fields, before Frappe's own sync runs after the patches
	from inspection.costing import backfill

	backfill()
