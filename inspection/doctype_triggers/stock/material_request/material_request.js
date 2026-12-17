// Material Request: approval buttons for inspection purchase requests (For Inspection) only.
frappe.ui.form.on("Material Request", {
	refresh(frm) {
		if (frm.is_new() || !frm.doc.for_inspection || frm.doc.docstatus !== 0) return;
		const step = frm.doc.inspection_approval_status || "Draft";
		if (!["", "Draft"].includes(step)) frm.disable_save();
		const method = "inspection.doctype_triggers.stock.material_request.material_request.";
		frappe.call({ method: method + "get_actions", args: { name: frm.doc.name } }).then((r) => {
			(r.message || []).forEach((action) =>
				frm.add_custom_button(__(action), () => {
					if (frm.is_dirty()) {
						frappe.msgprint(__("Save the purchase request first."));
						return;
					}
					frappe.call({ method: method + "apply_action", args: { name: frm.doc.name, action }, freeze: true })
						.then(() => frm.reload_doc());
				}, __("Inspection Approval"))
			);
		});
	},
});
