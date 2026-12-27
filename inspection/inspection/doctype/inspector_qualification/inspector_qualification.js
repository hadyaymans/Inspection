frappe.ui.form.on("Inspector Qualification", {
	setup(frm) {
		inspection.type_picker(frm);
		frm.set_query("supervisor", () => ({ filters: { status: "Active" } }));
		frm.set_query("training_event", "orientation", () => ({ filters: { event_status: "Completed" } }));
	},
	refresh(frm) {
		if (frm.doc.docstatus === 1 && frm.doc.status === "Qualified") {
			frm.add_custom_button(__("Issue Authorization"), () => {
				frappe.model.with_doctype("Inspector Authorization", () => {
					const auth = frappe.model.get_new_doc("Inspector Authorization");
					auth.employee = frm.doc.employee;
					auth.employee_name = frm.doc.employee_name;
					auth.inspector_category = frm.doc.inspector_category;
					(frm.doc.scope || []).forEach((s) => {
						const row = frappe.model.add_child(auth, "scope");
						Object.assign(row, { equipment_type: s.equipment_type, inspection_method: s.inspection_method,
							inspection_type: s.inspection_type });
					});
					frappe.set_route("Form", "Inspector Authorization", auth.name);
				});
			});
		}
	},
});
