frappe.ui.form.on("Internal Audit", {
	refresh(frm) {
		if (frm.doc.docstatus === 0) {
			frm.add_custom_button(__("Get Clauses"), () =>
				frappe.prompt(
					{ fieldname: "clauses", fieldtype: "Data", label: __("Clauses (empty for all)"), description: "7.1, 8.3" },
					(v) => frm.call("get_clauses", { clauses: v.clauses }).then(() => frm.dirty())
				)
			);
		}
		frm.set_query("auditor", () => ({ filters: { status: "Active" } }));
	},
});
