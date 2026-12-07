app_name = "inspection"
app_title = "Inspection Management"
app_publisher = "Inspection Team"
app_description = "Inspection management workflows and records"
app_email = "inspection@example.com"
app_license = "MIT"

# Candidate integration configuration below is retained for design review but is inactive
# until its target DocTypes, controllers, routes, and policy decisions are implemented.

# Includes in <head>
# ------------------
# app_include_css = "/assets/inspection/css/inspection.css"
# app_include_js = "/assets/inspection/js/inspection.js"

# Includes in desk
# ----------------
# app_include_css = "/assets/inspection/css/inspection.css"
# app_include_js = "/assets/inspection/js/inspection.js"

# Website user interface
# ----------------------
# web_include_css = "/assets/inspection/css/inspection.css"
# web_include_js = "/assets/inspection/js/inspection.js"

# Home Pages
# ----------
# home_page = "login"
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------
# website_generators = ["Web Page"]

# Jinja
# -----
# jinja = {
# 	"methods": "inspection.utils.jinja_methods",
# 	"filters": "inspection.utils.jinja_filters"
# }

# Installation
# ------------
# before_install = "inspection.install.before_install"
candidate_after_install = "inspection.install.after_install"

# Uninstallation
# --------------
# before_uninstall = "inspection.uninstall.before_uninstall"
# after_uninstall = "inspection.uninstall.after_uninstall"

# Integration Setup
# -----------------
# before_app_install = "inspection.utils.before_app_install"
# after_app_install = "inspection.utils.after_app_install"

# Desk Notifications
# ------------------
# notification_config = "inspection.notifications.get_notification_config"

# Permissions
# -----------
candidate_permission_query_conditions = {
	"Inspection Service Order": "inspection.inspection.doctype.inspection_service_order.inspection_service_order.get_permission_query_conditions",
	"Inspection Work Order": "inspection.inspection.doctype.inspection_work_order.inspection_work_order.get_permission_query_conditions",
	"Inspection Checklist": "inspection.inspection.doctype.inspection_checklist.inspection_checklist.get_permission_query_conditions",
	"Inspection Certificate": "inspection.inspection.doctype.inspection_certificate.inspection_certificate.get_permission_query_conditions",
	"Inspection Report": "inspection.inspection.doctype.inspection_report.inspection_report.get_permission_query_conditions",
}

candidate_has_permission = {
	"Inspection Service Order": "inspection.inspection.doctype.inspection_service_order.inspection_service_order.has_permission",
	"Inspection Work Order": "inspection.inspection.doctype.inspection_work_order.inspection_work_order.has_permission",
	"Inspection Checklist": "inspection.inspection.doctype.inspection_checklist.inspection_checklist.has_permission",
	"Inspection Certificate": "inspection.inspection.doctype.inspection_certificate.inspection_certificate.has_permission",
	"Inspection Report": "inspection.inspection.doctype.inspection_report.inspection_report.has_permission",
}

# DocType Class
# ---------------
candidate_override_doctype_class = {
	"Inspection Service Order": "inspection.inspection.doctype.inspection_service_order.inspection_service_order.InspectionServiceOrder",
	"Inspection Work Order": "inspection.inspection.doctype.inspection_work_order.inspection_work_order.InspectionWorkOrder",
	"Inspection Checklist": "inspection.inspection.doctype.inspection_checklist.inspection_checklist.InspectionChecklist",
	"Inspection Checklist Template": "inspection.inspection.doctype.inspection_checklist_template.inspection_checklist_template.InspectionChecklistTemplate",
	"Inspection Certificate": "inspection.inspection.doctype.inspection_certificate.inspection_certificate.InspectionCertificate",
	"Inspection Report": "inspection.inspection.doctype.inspection_report.inspection_report.InspectionReport",
	"Resource Availability Verification": "inspection.inspection.doctype.resource_availability_verification.resource_availability_verification.ResourceAvailabilityVerification",
	"Inspection Schedule Log": "inspection.inspection.doctype.inspection_schedule_log.inspection_schedule_log.InspectionScheduleLog",
	"Engineer Inspection Report": "inspection.inspection.doctype.engineer_inspection_report.engineer_inspection_report.EngineerInspectionReport",
	"Client Order Change Request": "inspection.inspection.doctype.client_order_change_request.client_order_change_request.ClientOrderChangeRequest",
	"Inspection Procedure": "inspection.inspection.doctype.inspection_procedure.inspection_procedure.InspectionProcedure",
	"Complaint Appeal": "inspection.inspection.doctype.complaint_appeal.complaint_appeal.ComplaintAppeal",
	"Corrective Preventive Action": "inspection.inspection.doctype.corrective_preventive_action.corrective_preventive_action.CorrectivePreventiveAction",
	"Impartiality Risk Register": "inspection.inspection.doctype.impartiality_risk_register.impartiality_risk_register.ImpartialityRiskRegister",
	"Inspector Authorization": "inspection.inspection.doctype.inspector_authorization.inspector_authorization.InspectorAuthorization",
	"Inspector Qualification": "inspection.inspection.doctype.inspector_qualification.inspector_qualification.InspectorQualification",
	"Inspection Activity": "inspection.inspection.doctype.inspection_activity.inspection_activity.InspectionActivity",
	"Operational Plan": "inspection.inspection.doctype.operational_plan.operational_plan.OperationalPlan",
}

# Document Events
# ---------------
candidate_doc_events = {
	"Inspection Service Order": {
		"on_submit": "inspection.inspection.doctype.inspection_service_order.inspection_service_order.on_submit",
		"on_cancel": "inspection.inspection.doctype.inspection_service_order.inspection_service_order.on_cancel",
	},
	"Inspection Work Order": {
		"on_submit": "inspection.inspection.doctype.inspection_work_order.inspection_work_order.on_submit",
		"on_update": "inspection.inspection.doctype.inspection_work_order.inspection_work_order.on_update",
	},
	"Inspection Checklist": {
		"on_submit": "inspection.inspection.doctype.inspection_checklist.inspection_checklist.on_submit",
		"validate": "inspection.inspection.doctype.inspection_checklist.inspection_checklist.validate",
	},
	"Inspection Certificate": {
		"on_submit": "inspection.inspection.doctype.inspection_certificate.inspection_certificate.on_submit",
		"before_insert": "inspection.inspection.doctype.inspection_certificate.inspection_certificate.before_insert",
	},
	"Inspection Report": {
		"on_submit": "inspection.inspection.doctype.inspection_report.inspection_report.on_submit",
		"before_insert": "inspection.inspection.doctype.inspection_report.inspection_report.before_insert",
	},
	"Corrective Preventive Action": {
		"on_submit": "inspection.inspection.doctype.corrective_preventive_action.corrective_preventive_action.on_submit",
	},
	"Complaint Appeal": {
		"on_submit": "inspection.inspection.doctype.complaint_appeal.complaint_appeal.on_submit",
	},
	"Inspector Authorization": {
		"on_submit": "inspection.inspection.doctype.inspector_authorization.inspector_authorization.on_submit",
	},
	"Resource Availability Verification": {
		"on_submit": "inspection.inspection.doctype.resource_availability_verification.resource_availability_verification.on_submit",
	},
}

# Scheduled Tasks
# ---------------
# candidate_scheduler_events = {
# 	"daily": [
# 		"inspection.inspection.tasks.daily.send_calibration_expiry_alerts",
# 		"inspection.inspection.tasks.daily.send_certificate_expiry_alerts",
# 		"inspection.inspection.tasks.daily.send_pending_approval_reminders",
# 	],
# 	"weekly": [
# 		"inspection.inspection.tasks.weekly.generate_resource_verification_reminder",
# 		"inspection.inspection.tasks.weekly.update_supplier_certification_status",
# 	],
# 	"monthly": [
# 		"inspection.inspection.tasks.monthly.generate_monthly_performance_reports",
# 		"inspection.inspection.tasks.monthly.backup_quality_records",
# 	],
# }

# Testing
# -------
# before_tests = "inspection.install.before_tests"

# Overriding Methods
# ------------------------------
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.notification_log.notification_log.get_notification_logs": "inspection.inspection.overrides.get_notification_logs"
# }

# Fixtures
# --------
candidate_fixtures = [
	{"dt": "Custom Field", "filters": [["module", "=", "Inspection"]]},
	{"dt": "Property Setter", "filters": [["module", "=", "Inspection"]]},
	{"dt": "Workflow", "filters": [["module", "=", "Inspection"]]},
	{"dt": "Workflow State", "filters": [["module", "=", "Inspection"]]},
	{"dt": "Workflow Action", "filters": [["module", "=", "Inspection"]]},
	{"dt": "Role", "filters": [["name", "in", ["Inspection Manager", "Technical Manager", "Quality Manager", "Inspector", "Sales User", "Client User", "Subcontractor User"]]]},
	{"dt": "Role Profile", "filters": [["name", "in", ["Inspection Manager", "Technical Manager", "Quality Manager", "Inspector", "Sales User"]]]},
	{"dt": "Numbering Series", "filters": [["name", "in", ["CERT-.YYYY.-.####", "RPT-.YYYY.-.####", "ISO-.YYYY.-.####", "IWO-.YYYY.-.####", "CR-.#", "AUTH-.YYYY.-.####", "CAPA-.#"]]]},
]

# Website
# -------
candidate_website_route_rules = [
	{"from_route": "/verify/<path:name>", "to_route": "inspection.portal.verify_certificate"},
	{"from_route": "/client/certificates", "to_route": "inspection.portal.client_certificates"},
	{"from_route": "/client/service-request", "to_route": "inspection.portal.client_service_request"},
]

# API
# ---
# api_endpoints = [
# 	{"method": "GET", "path": "/api/inspection/mobile/sync", "handler": "inspection.inspection.api.mobile.get_offline_data"},
# 	{"method": "POST", "path": "/api/inspection/mobile/sync", "handler": "inspection.inspection.api.mobile.sync_offline_data"},
# ]

# Custom Fields for Standard DocTypes
candidate_custom_fields = {
	"Employee": [
		{"fieldname": "inspector_grade", "label": "Inspector Grade", "fieldtype": "Select", "options": "Trainee\nJunior\nSenior\nPrincipal\nChief", "insert_after": "designation"},
		{"fieldname": "inspector_authorization", "label": "Authorization No", "fieldtype": "Link", "options": "Inspector Authorization", "insert_after": "inspector_grade", "read_only": 1},
		{"fieldname": "authorization_expiry", "label": "Authorization Expiry", "fieldtype": "Date", "insert_after": "inspector_authorization", "read_only": 1},
		{"fieldname": "specializations", "label": "Specializations", "fieldtype": "Table MultiSelect", "options": "Equipment Type", "insert_after": "authorization_expiry"},
	],
	"Asset": [
		{"fieldname": "equipment_id_no", "label": "Equipment ID No.", "fieldtype": "Data", "insert_after": "asset_name", "unique": 1},
		{"fieldname": "calibration_due_date", "label": "Calibration Due Date", "fieldtype": "Date", "insert_after": "available_for_use_date"},
		{"fieldname": "calibration_status", "label": "Calibration Status", "fieldtype": "Select", "options": "Valid\nDue Soon\nExpired\nNot Required", "insert_after": "calibration_due_date"},
		{"fieldname": "access_control_list", "label": "Authorized Users", "fieldtype": "Table", "options": "Asset Authorized User", "insert_after": "calibration_status"},
		{"fieldname": "software_details", "label": "Software Details", "fieldtype": "Table", "options": "Asset Software Detail", "insert_after": "access_control_list"},
		{"fieldname": "storage_conditions", "label": "Storage Conditions", "fieldtype": "Text", "insert_after": "software_details"},
	],
	"Supplier": [
		{"fieldname": "is_subcontractor", "label": "Is Subcontractor", "fieldtype": "Check", "insert_after": "supplier_group"},
		{"fieldname": "subcontractor_profile", "label": "Subcontractor Profile", "fieldtype": "Table", "options": "Subcontractor Profile", "insert_after": "is_subcontractor", "depends_on": "eval:doc.is_subcontractor"},
		{"fieldname": "iso_certifications", "label": "ISO Certifications", "fieldtype": "Table", "options": "Supplier ISO Certification", "insert_after": "subcontractor_profile"},
		{"fieldname": "evaluation_score", "label": "Evaluation Score", "fieldtype": "Float", "insert_after": "iso_certifications"},
		{"fieldname": "supplier_grade", "label": "Supplier Grade", "fieldtype": "Select", "options": "Grade A (80-100%)\nGrade B (65-80%)\nRejected (<65%)", "insert_after": "evaluation_score"},
	],
	"Customer": [
		{"fieldname": "client_type", "label": "Client Type", "fieldtype": "Select", "options": "Direct\nSubcontractor\nGovernment\nInternal", "insert_after": "customer_group"},
		{"fieldname": "preferred_inspectors", "label": "Preferred Inspectors", "fieldtype": "Table MultiSelect", "options": "Employee", "insert_after": "client_type"},
		{"fieldname": "site_locations", "label": "Site Locations", "fieldtype": "Table", "options": "Customer Site Location", "insert_after": "preferred_inspectors"},
		{"fieldname": "contract_terms", "label": "Contract Terms", "fieldtype": "Text Editor", "insert_after": "site_locations"},
	],
	"Item": [
		{"fieldname": "is_inspection_service", "label": "Is Inspection Service", "fieldtype": "Check", "insert_after": "is_stock_item"},
		{"fieldname": "equipment_type", "label": "Equipment Type", "fieldtype": "Link", "options": "Equipment Type", "insert_after": "is_inspection_service", "depends_on": "eval:doc.is_inspection_service"},
		{"fieldname": "reference_standard", "label": "Reference Standard", "fieldtype": "Link", "options": "Reference Standard", "insert_after": "equipment_type"},
		{"fieldname": "inspection_method", "label": "Inspection Method", "fieldtype": "Link", "options": "Inspection Method", "insert_after": "reference_standard"},
		{"fieldname": "base_price", "label": "Base Price", "fieldtype": "Currency", "insert_after": "inspection_method"},
	],
	"Quotation": [
		{"fieldname": "inspection_service_order", "label": "Inspection Service Order", "fieldtype": "Link", "options": "Inspection Service Order", "insert_after": "party_name"},
		{"fieldname": "validity_days", "label": "Validity (Days)", "fieldtype": "Int", "default": "30", "insert_after": "inspection_service_order"},
		{"fieldname": "terms_conditions_template", "label": "Terms & Conditions Template", "fieldtype": "Link", "options": "Terms and Conditions", "insert_after": "validity_days"},
		{"fieldname": "subcontracted_items", "label": "Subcontracted Items", "fieldtype": "Table", "options": "Quotation Subcontracted Item", "insert_after": "terms_conditions_template"},
	],
	"Work Order": [
		{"fieldname": "inspection_service_order", "label": "Inspection Service Order", "fieldtype": "Link", "options": "Inspection Service Order", "insert_after": "production_item"},
		{"fieldname": "checklist_template", "label": "Checklist Template", "fieldtype": "Link", "options": "Inspection Checklist Template", "insert_after": "inspection_service_order"},
		{"fieldname": "team", "label": "Inspection Team", "fieldtype": "Table", "options": "Work Order Team", "insert_after": "checklist_template"},
		{"fieldname": "client_approval", "label": "Client Approval", "fieldtype": "Table", "options": "Client Approval", "insert_after": "team"},
	],
	"Project": [
		{"fieldname": "inspection_type", "label": "Inspection Type", "fieldtype": "Select", "options": "Initial\nIn-Service\nMajor\nType Examination\nDesign Review", "insert_after": "project_type"},
		{"fieldname": "client_po", "label": "Client PO", "fieldtype": "Data", "insert_after": "inspection_type"},
		{"fieldname": "technical_manager", "label": "Technical Manager", "fieldtype": "Link", "options": "Employee", "insert_after": "client_po"},
	],
	"Timesheet": [
		{"fieldname": "inspection_work_order", "label": "Inspection Work Order", "fieldtype": "Link", "options": "Inspection Work Order", "insert_after": "project"},
		{"fieldname": "activity_type", "label": "Activity Type", "fieldtype": "Select", "options": "Inspection\nTravel\nReport Writing\nAdmin", "insert_after": "inspection_work_order"},
		{"fieldname": "location", "label": "Location", "fieldtype": "Data", "insert_after": "activity_type"},
	],
	"Training Program": [
		{"fieldname": "equipment_type", "label": "Equipment Type", "fieldtype": "Link", "options": "Equipment Type", "insert_after": "training_program_name"},
		{"fieldname": "certification_level", "label": "Certification Level", "fieldtype": "Select", "options": "Level 1\nLevel 2\nLevel 3\nAwareness", "insert_after": "equipment_type"},
		{"fieldname": "refresher_frequency", "label": "Refresher Frequency (Months)", "fieldtype": "Int", "insert_after": "certification_level"},
	],
	"Quality Procedure": [
		{"fieldname": "equipment_type", "label": "Equipment Type", "fieldtype": "Link", "options": "Equipment Type", "insert_after": "procedure_name"},
		{"fieldname": "linked_checklist_templates", "label": "Linked Checklist Templates", "fieldtype": "Table", "options": "Procedure Checklist Template", "insert_after": "equipment_type"},
		{"fieldname": "iso_clause", "label": "ISO Clause", "fieldtype": "Select", "options": "4.1\n4.2\n5.1\n5.2\n6.1\n6.2\n7.1\n7.2\n8.1\n8.2\n8.3\n8.4\n8.5\n8.6\n8.7\n8.8", "insert_after": "linked_checklist_templates"},
	],
	"Non Conformance": [
		{"fieldname": "inspection_checklist", "label": "Inspection Checklist", "fieldtype": "Link", "options": "Inspection Checklist", "insert_after": "nc_date"},
		{"fieldname": "equipment", "label": "Equipment", "fieldtype": "Link", "options": "Asset", "insert_after": "inspection_checklist"},
		{"fieldname": "inspector", "label": "Inspector", "fieldtype": "Link", "options": "Employee", "insert_after": "equipment"},
		{"fieldname": "severity", "label": "Severity", "fieldtype": "Select", "options": "Minor\nModerate\nMajor", "insert_after": "inspector"},
	],
	"Audit": [
		{"fieldname": "audit_type", "label": "Audit Type", "fieldtype": "Select", "options": "Internal\nExternal\nSupplier\nProcess", "insert_after": "audit_date"},
		{"fieldname": "iso_clauses", "label": "ISO Clauses", "fieldtype": "Table", "options": "Audit ISO Clause", "insert_after": "audit_type"},
		{"fieldname": "checklist_template", "label": "Checklist Template", "fieldtype": "Link", "options": "Inspection Checklist Template", "insert_after": "iso_clauses"},
	],
}

# Override standard doctypes
candidate_override_doctype_dashboard = {
	"Inspection Service Order": "inspection.inspection.dashboard.inspection_service_order.get_dashboard_data",
	"Inspection Work Order": "inspection.inspection.dashboard.inspection_work_order.get_dashboard_data",
	"Inspection Checklist": "inspection.inspection.dashboard.inspection_checklist.get_dashboard_data",
	"Employee": "inspection.inspection.dashboard.employee.get_inspector_dashboard_data",
	"Customer": "inspection.inspection.dashboard.customer.get_client_dashboard_data",
}

# Portal Menu
candidate_portal_menu_items = [
	{"title": "My Certificates", "route": "/client/certificates", "role": "Client User"},
	{"title": "New Service Request", "route": "/client/service-request", "role": "Client User"},
	{"title": "My Feedback", "route": "/client/feedback", "role": "Client User"},
]

# Whitelisted API Methods for Mobile
# allow_guest = True methods for public verification
allow_guest = True
