"""The "Purchase Request Approval" Workflow held every Material Request on the site. Its open requests move to
the For Inspection approval fields, and the Workflow is disabled. Other Material Request workflows are not touched."""

import frappe
from frappe.modules.utils import sync_customizations

WORKFLOW = "Purchase Request Approval"
OPEN_STEPS = ("Draft", "Technical Review", "GM Approval", "Rejected")


def execute():
	workflow = frappe.db.get_value(
		"Workflow", {"name": WORKFLOW, "document_type": "Material Request"},
		["name", "is_active", "workflow_state_field"], as_dict=True,
	)
	if not workflow:
		return
	if workflow.is_active:
		if not frappe.db.has_column("Material Request", "inspection_approval_status"):
			sync_customizations("inspection")  # the new fields; migrate syncs customizations after the patches
		field = workflow.workflow_state_field or "workflow_state"
		if frappe.db.has_column("Material Request", field):
			mr = frappe.qb.DocType("Material Request")
			step = mr[field]
			# drafts waiting at any step of the old workflow
			(
				frappe.qb.update(mr)
				.set(mr.for_inspection, 1)
				.set(mr.inspection_approval_status, step)
				.where((mr.docstatus == 0) & step.isin(OPEN_STEPS))
				.run()
			)
			# approved requests not fully ordered yet: their purchase orders keep the inspection rules
			(
				frappe.qb.update(mr)
				.set(mr.for_inspection, 1)
				.set(mr.inspection_approval_status, "Approved")
				.where(
					(mr.docstatus == 1)
					& (step == "Approved")
					& (mr.per_ordered < 100)
					& mr.status.notin(("Stopped", "Cancelled", "Completed"))
				)
				.run()
			)
	frappe.db.set_value("Workflow", WORKFLOW, "is_active", 0)
	frappe.cache.delete_value("workflow_Material Request")
	frappe.clear_cache(doctype="Material Request")
