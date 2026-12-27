app_name = "inspection"
app_title = "Inspection Management"
app_publisher = "Inspection Team"
app_description = "Inspection management workflows and records"
app_email = "inspection@example.com"
app_license = "MIT"

required_apps = ["erpnext", "hrms"]

add_to_apps_screen = [
	{
		"name": app_name,
		"logo": "/assets/inspection/images/inspection-logo.svg",
		"title": app_title,
		"route": "/desk/inspection",
	}
]

after_install = "inspection.install.after_install"
after_migrate = "inspection.install.after_migrate"

# Phase 7: unread policies and the yearly declaration are asked for after login
app_include_js = ["/assets/inspection/js/login_prompts.js", "/assets/inspection/js/employee_link.js", "/assets/inspection/js/inspection_types.js"]
extend_bootinfo = "inspection.inspection.doctype.policy_acknowledgement.policy_acknowledgement.extend_bootinfo"

doctype_js = {
	"Address": "doctype_triggers/contacts/address/address.js",
	"Asset": "doctype_triggers/assets/asset/asset.js",
	"Customer": "doctype_triggers/selling/customer/customer.js",
	"Material Request": "doctype_triggers/stock/material_request/material_request.js",
}

# Client portal (phase 3): clients land on /client after signing in
role_home_page = {"Inspection Client": "client"}
portal_menu_items = [{"title": "Inspection Portal", "route": "/client", "role": "Inspection Client"}]

override_doctype_dashboards = {"Asset": "inspection.doctype_triggers.assets.asset.asset.get_dashboard_data"}

# Sign-off applies to every DocType that carries an "Approval Signature" table.
permission_query_conditions = {
	"Inspection Work Order": "inspection.inspection.doctype.inspection_work_order.inspection_work_order.get_permission_query_conditions",
	"Inspection Record": "inspection.inspection.doctype.inspection_record.inspection_record.get_permission_query_conditions",
}
has_permission = {
	"Inspection Work Order": "inspection.inspection.doctype.inspection_work_order.inspection_work_order.has_permission",
	"Inspection Record": "inspection.inspection.doctype.inspection_record.inspection_record.has_permission",
}

# ksa_compliance asks for the ZATCA status of unsaved invoices too, which shows "Not found" on every new invoice
override_whitelisted_methods = {
	"ksa_compliance.ksa_compliance.doctype.sales_invoice_additional_fields.sales_invoice_additional_fields.get_zatca_integration_status":
		"inspection.doctype_triggers.accounting.sales_invoice.sales_invoice.zatca_integration_status",
}

doc_events = {
	"User": {
		"validate": "inspection.doctype_triggers.core.user.user.clear_signature_background",
		"on_update": "inspection.doctype_triggers.core.user.user.set_home_workspace",
	},
	"Asset": {"validate": "inspection.doctype_triggers.assets.asset.asset.set_calibration_status"},
	"Address": {"validate": "inspection.doctype_triggers.contacts.address.address.validate_projects"},
	"Customer": {
		"validate": "inspection.doctype_triggers.selling.customer.customer.validate",
		"on_update": "inspection.doctype_triggers.selling.customer.customer.on_update",
	},
	"Department": {"before_validate": "inspection.doctype_triggers.hr.department.department.set_short_code"},
	"Training Event": {
		"on_update": "inspection.doctype_triggers.hr.training_event.training_event.on_update",
		"on_submit": "inspection.doctype_triggers.hr.training_event.training_event.on_update",
		"on_update_after_submit": "inspection.doctype_triggers.hr.training_event.training_event.on_update",
		"on_cancel": "inspection.doctype_triggers.hr.training_event.training_event.on_update",
	},
	"Quotation": {
		"validate": "inspection.doctype_triggers.selling.quotation.quotation.validate",
		"on_submit": "inspection.doctype_triggers.selling.quotation.quotation.on_submit",
	},
	"Sales Order": {
		"validate": "inspection.doctype_triggers.selling.sales_order.sales_order.validate",
		"on_submit": "inspection.doctype_triggers.selling.sales_order.sales_order.on_submit",
		"on_cancel": "inspection.doctype_triggers.selling.sales_order.sales_order.on_cancel",
	},
	"Purchase Order": {"validate": "inspection.doctype_triggers.buying.purchase_order.purchase_order.validate"},
	"Purchase Receipt": {
		"validate": "inspection.doctype_triggers.buying.purchase_receipt.purchase_receipt.validate",
		"before_submit": "inspection.doctype_triggers.buying.purchase_receipt.purchase_receipt.before_submit",
	},
	"Material Request": {
		"validate": "inspection.doctype_triggers.stock.material_request.material_request.validate",
		"before_submit": "inspection.doctype_triggers.stock.material_request.material_request.before_submit",
	},
	"Sales Invoice": {
		"validate": "inspection.doctype_triggers.accounting.sales_invoice.sales_invoice.validate",
		"on_submit": "inspection.doctype_triggers.accounting.sales_invoice.sales_invoice.on_submit",
	},
	"*": {
		"validate": "inspection.inspection.doctype.approval_signature.approval_signature.stamp",
		"before_update_after_submit": "inspection.inspection.doctype.approval_signature.approval_signature.stamp",
		"before_cancel": "inspection.inspection.doctype.approval_signature.approval_signature.stamp",
	}
}

scheduler_events = {
	"daily": [
		"inspection.inspection.doctype.approval_delegation.approval_delegation.sync_all_delegations",
		"inspection.inspection.doctype.inspector_competency.inspector_competency.competency_expiry_alerts",
		"inspection.inspection.doctype.inspector_authorization.inspector_authorization.authorization_expiry_alerts",
		"inspection.doctype_triggers.assets.asset.asset.refresh_calibration_status",
		"inspection.inspection.doctype.inspection_certificate.inspection_certificate.expire_certificates",
		"inspection.portal.send_expiry_reminders",
		"inspection.doctype_triggers.buying.supplier.supplier.evaluation_reminders",
		"inspection.inspection.doctype.capability_review.capability_review.review_reminder",
		"inspection.inspection.doctype.quality_document.quality_document.review_reminders",
		"inspection.inspection.doctype.corrective_action.corrective_action.overdue_alerts",
		"inspection.inspection.doctype.management_review.management_review.due_alerts",
		"inspection.inspection.doctype.risk.risk.indicator_reminders",
		"inspection.inspection.doctype.impartiality_declaration.impartiality_declaration.yearly_reminders",
		"inspection.inspection.doctype.company_registration.company_registration.expiry_alerts",
		"inspection.inspection.doctype.operational_plan.operational_plan.refresh_all",
	],
	"hourly": [
		"inspection.inspection.doctype.inspection_work_order.inspection_work_order.flag_late_reports",
	],
}
