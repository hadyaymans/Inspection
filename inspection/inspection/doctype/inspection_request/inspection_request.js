frappe.ui.form.on("Inspection Request", {
	refresh(frm) {
		if (frm.doc.docstatus !== 1) return;
		if (!frm.doc.quotation) {
			frm.add_custom_button(__("Quotation"), () =>
				frappe.model.open_mapped_doc({
					method: "inspection.inspection.doctype.inspection_request.inspection_request.make_quotation",
					frm,
				}), __("Create"));
		}
		if (frm.doc.sales_order) {
			frm.add_custom_button(__("Job Order"), () =>
				frappe.model.open_mapped_doc({
					method: "inspection.inspection.doctype.inspection_request.inspection_request.make_work_order",
					frm,
				}), __("Create"));
		}
		frm.add_custom_button(__("Change Request"), () =>
			frappe.new_doc("Inspection Change Request", { inspection_request: frm.doc.name }), __("Create"));
	},
});

frappe.ui.form.on("Inspection Request Item", {
	client_equipment(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (row.client_equipment) {
			frappe.db.get_value("Client Equipment", row.client_equipment, "equipment_type").then(({ message }) =>
				frappe.model.set_value(cdt, cdn, "equipment_type", message.equipment_type));
		}
	},
});
