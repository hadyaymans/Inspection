frappe.ui.form.on("Inspection Checklist Template", {
	refresh(frm) {
		if (frm.doc.docstatus === 1 && frm.doc.is_current) {
			frm.add_custom_button(__("New Version"), () => frm.copy_doc());
		}
	},
});

frappe.ui.form.on("Inspection Checklist Template", "setup", (frm) => {
	frm.set_query("inspection_procedure", () => ({ filters: { docstatus: 1, is_current: 1 } }));
});
