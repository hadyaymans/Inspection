frappe.query_reports["Qualified Inspectors"] = {
	filters: [
		{ fieldname: "date", label: __("On Date"), fieldtype: "Date", default: frappe.datetime.get_today() },
		{ fieldname: "equipment_type", label: __("Equipment Type"), fieldtype: "Link", options: "Equipment Type" },
		{ fieldname: "show_expired", label: __("Show expired too"), fieldtype: "Check" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "status" && data) {
			const color = { Qualified: "green", "Expires Soon": "orange", "On Leave": "blue" }[data.status] || "red";
			value = `<span class="indicator-pill ${color}">${value}</span>`;
		}
		return value;
	},
};
