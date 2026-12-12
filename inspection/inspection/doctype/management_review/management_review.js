frappe.ui.form.on("Management Review", {
	refresh(frm) {
		if (!frm.is_new() && frm.doc.docstatus === 0) {
			frm.add_custom_button(__("Refresh Data"), () => frm.call("refresh_data").then(() => frm.reload_doc()));
		}
		if (frm.doc.months_since_previous > 12) {
			frm.dashboard.set_headline(
				__("{0} months since the previous review: reviews are due at least every 12 months.", [frm.doc.months_since_previous]),
				"red"
			);
		}
	},
});
