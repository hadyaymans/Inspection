// Stored as the first day of the month; shown and typed as MM-YYYY.
const MONTH_FIELDS = ["manufacture_date", "installation_date", "operation_start_date"];
const to_month = (value) => (value ? moment(value, "YYYY-MM-DD").format("MM-YYYY") : "");

function month_only(control) {
	control.format_for_input = to_month;
	control.parse = (value) => {
		if (!value) return value;
		// a full date is accepted too: only its month and year are kept
		const formats = ["MM-YYYY", "M-YYYY", "YYYY-MM-DD", frappe.datetime.get_user_date_fmt().toUpperCase()];
		const month = moment(value.trim().replace(/[/.]/g, "-"), formats, true);
		if (month.isValid()) return month.startOf("month").format("YYYY-MM-DD");
		frappe.msgprint(__("Date {0} must be in format: {1}", [value, "mm-yyyy"]));
		return "";
	};
}

frappe.ui.form.on("Client Equipment", {
	setup(frm) {
		MONTH_FIELDS.forEach((f) => month_only(frm.fields_dict[f]));
		frm.set_query("site_address", () => ({
			query: "frappe.contacts.doctype.address.address.address_query",
			filters: { link_doctype: "Customer", link_name: frm.doc.customer },
		}));
	},
	refresh(frm) {
		// the read-only view of the field
		MONTH_FIELDS.forEach((f) => frm.set_df_property(f, "formatter", to_month));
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
