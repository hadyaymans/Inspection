frappe.query_reports["Sales Target vs Actual"] = {
	filters: [
		{ fieldname: "year", label: __("Year"), fieldtype: "Int", default: new Date().getFullYear() },
		{ fieldname: "plan_type", label: __("Plan Type"), fieldtype: "Select", options: "\nAnnual\nQuarterly\nMonthly\nHalf-Monthly\nWeekly" },
		{ fieldname: "operational_plan", label: __("Plan"), fieldtype: "Link", options: "Operational Plan",
		  get_query: () => ({ filters: { docstatus: 1 } }) },
	],
};
