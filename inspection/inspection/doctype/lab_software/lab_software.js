frappe.ui.form.on("Lab Software", {
	refresh(frm) {
		if (frm.is_new() || !frappe.user.has_role(["Technical Manager", "System Manager"])) return;
		frm.add_custom_button(__("Show Password"), () => frappe.call({
			method: "inspection.inspection.doctype.lab_software.lab_software.reveal_password",
			args: { doctype: frm.doctype, name: frm.doc.name },
			callback: (r) => frappe.msgprint({
				title: __("Stored Password"),
				message: r.message ? `<code style="font-size:16px">${frappe.utils.escape_html(r.message)}</code>`
					: __("No password is stored."),
			}),
		}));
	},
});
