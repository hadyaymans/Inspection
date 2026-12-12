frappe.ui.form.on("Internal Audit Plan", {
	refresh(frm) {
		if (frm.doc.docstatus !== 1) return;
		(frm.doc.items || [])
			.filter((r) => !r.internal_audit)
			.forEach((r) =>
				frm.add_custom_button(`${r.department} · ${frappe.datetime.str_to_user(r.planned_date)}`, () =>
					frappe
						.call({
							method: "inspection.inspection.doctype.internal_audit_plan.internal_audit_plan.make_audit",
							args: { plan: frm.doc.name, row: r.name },
						})
						.then((res) => frappe.set_route("Form", "Internal Audit", res.message)),
					__("Start Audit")
				)
			);
	},
});
