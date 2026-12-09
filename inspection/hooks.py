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

# Sign-off applies to every DocType that carries an "Approval Signature" table.
doc_events = {
	"User": {"validate": "inspection.doctype_triggers.core.user.clear_signature_background"},
	"Asset": {"validate": "inspection.doctype_triggers.assets.asset.set_calibration_status"},
	"Address": {"validate": "inspection.doctype_triggers.contacts.address.set_project_code"},
	"Customer": {"on_update": "inspection.doctype_triggers.selling.customer.push_project_code"},
	"Department": {"before_validate": "inspection.doctype_triggers.hr.department.set_short_code"},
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
	],
}
