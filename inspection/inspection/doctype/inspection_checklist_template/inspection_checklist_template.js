const CHECKLIST = "inspection.inspection.doctype.inspection_checklist_template.inspection_checklist_template";

frappe.ui.form.on("Inspection Checklist Template", {
	setup(frm) {
		frm.set_query("equipment_type", () => ({ filters: { disabled: 0 } }));
		frm.set_query("inspection_method", () => ({
			query: `${CHECKLIST}.method_query`,
			filters: { equipment_type: frm.doc.equipment_type },
		}));
		// A procedure of another method is refused on save; generic ones (no method) stay listed.
		frm.set_query("inspection_procedure", () => ({ filters: { docstatus: 1, is_current: 1 } }));
		frm.set_query("section", "items", () => ({
			query: `${CHECKLIST}.section_options`,
			params: {
				equipment_type: frm.doc.equipment_type,
				current: JSON.stringify((frm.doc.items || []).map((r) => r.section)),
			},
		}));
		frm.set_query("sub_section", "items", (doc, cdt, cdn) => ({
			query: `${CHECKLIST}.section_options`,
			params: {
				current: JSON.stringify(
					(frm.doc.items || [])
						.filter((r) => r.section === locals[cdt][cdn].section)
						.map((r) => r.sub_section)
				),
			},
		}));
		frm.set_query("parameter", "items", (doc, cdt, cdn) => ({
			query: `${CHECKLIST}.parameter_options`,
			params: {
				reference_standard: locals[cdt][cdn].reference_standard,
				equipment_type: frm.doc.equipment_type,
			},
		}));
		// Sections may be new; the list only suggests. Parameters must come from the list.
		const grid = frm.fields_dict.items.grid;
		grid.update_docfield_property("section", "ignore_validation", 1);
		grid.update_docfield_property("sub_section", "ignore_validation", 1);
	},

	refresh(frm) {
		if (frm.doc.docstatus === 1 && frm.doc.is_current) {
			frm.add_custom_button(__("New Version"), () => frm.copy_doc());
		}
	},

	equipment_type(frm) {
		(frm.doc.items || []).forEach((row) => row.parameter && fill_limits(frm, row));
	},

});

frappe.ui.form.on("Checklist Template Item", {
	items_add(frm, cdt, cdn) {
		// A new row continues the section of the row above it.
		const row = locals[cdt][cdn];
		const above = (frm.doc.items || []).find((r) => r.idx === row.idx - 1);
		if (above) {
			frappe.model.set_value(cdt, cdn, { section: above.section, sub_section: above.sub_section });
		}
	},

	async result_type(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (row.result_type !== "Measured Value") {
			frappe.model.set_value(cdt, cdn, {
				reference_standard: null,
				parameter: null,
				min_value: null,
				max_value: null,
				unit: null,
			});
		} else if (!row.reference_standard && frm.doc.inspection_method) {
			const { message } = await frappe.db.get_value(
				"Inspection Method",
				frm.doc.inspection_method,
				"reference_standard"
			);
			if (message.reference_standard) {
				frappe.model.set_value(cdt, cdn, "reference_standard", message.reference_standard);
			}
		}
	},

	reference_standard(frm, cdt, cdn) {
		if (locals[cdt][cdn].parameter) frappe.model.set_value(cdt, cdn, "parameter", null);
	},

	parameter(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (row.parameter) fill_limits(frm, row);
		else frappe.model.set_value(cdt, cdn, { min_value: null, max_value: null, unit: null });
	},
});

async function fill_limits(frm, row) {
	if (!row.reference_standard) return;
	const { message } = await frappe.call(`${CHECKLIST}.get_limits`, {
		reference_standard: row.reference_standard,
		parameter: row.parameter,
		equipment_type: frm.doc.equipment_type,
	});
	if (message) {
		frappe.model.set_value(row.doctype, row.name, message);
	} else {
		frappe.show_alert({
			message: __("Row {0}: {1} has no criterion {2} for this equipment type.", [
				row.idx,
				row.reference_standard,
				row.parameter,
			]),
			indicator: "orange",
		});
	}
}
