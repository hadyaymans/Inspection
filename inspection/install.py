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


# Sales picks one when the client declines a quotation (Set as Lost); the field is mandatory there
QUOTATION_LOST_REASONS = (
	"Client postponed the work",
	"Price too high",
	"Chose another inspection body",
	"No response from the client",
	"Schedule not acceptable to the client",
)


def make_phase2_records():
	give_permission("Asset", "Technical Manager", [])  # picks the test equipment when scheduling
	for reason in QUOTATION_LOST_REASONS:
		if not frappe.db.exists("Quotation Lost Reason", reason):
			frappe.get_doc({"doctype": "Quotation Lost Reason", "order_lost_reason": reason}).insert(
				ignore_permissions=True
			)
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


def make_phase4_records():
	"""Purchase request: technical review by the Technical Manager, then the General Manager's approval."""
	for role, rights in {
		"Technical Manager": ("read", "write", "create"),
		"General Manager": ("read", "write", "submit"),
	}.items():
		give_permission("Material Request", role, rights)
	give_permission("Purchase Order", "General Manager", ("read",))
	for role in ("Technical Manager", "General Manager"):  # a purchase request lists items
		give_permission("Item", role, ("read",))
	give_permission("Supplier", "Technical Manager", ("read",))  # picks the calibration lab on a Calibration Record
	give_permission("Asset Category", "Technical Manager", ("read",))  # the Asset form reads it on open (test equipment)
	for role in ("Inspector", "Senior Inspection Engineer"):  # they log faults and checks on test equipment
		give_permission("Asset", role, ("read",))
	make_workflow(
		"Purchase Request Approval",
		"Material Request",
		states=[
			("Draft", 0, "Purchase User", ""),
			("Technical Review", 0, "Technical Manager", "Warning"),
			("GM Approval", 0, "General Manager", "Info"),
			("Approved", 1, "General Manager", "Success"),
			("Rejected", 0, "General Manager", "Danger"),
		],
		transitions=[
			("Draft", "Send for Technical Review", "Technical Review", "Purchase User", 1),
			("Draft", "Send for Technical Review", "Technical Review", "Technical Manager", 1),
			("Technical Review", "Technically Approve", "GM Approval", "Technical Manager", 1),
			("Technical Review", "Send Back", "Draft", "Technical Manager", 1),
			("GM Approval", "Approve", "Approved", "General Manager", 1),
			("GM Approval", "Reject", "Rejected", "General Manager", 1),
			("Rejected", "Send Back", "Draft", "General Manager", 1),
		],
	)


INSPECTOR_APPRAISAL = "Inspector Appraisal"
INSPECTOR_KRAS = {  # key result area -> weight (%)
	"Inspection quality (reports approved without changes)": 30,
	"Reports on time (within the report SLA)": 25,
	"Safety and procedure compliance": 20,
	"Client feedback and complaints": 15,
	"Training and self-development": 10,
}
INSPECTOR_BEHAVIOURS = {"Impartiality and integrity": 40, "Teamwork": 30, "Communication": 30}


def make_phase5_records():
	"""People & competence: training request approval, location check-in, an inspector appraisal template."""
	make_workflow(
		"Training Request Approval",
		"Training Request",
		states=[
			("Draft", 0, "Employee", ""),
			("Pending Approval", 0, "HR Manager", "Warning"),
			("Approved", 1, "HR Manager", "Success"),
			("Rejected", 0, "HR Manager", "Danger"),
		],
		transitions=[
			("Draft", "Send for Approval", "Pending Approval", "Employee", 1),
			("Draft", "Send for Approval", "Pending Approval", "HR User", 1),
			("Draft", "Send for Approval", "Pending Approval", "Technical Manager", 1),
			("Draft", "Send for Approval", "Pending Approval", "Quality Manager", 1),
			("Pending Approval", "Approve", "Approved", "HR Manager", 1),
			("Pending Approval", "Approve", "Approved", "General Manager", 1),
			("Pending Approval", "Reject", "Rejected", "HR Manager", 1),
			("Pending Approval", "Reject", "Rejected", "General Manager", 1),
			("Pending Approval", "Send Back", "Draft", "HR Manager", 1),
			("Rejected", "Send Back", "Draft", "HR Manager", 1),
		],
	)
	# mobile check-in records where the employee was (location only, nobody is refused for distance)
	if not frappe.db.get_single_value("HR Settings", "allow_geolocation_tracking"):
		frappe.db.set_single_value("HR Settings", "allow_geolocation_tracking", 1)
	# the Technical Manager interviews, appraises inspectors and follows their training
	for doctype, rights in {
		"Job Applicant": ("read",),
		"Job Opening": ("read",),
		"Interview": ("read", "write"),
		"Interview Feedback": ("read", "write", "create", "submit"),
		"Training Program": ("read",),
		"Training Event": ("read",),
		"Training Feedback": ("read",),
		"Appraisal": ("read", "write", "create"),
		"Appraisal Cycle": ("read",),
		"Leave Application": ("read",),
	}.items():
		give_permission(doctype, "Technical Manager", rights)
	make_inspector_appraisal_template()


def make_inspector_appraisal_template():
	if frappe.db.exists("Appraisal Template", INSPECTOR_APPRAISAL):
		return
	for kra in INSPECTOR_KRAS:
		if not frappe.db.exists("KRA", kra):
			frappe.get_doc({"doctype": "KRA", "title": kra}).insert(ignore_permissions=True)
	for criteria in INSPECTOR_BEHAVIOURS:
		if not frappe.db.exists("Employee Feedback Criteria", criteria):
			frappe.get_doc({"doctype": "Employee Feedback Criteria", "criteria": criteria}).insert(ignore_permissions=True)
	frappe.get_doc({
		"doctype": "Appraisal Template",
		"template_title": INSPECTOR_APPRAISAL,
		"description": "Yearly appraisal of inspectors. See the Inspector Performance report for the numbers.",
		"goals": [{"key_result_area": k, "per_weightage": w} for k, w in INSPECTOR_KRAS.items()],
		"rating_criteria": [{"criteria": c, "per_weightage": w} for c, w in INSPECTOR_BEHAVIOURS.items()],
	}).insert(ignore_permissions=True)


# Records register: (record, DocType, custodian role, location, years, counted from, disposal). Edited by the
# Quality Manager afterwards; only missing lines are added again.
RECORD_TYPES = [
	("Inspection certificates and reports", "Inspection Certificate", "Technical Manager", "System", 10, "The record date", "Delete electronically"),
	("Inspection records (filled checklists)", "Inspection Record", "Technical Manager", "System", 10, "The record date", "Delete electronically"),
	("Job orders and schedules", "Inspection Work Order", "Technical Manager", "System", 10, "The record date", "Delete electronically"),
	("Inspection requests, quotations and contracts", "Inspection Request", "Sales Manager", "System", 10, "The record date", "Delete electronically"),
	("Controlled documents (obsolete versions)", "Quality Document", "Quality Manager", "System archive", 5, "The document being withdrawn", "Delete electronically"),
	("Document change requests", "Document Change Request", "Quality Manager", "System", 5, "The record date", "Delete electronically"),
	("Complaints and appeals", "Inspection Complaint", "Quality Manager", "System", 5, "The record date", "Delete electronically"),
	("Customer satisfaction surveys", "Customer Satisfaction Survey", "Quality Manager", "System", 5, "The record date", "Delete electronically"),
	("Nonconformity reports", "Nonconformity Report", "Quality Manager", "System", 5, "The record date", "Delete electronically"),
	("Corrective and preventive actions", "Corrective Action", "Quality Manager", "System", 5, "The record date", "Delete electronically"),
	("Calibration records", "Calibration Record", "Technical Manager", "System", 5, "The equipment being retired", "Delete electronically"),
	("Supplier evaluations", "Supplier Evaluation", "Purchase Manager", "System", 5, "The record date", "Delete electronically"),
	("Employee files", "Employee", "HR Manager", "System and HR cabinet", 5, "The employee leaving", "Shred"),
	("Training records", "Training Event", "HR Manager", "System", 5, "The employee leaving", "Delete electronically"),
	("Inspector qualifications, competencies and authorizations", "Inspector Qualification", "Technical Manager", "System", 5, "The employee leaving", "Delete electronically"),
]


def make_phase6_records():
	"""Quality (1): document sign-off and change requests, and the records register."""
	make_workflow(
		"Quality Document Sign-off",
		"Quality Document",
		states=[
			("Draft", 0, "Quality Manager", ""),
			("Prepared", 0, "Quality Manager", "Warning"),
			("Reviewed", 0, "General Manager", "Info"),
			("Approved", 1, "Quality Manager", "Success"),
			("Withdrawn", 2, "Quality Manager", "Danger"),
		],
		transitions=[
			("Draft", "Prepare", "Prepared", "Quality Manager", 1),
			("Draft", "Prepare", "Prepared", "Technical Manager", 1),
			("Draft", "Prepare", "Prepared", "Admin Officer", 1),
			("Prepared", "Review", "Reviewed", "Quality Manager", 0),
			("Prepared", "Review", "Reviewed", "Technical Manager", 0),
			("Prepared", "Send Back", "Draft", "Quality Manager", 1),
			("Prepared", "Send Back", "Draft", "Technical Manager", 1),
			("Reviewed", "Approve", "Approved", "General Manager", 0),
			("Reviewed", "Approve", "Approved", "Quality Manager", 0),
			("Reviewed", "Send Back", "Draft", "General Manager", 1),
			("Reviewed", "Send Back", "Draft", "Quality Manager", 1),
			("Approved", "Withdraw", "Withdrawn", "Quality Manager", 1),
		],
	)
	make_workflow(
		"Document Change Approval",
		"Document Change Request",
		states=[
			("Draft", 0, "Employee", ""),
			("Pending Approval", 0, "Quality Manager", "Warning"),
			("Approved", 1, "Quality Manager", "Success"),
			("Rejected", 0, "Quality Manager", "Danger"),
		],
		transitions=[
			*[("Draft", "Send for Approval", "Pending Approval", role, 1) for role in (
				"Employee", "Technical Manager", "Quality Manager", "Admin Officer", "Senior Inspection Engineer")],
			("Pending Approval", "Approve", "Approved", "Quality Manager", 0),
			("Pending Approval", "Approve", "Approved", "General Manager", 0),
			("Pending Approval", "Reject", "Rejected", "Quality Manager", 1),
			("Pending Approval", "Reject", "Rejected", "General Manager", 1),
			("Pending Approval", "Send Back", "Draft", "Quality Manager", 1),
			("Rejected", "Send Back", "Draft", "Quality Manager", 1),
		],
	)
	make_record_types()


def make_phase7_records():
	"""Quality (2): the yearly audit plan and the management review minutes are prepared by the Quality Manager and
	approved by the General Manager."""
	for name, doctype in (("Internal Audit Plan Approval", "Internal Audit Plan"),
						  ("Management Review Approval", "Management Review")):
		make_workflow(
			name,
			doctype,
			states=[
				("Draft", 0, "Quality Manager", ""),
				("Prepared", 0, "General Manager", "Warning"),
				("Approved", 1, "General Manager", "Success"),
			],
			transitions=[
				("Draft", "Prepare", "Prepared", "Quality Manager", 1),
				("Prepared", "Approve", "Approved", "General Manager", 0),
				("Prepared", "Send Back", "Draft", "General Manager", 1),
				("Prepared", "Send Back", "Draft", "Quality Manager", 1),
			],
		)


PLAN_ROLES = ("General Manager", "Technical Manager", "Quality Manager", "Sales Manager", "Accounts Manager", "HR Manager")


def make_phase8_records():
	# Inspection Sales Analysis reports on Sales Invoice
	give_permission("Sales Invoice", "General Manager", ("read", "report", "print", "export"))
	"""Plans and performance: a head of department prepares a plan and the General Manager approves it; an employee
	sends the day for approval and a manager approves it (the controller checks it is the employee's own manager)."""
	make_workflow(
		"Operational Plan Approval",
		"Operational Plan",
		states=[
			*[("Draft", 0, role, "") for role in PLAN_ROLES],
			("Prepared", 0, "General Manager", "Warning"),
			*[("Approved", 1, role, "Success") for role in PLAN_ROLES],  # reasons for deviation are written later
			("Cancelled", 2, "General Manager", "Danger"),
		],
		transitions=[
			*[("Draft", "Prepare", "Prepared", role, 1) for role in PLAN_ROLES],
			("Prepared", "Approve", "Approved", "General Manager", 1),
			("Prepared", "Send Back", "Draft", "General Manager", 1),
			("Approved", "Cancel", "Cancelled", "General Manager", 1),
		],
	)
	managers = [role for role in PLAN_ROLES if role != "General Manager"]
	make_workflow(
		"Daily Activity Approval",
		"Daily Activity",
		states=[
			("Draft", 0, "Employee", ""),
			*[("Pending Approval", 0, role, "Warning") for role in ("General Manager", *managers)],
			("Approved", 1, "General Manager", "Success"),
			("Cancelled", 2, "General Manager", "Danger"),
		],
		transitions=[
			("Draft", "Send for Approval", "Pending Approval", "Employee", 1),
			("Approved", "Cancel", "Cancelled", "General Manager", 1),  # takes the quantities out of the plans
			*[("Pending Approval", "Approve", "Approved", role, 0) for role in ("General Manager", *managers)],
			*[("Pending Approval", "Send Back", "Draft", role, 0) for role in ("General Manager", *managers)],
		],
	)


def make_record_types():
	for record, doctype, role, location, years, starts, disposal in RECORD_TYPES:
		if frappe.db.exists("Record Type", record) or not frappe.db.exists("Role", role):
			continue
		frappe.get_doc({
			"doctype": "Record Type", "record_name": record,
			"record_doctype": doctype if frappe.db.exists("DocType", doctype) else None,
			"custodian": role, "storage_location": location, "retention_years": years,
			"retention_starts": starts, "disposal_method": disposal,
		}).insert(ignore_permissions=True)


def give_permission(doctype, role, rights):
	"""Add a role's rights on a standard DocType (Custom DocPerm), once."""
	from frappe.permissions import add_permission, update_permission_property

	if not frappe.db.exists("Custom DocPerm", {"parent": doctype, "role": role, "permlevel": 0}):
		add_permission(doctype, role, 0)
	for right in rights:
		update_permission_property(doctype, role, 0, right, 1, validate=False)


def after_migrate():
	make_roles()
	sync_customizations("inspection")  # after_install runs before Frappe's own sync
	add_site_address_type()
	make_iso_clauses()
	set_default_settings()
	make_phase1_records()
	make_phase2_records()
	make_phase4_records()
	make_phase5_records()
	make_phase6_records()
	make_phase7_records()
	make_phase8_records()
	backfill_department_short_codes()
	make_home_dashboard()


def make_home_dashboard():
	"""The Odoo-style dashboard at the top of the Inspection workspace, and Inspection as staff's first page."""
	from inspection.dashboard import install_block, set_home_workspace

	install_block()
	set_home_workspace()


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
	from inspection.doctype_triggers.hr.department.department import department_initials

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
