// ERPNext writes the document's employee_name after any Employee link holding the same value as the field,
// so a supervisor or approver was shown with the name of the employee the document is about.
$(document).on("app_ready", () => {
	const erpnext_formatter = frappe.form.link_formatters["Employee"];
	if (!erpnext_formatter) return;
	frappe.form.link_formatters["Employee"] = (value, doc, df) =>
		df && df.fieldname !== "employee" ? value : erpnext_formatter(value, doc, df);
});
