frappe.ui.form.on("Inspection Record", {
	refresh(frm) {
		if (frm.doc.certificate) {
			frm.add_custom_button(__("Open Certificate / Report"), () =>
				frappe.set_route("Form", "Inspection Certificate", frm.doc.certificate));
		}
		if (frm.doc.computed_result && frm.doc.result !== frm.doc.computed_result) {
			frm.dashboard.set_headline_alert(
				__("The Technical Manager changed the result from {0} to {1}.", [__(frm.doc.computed_result), __(frm.doc.result)]),
				"orange");
		}
	},
});
