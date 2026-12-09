frappe.views.calendar["Inspection Work Order"] = {
	field_map: {
		start: "scheduled_start",
		end: "scheduled_end",
		id: "name",
		title: "lead_inspector_name",
		allDay: 0,
	},
	style_map: { Scheduled: "info", "In Progress": "warning", Completed: "success", Reported: "success" },
	filters: [
		{ fieldtype: "Link", fieldname: "lead_inspector", options: "Employee", label: __("Lead Inspector") },
		{ fieldtype: "Link", fieldname: "customer", options: "Customer", label: __("Customer") },
	],
	get_events_method: "inspection.inspection.doctype.inspection_work_order.inspection_work_order.get_events",
};
