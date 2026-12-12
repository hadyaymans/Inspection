"""Idempotent setup of the app's roles, custom fields, master data and workflows.

Runs after install and after every migrate. Existing records are left as the users edited them.
"""

import frappe
from frappe.modules.utils import sync_customizations

# role -> desk access. Quality, sales, accounts, purchasing and HR roles come from ERPNext/HRMS.
ROLES = {
	"General Manager": 1,
	"Technical Manager": 1,
	"Quality Manager": 1,
	"Senior Inspection Engineer": 1,
	"Inspector": 1,
	"Admin Officer": 1,
	"Internal Auditor": 1,
	"Inspection Client": 0,
	"Subcontractor": 0,
}

# Custom fields of standard DocTypes live in inspection/custom/<doctype>.json, one file per DocType.

# ISO/IEC 17020:2012 clause headings
ISO_17020 = "ISO 17020:2012"
ISO_17020_CLAUSES = {
	"4": "General requirements",
	"4.1": "Impartiality and independence",
	"4.2": "Confidentiality",
	"5": "Structural requirements",
	"5.1": "Administrative requirements",
	"5.2": "Organization and management",
	"6": "Resource requirements",
	"6.1": "Personnel",
	"6.2": "Facilities and equipment",
	"6.3": "Subcontracting",
	"7": "Process requirements",
	"7.1": "Inspection methods and procedures",
	"7.2": "Handling inspection items and samples",
	"7.3": "Inspection records",
	"7.4": "Inspection reports and inspection certificates",
	"7.5": "Complaints and appeals",
	"7.6": "Complaints and appeals process",
	"8": "Management system requirements",
	"8.1": "Options",
	"8.2": "Management system documentation",
	"8.3": "Control of documents",
	"8.4": "Control of records",
	"8.5": "Management review",
	"8.6": "Internal audits",
	"8.7": "Corrective actions",
	"8.8": "Preventive actions",
}


# BRD inspection types (D2): a starting list, edited by the users afterwards.
INSPECTION_TYPES = {
	"DES": "Design Inspection",
	"TYP": "Type Examination",
	"INI": "Initial Inspection",
	"PER": "In-service / Periodic Inspection",
	"MAJ": "Major Inspection",
}
INSPECTOR_CATEGORIES = {"Junior": 1, "Senior": 2, "Manager": 3}

# Prepared -> Reviewed -> Approved for checklist templates and procedures
VERSIONED_SIGN_OFF = {
	"states": [
		("Draft", 0, "Senior Inspection Engineer", ""),
		("Prepared", 0, "Technical Manager", "Warning"),
		("Reviewed", 0, "Quality Manager", "Info"),
		("Approved", 1, "Quality Manager", "Success"),
		("Cancelled", 2, "Quality Manager", "Danger"),
	],
	"transitions": [
		("Draft", "Prepare", "Prepared", "Senior Inspection Engineer", 1),
		("Draft", "Prepare", "Prepared", "Technical Manager", 1),
		("Prepared", "Review", "Reviewed", "Technical Manager", 0),
		("Reviewed", "Approve", "Approved", "Quality Manager", 0),
		("Prepared", "Send Back", "Draft", "Technical Manager", 1),
		("Reviewed", "Send Back", "Draft", "Quality Manager", 1),
		("Approved", "Cancel", "Cancelled", "Quality Manager", 1),
	],
}


def make_phase1_records():
	for code, name in INSPECTION_TYPES.items():
		# a type renamed from the desk keeps its name, so it is not seeded again under the old code
		if not frappe.db.exists("Inspection Type", code) and not frappe.db.exists("Inspection Type", {"type_name": name}):
			frappe.get_doc({"doctype": "Inspection Type", "type_code": code, "type_name": name}).insert(
				ignore_permissions=True
			)
	for name, level in INSPECTOR_CATEGORIES.items():
		if not frappe.db.exists("Inspector Category", name):
			frappe.get_doc({"doctype": "Inspector Category", "category_name": name, "level": level}).insert(
				ignore_permissions=True
			)
	make_workflow("Checklist Template Sign-off", "Inspection Checklist Template", **VERSIONED_SIGN_OFF)
	make_workflow("Inspection Procedure Sign-off", "Inspection Procedure", **VERSIONED_SIGN_OFF)
	make_workflow(
		"Inspector Authorization Sign-off",
		"Inspector Authorization",
		states=[
			("Draft", 0, "Technical Manager", ""),
			("Prepared", 0, "General Manager", "Warning"),
			("Approved", 1, "General Manager", "Success"),
			("Withdrawn", 2, "General Manager", "Danger"),
		],
		transitions=[
			("Draft", "Prepare", "Prepared", "Technical Manager", 1),
			("Prepared", "Approve", "Approved", "General Manager", 0),
			("Prepared", "Send Back", "Draft", "General Manager", 1),
			("Approved", "Withdraw", "Withdrawn", "General Manager", 1),
		],
	)


def make_phase2_records():
	make_workflow(
		"Inspection Request Approval",
		"Inspection Request",
		states=[
			("Draft", 0, "Sales User", ""),
			("Technical Review", 0, "Technical Manager", "Warning"),
			("Service Order", 1, "Technical Manager", "Success"),
			("Cancelled", 2, "Technical Manager", "Danger"),
		],
		transitions=[
			("Draft", "Send to Technical", "Technical Review", "Sales User", 1),
			("Technical Review", "Approve Scope", "Service Order", "Technical Manager", 1),
			("Technical Review", "Send Back", "Draft", "Technical Manager", 1),
			("Service Order", "Cancel", "Cancelled", "Technical Manager", 1),
		],
	)
	make_workflow(
		"Inspection Record Approval",
		"Inspection Record",
		states=[
			("Draft", 0, "Inspector", ""),
			("Inspected", 0, "Technical Manager", "Warning"),
			("Reviewed", 0, "Technical Manager", "Info"),
			("Approved", 1, "Technical Manager", "Success"),
			("Withdrawn", 2, "Technical Manager", "Danger"),
		],
		transitions=[
			("Draft", "Send for Review", "Inspected", "Inspector", 1),
			("Draft", "Send for Review", "Inspected", "Senior Inspection Engineer", 1),
			("Inspected", "Review", "Reviewed", "Senior Inspection Engineer", 1),
			("Inspected", "Review", "Reviewed", "Technical Manager", 1),
			("Inspected", "Send Back", "Draft", "Senior Inspection Engineer", 1),
			("Inspected", "Send Back", "Draft", "Technical Manager", 1),
			("Reviewed", "Approve", "Approved", "Technical Manager", 1),
			("Reviewed", "Approve", "Approved", "General Manager", 1),
			("Reviewed", "Send Back", "Draft", "Technical Manager", 1),
			("Approved", "Withdraw", "Withdrawn", "Technical Manager", 1),
		],
	)
	make_workflow(
		"Inspection Change Approval",
		"Inspection Change Request",
		states=[
			("Draft", 0, "Sales User", ""),
			("Pending Approval", 0, "Technical Manager", "Warning"),
			("Approved", 1, "Technical Manager", "Success"),
			("Rejected", 0, "Technical Manager", "Danger"),
		],
		transitions=[
			("Draft", "Submit for Approval", "Pending Approval", "Sales User", 1),
			("Pending Approval", "Approve", "Approved", "Technical Manager", 1),
			("Pending Approval", "Send Back", "Draft", "Technical Manager", 1),
			("Pending Approval", "Reject", "Rejected", "Technical Manager", 1),
		],
	)


def after_migrate():
	make_roles()
	sync_customizations("inspection")  # after_install runs before Frappe's own sync
	add_site_address_type()
	make_iso_clauses()
	set_default_settings()
	make_phase1_records()
	make_phase2_records()
	backfill_department_short_codes()


def add_site_address_type():
	"""Customer sites are Addresses of type Site."""
	from frappe.custom.doctype.property_setter.property_setter import make_property_setter

	options = frappe.get_meta("Address").get_field("address_type").options.split("\n")
	if "Site" not in options:
		options.insert(options.index("Other") if "Other" in options else len(options), "Site")
		make_property_setter("Address", "address_type", "options", "\n".join(options), "Text",
			validate_fields_for_doctype=False)


def backfill_department_short_codes():
	"""Give every Department without a Short Code one made from its initials."""
	from inspection.doctype_triggers.hr.department import department_initials

	for d in frappe.get_all(
		"Department", {"short_code": ("in", ("", None))}, ["name", "department_name"]
	):
		code = department_initials(d.department_name or d.name)
		if code:
			frappe.db.set_value("Department", d.name, "short_code", code, update_modified=False)


after_install = after_migrate


def make_roles():
	for role, desk_access in ROLES.items():
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": desk_access}).insert(
				ignore_permissions=True
			)


def make_iso_clauses():
	"""Seed ISO 17020. Other standards are added from the desk, or here with their own clause list."""
	if not frappe.db.exists("ISO Standard", ISO_17020):
		frappe.get_doc(
			{
				"doctype": "ISO Standard",
				"standard_code": ISO_17020,
				"title": "Requirements for the operation of bodies performing inspection (ISO/IEC)",
			}
		).insert(ignore_permissions=True)

	for clause_no, title in ISO_17020_CLAUSES.items():
		if not frappe.db.exists("ISO Clause", f"{ISO_17020}-{clause_no}"):
			parent = clause_no.rsplit(".", 1)[0] if "." in clause_no else None
			frappe.get_doc(
				{
					"doctype": "ISO Clause",
					"standard": ISO_17020,
					"clause_no": clause_no,
					"title": title,
					"parent_clause": f"{ISO_17020}-{parent}" if parent else None,
				}
			).insert(ignore_permissions=True)


def set_default_settings():
	settings = frappe.get_single("Inspection Settings")
	missing = [
		df
		for df in settings.meta.fields
		if df.default and not frappe.db.exists("Singles", {"doctype": settings.doctype, "field": df.fieldname})
	]
	if missing:
		for df in missing:
			settings.set(df.fieldname, df.default)
		settings.save(ignore_permissions=True)


def make_workflow(name, document_type, states, transitions):
	if frappe.db.exists("Workflow", name):
		return

	for state, _docstatus, _role, style in states:
		if not frappe.db.exists("Workflow State", state):
			frappe.get_doc(
				{"doctype": "Workflow State", "workflow_state_name": state, "style": style}
			).insert(ignore_permissions=True)

	for action in {t[1] for t in transitions}:
		if not frappe.db.exists("Workflow Action Master", action):
			frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": action}).insert(
				ignore_permissions=True
			)

	frappe.get_doc(
		{
			"doctype": "Workflow",
			"workflow_name": name,
			"document_type": document_type,
			"workflow_state_field": "workflow_state",
			"is_active": 1,
			"send_email_alert": 0,
			"states": [
				{"state": state, "doc_status": str(docstatus), "allow_edit": role}
				for state, docstatus, role, _style in states
			],
			"transitions": [
				{
					"state": source,
					"action": action,
					"next_state": target,
					"allowed": role,
					"allow_self_approval": self_approval,
				}
				for source, action, target, role, self_approval in transitions
			],
		}
	).insert(ignore_permissions=True)
