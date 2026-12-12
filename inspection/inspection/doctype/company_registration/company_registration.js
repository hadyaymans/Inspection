frappe.ui.form.on("Company Registration", {
	refresh(frm) {
		const colors = { Expired: "red", "Expiring Soon": "orange" };
		if (colors[frm.doc.status]) frm.dashboard.set_headline(__(frm.doc.status), colors[frm.doc.status]);
	},
});
