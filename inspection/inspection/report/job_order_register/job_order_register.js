frappe.query_reports["Job Order Register"] = {
	filters: [
		{ fieldname: "from_date", label: __("From"), fieldtype: "Date" },
		{ fieldname: "customer", label: __("Customer"), fieldtype: "Link", options: "Customer" },
		{ fieldname: "lead_inspector", label: __("Lead Inspector"), fieldtype: "Link", options: "Employee" },
		{ fieldname: "status", label: __("Status"), fieldtype: "Select",
		  options: "\nDraft\nScheduled\nIn Progress\nCompleted\nReported\nCancelled" },
	],
};
