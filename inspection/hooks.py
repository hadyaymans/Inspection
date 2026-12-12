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

doctype_js = {"Address": "doctype_triggers/contacts/address.js"}

# Sign-off applies to every DocType that carries an "Approval Signature" table.
doc_events = {
	"User": {"validate": "inspection.doctype_triggers.core.user.clear_signature_background"},
	"Asset": {"validate": "inspection.doctype_triggers.assets.asset.set_calibration_status"},
	"Address": {"validate": "inspection.doctype_triggers.contacts.address.validate_projects"},
	"Customer": {
		"validate": "inspection.doctype_triggers.selling.customer.validate",
		"on_update": "inspection.doctype_triggers.selling.customer.on_update",
	},
	"Department": {"before_validate": "inspection.doctype_triggers.hr.department.set_short_code"},
	"Quotation": {
		"validate": "inspection.doctype_triggers.selling.quotation.validate",
		"on_submit": "inspection.doctype_triggers.selling.quotation.on_submit",
	},
	"Sales Order": {
		"validate": "inspection.doctype_triggers.selling.sales_order.validate",
		"on_submit": "inspection.doctype_triggers.selling.sales_order.on_submit",
		"on_cancel": "inspection.doctype_triggers.selling.sales_order.on_cancel",
	},
	"Sales Invoice": {
		"validate": "inspection.doctype_triggers.accounting.sales_invoice.validate",
		"on_submit": "inspection.doctype_triggers.accounting.sales_invoice.on_submit",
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
		"inspection.doctype_triggers.assets.asset.refresh_calibration_status",
		"inspection.inspection.doctype.inspection_certificate.inspection_certificate.expire_certificates",
	],
	"hourly": [
		"inspection.inspection.doctype.inspection_work_order.inspection_work_order.flag_late_reports",
	],
}
