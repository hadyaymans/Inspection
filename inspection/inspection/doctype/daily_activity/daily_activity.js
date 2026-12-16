const DAILY = "inspection.inspection.doctype.daily_activity.daily_activity";

function load_codes(frm, plan) {
	if (!plan) return;
	return frappe.call({ method: `${DAILY}.plan_activities`, args: { plan } }).then((r) => {
		const rows = r.message || [];
		frm._activities = Object.assign(frm._activities || {}, ...rows.map((a) => ({ [`${plan}|${a.activity_code}`]: a.activity })));
		const codes = new Set(Object.keys(frm._activities).map((k) => k.split("|")[1]));
		frm.fields_dict.entries.grid.update_docfield_property("activity_code", "options", ["", ...codes].join("\n"));
		frm.refresh_field("entries");
	});
}

frappe.ui.form.on("Daily Activity", {
	setup(frm) {
		frm.set_query("operational_plan", "entries", () => ({
			query: `${DAILY}.covering_plans`,
			filters: { activity_date: frm.doc.activity_date },
		}));
	},
	onload(frm) {
		[...new Set((frm.doc.entries || []).map((r) => r.operational_plan).filter(Boolean))].forEach((p) => load_codes(frm, p));
	},
});

function set_total_quantity(frm) {
	frm.set_value("total_quantity", (frm.doc.entries || []).reduce((t, r) => t + flt(r.quantity), 0));
}

frappe.ui.form.on("Daily Activity Entry", {
	quantity: set_total_quantity,
	entries_remove: set_total_quantity,
	operational_plan(frm, cdt, cdn) {
		load_codes(frm, locals[cdt][cdn].operational_plan);
	},
	activity_code(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		const name = (frm._activities || {})[`${row.operational_plan}|${row.activity_code}`];
		if (name) frappe.model.set_value(cdt, cdn, "activity", name);
	},
});
