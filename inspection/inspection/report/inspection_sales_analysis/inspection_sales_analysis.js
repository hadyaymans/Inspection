frappe.query_reports["Inspection Sales Analysis"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company",
		  default: frappe.defaults.get_user_default("Company"), reqd: 1 },
		{ fieldname: "from_date", label: __("From"), fieldtype: "Date", default: frappe.datetime.year_start(), reqd: 1 },
		{ fieldname: "to_date", label: __("To"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
		{ fieldname: "group_by", label: __("Group By"), fieldtype: "Select", options: "Service\nCustomer\nMonth", default: "Service" },
		{ fieldname: "order_by", label: __("Order By"), fieldtype: "Select", options: "Profit\nNet Sales", default: "Profit" },
		{ fieldname: "top", label: __("Top"), fieldtype: "Int", description: __("Only the largest N; 0 for all") },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (data && column.fieldname === "profit" && data.profit < 0) return `<span style="color:var(--red-600)">${value}</span>`;
		return value;
	},
};
