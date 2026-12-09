frappe.ui.form.on("Client Equipment", {
	setup(frm) {
		frm.set_query("site_address", () => ({
			query: "frappe.contacts.doctype.address.address.address_query",
			filters: { link_doctype: "Customer", link_name: frm.doc.customer },
		}));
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
