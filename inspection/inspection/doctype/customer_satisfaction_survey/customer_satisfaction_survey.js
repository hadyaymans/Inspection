frappe.ui.form.on("Customer Satisfaction Survey", {
	onload(frm) {
		// a new survey starts with the five questions, ready to score (empty rows left by the grid are replaced)
		if (!frm.is_new() || (frm.doc.answers || []).some((r) => r.question)) return;
		frappe.xcall("inspection.inspection.doctype.customer_satisfaction_survey.customer_satisfaction_survey.get_questions")
			.then((questions) => {
				frm.clear_table("answers");
				questions.forEach((question) => frm.add_child("answers", { question }));
				frm.refresh_field("answers");
			});
	},

	refresh(frm) {
		if (frm.doc.result === "Dissatisfied" && !frm.doc.complaint) {
			frm.add_custom_button(__("Complaint"), () =>
				frappe.call({
					method: "inspection.inspection.doctype.customer_satisfaction_survey.customer_satisfaction_survey.make_complaint",
					args: { name: frm.doc.name },
				}).then((r) => frappe.set_route("Form", "Inspection Complaint", r.message)),
				__("Create")
			);
		}
	},
});
