frappe.ui.form.on("Impartiality Committee Meeting", {
	refresh(frm) {
		if (frm.doc.docstatus === 0)
			frm.add_custom_button(__("Get Impartiality Risks"), () => frm.call("get_risks").then(() => frm.dirty()));
	},
});
