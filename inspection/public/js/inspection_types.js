// Inspection Types takes several values, picked from a list: a child table cannot hold a multi-select field.
// Used by Inspector Authorization and Qualification (scope rows) and Inspector Competency (the form itself).
frappe.provide("inspection");

inspection.type_picker = function (frm) {
	// capture phase: the grid stops the first click on a cell before it can bubble up
	$(frm.wrapper)[0].addEventListener("click", (event) => {
		const field = event.target.closest('[data-fieldname="inspection_type"]');
		if (!field || frm.doc.docstatus !== 0 || !frm.perm[0]?.write) return;
		const grid_row = field.closest(".grid-row");
		let doc = frm.doc;
		if (grid_row) {
			// the column header has the same data-fieldname but no row name
			const row_name = grid_row.getAttribute("data-name");
			doc = (frm.doc.scope || []).find((r) => r.name === row_name);
		}
		if (doc) pick_inspection_types(frm, doc);
	}, true);
};

async function pick_inspection_types(frm, doc) {
	if (frm.picking_types) return;
	frm.picking_types = true;
	const types = await frappe.db.get_list("Inspection Type", { fields: ["name", "type_name"], limit: 0 });
	const selected = (doc.inspection_type || "").split(",").map((t) => t.trim());
	const dialog = new frappe.ui.Dialog({
		title: __("Inspection Types"),
		fields: [
			{
				fieldname: "types",
				fieldtype: "MultiCheck",
				columns: 1,
				options: types.map((t) => ({
					label: `${__(t.type_name || t.name)} (${t.name})`,
					value: t.name,
					checked: selected.includes(t.name),
				})),
			},
			{ fieldtype: "HTML", options: `<p class="text-muted">${__("Nothing ticked means all types.")}</p>` },
		],
		primary_action_label: __("Select"),
		primary_action() {
			const value = dialog.fields_dict.types.get_checked_options().join(", ");
			frappe.model.set_value(doc.doctype, doc.name, "inspection_type", value);
			dialog.hide();
		},
	});
	dialog.onhide = () => (frm.picking_types = false);
	dialog.show();
}
