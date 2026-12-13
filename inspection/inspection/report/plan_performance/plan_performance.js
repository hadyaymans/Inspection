frappe.query_reports["Plan Performance"] = {
	filters: [
		{ fieldname: "year", label: __("Year"), fieldtype: "Int", default: new Date().getFullYear() },
		{ fieldname: "plan_type", label: __("Plan Type"), fieldtype: "Select", options: "\nAnnual\nQuarterly\nMonthly\nHalf-Monthly\nWeekly" },
		{ fieldname: "operational_plan", label: __("Plan"), fieldtype: "Link", options: "Operational Plan",
		  get_query: () => ({ filters: { docstatus: 1 } }) },
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "Department" },
		{ fieldname: "measure", label: __("Measured By"), fieldtype: "Select", options: "\nDaily Activities\nInvoiced Amount\nCertificates Issued" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (data && column.fieldname === "deviation" && data.deviation < 0) return `<span style="color:var(--red-600)">${value}</span>`;
		return value;
	},
	tree: false,
};
