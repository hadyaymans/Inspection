frappe.ui.form.on("Impartiality Declaration", {
	onload(frm) {
		if (!frm.is_new()) return;
		if (!frm.doc.year) frm.set_value("year", new Date().getFullYear());
		if (!frm.doc.employee)
			frappe.db
				.get_value("Employee", { user_id: frappe.session.user, status: "Active" }, "name")
				.then((r) => r.message && r.message.name && frm.set_value("employee", r.message.name));
	},
});
