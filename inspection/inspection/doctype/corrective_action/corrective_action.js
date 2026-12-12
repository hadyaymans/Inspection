frappe.ui.form.on("Corrective Action", {
	refresh(frm) {
		if (frm.doc.status === "Not Effective" && !frm.doc.next_action) {
			frm.add_custom_button(__("Follow-on Action"), () =>
				frm.call("make_follow_on_action").then((r) => frappe.set_route("Form", "Corrective Action", r.message)),
				__("Create")
			);
		}
	},
});
