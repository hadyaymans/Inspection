const PARENT_TYPE = { Quarterly: "Annual", Monthly: "Quarterly", "Half-Monthly": "Monthly", Weekly: "Monthly" };
const PLAN = "inspection.inspection.doctype.operational_plan.operational_plan";

frappe.ui.form.on("Operational Plan", {
	setup(frm) {
		frm.set_query("parent_plan", () => ({
			filters: { docstatus: 1, plan_type: PARENT_TYPE[frm.doc.plan_type] || "Annual" },
		}));
	},
	onload(frm) {
		if (frm.is_new() && !frm.doc.company) frm.set_value("company", frappe.defaults.get_user_default("Company"));
	},
	refresh(frm) {
		if (frm.doc.docstatus !== 1) return;
		frm.add_custom_button(__("Refresh Progress"), () =>
			frappe.call({ method: `${PLAN}.refresh`, args: { plan: frm.doc.name } }).then(() => frm.reload_doc())
		);
		frm.add_custom_button(__("Plan Performance"), () =>
			frappe.set_route("query-report", "Plan Performance", { operational_plan: frm.doc.name })
		);
		const make = (into) =>
			frappe
				.call({ method: `${PLAN}.break_down`, args: { plan: frm.doc.name, into } })
				.then((r) => {
					const made = r.message || [];
					frappe.show_alert({
						message: made.length ? __("{0} draft plans made", [made.length]) : __("Already broken down"),
						indicator: made.length ? "green" : "orange",
					});
					frappe.set_route("List", "Operational Plan", { parent_plan: frm.doc.name });
				});
		const next = { Annual: __("Quarters"), Quarterly: __("Months") }[frm.doc.plan_type];
		if (next) frm.add_custom_button(next, () => make(), __("Break Down"));
		if (frm.doc.plan_type === "Monthly") {
			frm.add_custom_button(__("Half-Months"), () => make("Half-Monthly"), __("Break Down"));
			frm.add_custom_button(__("Weeks"), () => make("Weekly"), __("Break Down"));
		}
	},
	plan_type(frm) {
		if (frm.doc.plan_type === "Annual") frm.set_value("parent_plan", null);
	},
});
