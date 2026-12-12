frappe.query_reports["Document Master List"] = {
	filters: [
		{ fieldname: "document_type", label: __("Document Type"), fieldtype: "Select",
		  options: "\nQuality Manual\nPolicy\nProcedure\nWork Instruction\nForm\nExternal Document" },
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "Department" },
		{ fieldname: "status", label: __("Status"), fieldtype: "Select", default: "Current",
		  options: "\nCurrent\nSuperseded\nObsolete\nAll" },
	],
};
