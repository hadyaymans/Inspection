frappe.ui.form.on("Inspection Certificate", {
	refresh(frm) {
		const colour = { Valid: "green", Unsafe: "red", Superseded: "grey", Withdrawn: "red", Expired: "orange" };
		frm.page.set_indicator(__(frm.doc.status), colour[frm.doc.status] || "blue");
	},
});
