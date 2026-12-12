frappe.query_reports["Risk Matrix"] = {
	filters: [
		{ fieldname: "register_type", label: __("Type"), fieldtype: "Select", options: "\nRisk\nOpportunity", default: "Risk" },
		{ fieldname: "category", label: __("Category"), fieldtype: "Select",
		  options: "\nImpartiality\nConfidentiality\nOperational\nHealth and Safety\nFinancial\nLegal and Compliance\nResources\nOther" },
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "Department" },
		{ fieldname: "include_closed", label: __("Include Closed"), fieldtype: "Check" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		const n = column.fieldname && column.fieldname.match(/^l(\d)$/);
		if (n && data) {
			const score = data["score_" + n[1]];
			const bg = score >= 6 ? "#fde2e1" : score >= 3 ? "#fff1d6" : "#e3f5e6";
			return `<div style="background:${bg};padding:2px 4px">${value || "&nbsp;"}</div>`;
		}
		return value;
	},
};
