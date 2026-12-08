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
	"Asset": {"validate": "inspection.masters.set_calibration_status"},
	"*": {
		"validate": "inspection.approvals.stamp",
		"before_update_after_submit": "inspection.approvals.stamp",
		"before_cancel": "inspection.approvals.stamp",
	}
}

scheduler_events = {
	"daily": [
		"inspection.approvals.sync_all_delegations",
		"inspection.masters.competency_expiry_alerts",
		"inspection.masters.refresh_calibration_status",
	],
}
