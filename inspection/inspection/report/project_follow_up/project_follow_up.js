frappe.query_reports["Project Follow-up"] = {
	filters: [
		{ fieldname: "customer", label: __("Customer"), fieldtype: "Link", options: "Customer", reqd: 1 },
		{ fieldname: "project", label: __("Project Code"), fieldtype: "Data" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "status" && data) {
			const color = { "In order": "green", "Due soon": "orange", "Overdue": "red",
				"Defective — re-inspection needed": "red" }[data.status] || "gray";
			value = `<span class="indicator-pill ${color}">${value}</span>`;
		}
		return value;
	},
};
