frappe.ui.form.on("Client Equipment", {
	setup(frm) {
		frm.set_query("customer_site", () => ({ filters: { customer: frm.doc.customer, disabled: 0 } }));
	},
	equipment_type(frm) {
		if (!frm.doc.equipment_type) return;
		frappe.call({
			method: "inspection.inspection.doctype.client_equipment.client_equipment.get_attribute_rows",
			args: { equipment_type: frm.doc.equipment_type },
			callback(r) {
				const old = Object.fromEntries((frm.doc.attributes || []).map((a) => [a.attribute_key, a.value]));
				frm.clear_table("attributes");
				(r.message || []).forEach((a) => frm.add_child("attributes", { ...a, value: old[a.attribute_key] }));
				frm.refresh_field("attributes");
			},
		});
	},
});
