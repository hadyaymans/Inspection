frappe.query_reports["Competency Matrix"] = {
	filters: [{ fieldname: "date", label: __("On Date"), fieldtype: "Date", default: frappe.datetime.get_today() }],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		const color = { A: "green", C: "orange", Q: "blue" }[value];
		return color ? `<span class="indicator-pill ${color}">${value}</span>` : value;
	},
};
