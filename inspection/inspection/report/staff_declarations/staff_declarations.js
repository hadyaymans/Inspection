frappe.query_reports["Staff Declarations"] = {
	filters: [
		{ fieldname: "year", label: __("Year"), fieldtype: "Int", default: new Date().getFullYear() },
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "Department" },
		{ fieldname: "pending_only", label: __("Only Those Still Pending"), fieldtype: "Check" },
	],
};
