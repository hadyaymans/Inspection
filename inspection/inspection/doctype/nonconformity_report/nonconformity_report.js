frappe.ui.form.on("Nonconformity Report", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.status === "Closed") return;
		if (frm.doc.capa_required && !frm.doc.corrective_action) {
			frm.add_custom_button(__("Corrective Action"), () =>
				frm.call("make_corrective_action").then((r) => frappe.set_route("Form", "Corrective Action", r.message)),
				__("Create")
			);
		}
		if (!frm.doc.capa_required) frm.add_custom_button(__("Close"), () => frm.call("close").then(() => frm.reload_doc()));
	},
});
