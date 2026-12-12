frappe.ui.form.on("Customer Satisfaction Survey", {
	refresh(frm) {
		if (frm.doc.result === "Dissatisfied" && !frm.doc.complaint) {
			frm.add_custom_button(__("Complaint"), () =>
				frappe.call({
					method: "inspection.inspection.doctype.customer_satisfaction_survey.customer_satisfaction_survey.make_complaint",
					args: { name: frm.doc.name },
				}).then((r) => frappe.set_route("Form", "Complaint", r.message)),
				__("Create")
			);
		}
	},
});
