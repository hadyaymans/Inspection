frappe.ui.form.on("Inspection Procedure", {
	refresh(frm) {
		if (frm.doc.docstatus === 1 && frm.doc.is_current) {
			frm.add_custom_button(__("New Version"), () => frm.copy_doc());
		}
	},
});
