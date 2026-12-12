frappe.ui.form.on("Surprise Visit", {
	refresh(frm) {
		if (!frm.is_new() && frm.doc.result === "Unsatisfactory" && !frm.doc.nonconformity) {
			frm.add_custom_button(__("Raise Nonconformity"), () =>
				frm.call("raise_nonconformity").then((r) => frappe.set_route("Form", "Nonconformity Report", r.message))
			);
		}
	},
	job_order(frm) {
		if (frm.doc.job_order)
			frappe.db.get_value("Inspection Work Order", frm.doc.job_order, "lead_inspector").then((r) =>
				frm.set_value("inspector", r.message.lead_inspector)
			);
	},
});
