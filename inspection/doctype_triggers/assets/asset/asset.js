// Asset (test equipment): reveal the stored device password, for the Technical Manager only.
frappe.ui.form.on("Asset", {
	refresh(frm) {
		if (frm.is_new() || !frappe.user.has_role(["Technical Manager", "System Manager"])) return;
		frm.add_custom_button(__("Show Device Password"), () => inspection_reveal_password(frm), __("Test Equipment"));
		frm.add_custom_button(__("Log Service Entry"), () => {
			frappe.new_doc("Equipment Service Log", { asset: frm.doc.name });
		}, __("Test Equipment"));
		frm.add_custom_button(__("Record Calibration"), () => {
			frappe.new_doc("Calibration Record", { asset: frm.doc.name });
		}, __("Test Equipment"));
	},
});

window.inspection_reveal_password = function (frm) {
	frappe.call({
		method: "inspection.inspection.doctype.lab_software.lab_software.reveal_password",
		args: { doctype: frm.doctype, name: frm.doc.name },
		callback: (r) => frappe.msgprint({
			title: __("Stored Password"),
			message: r.message ? `<code style="font-size:16px">${frappe.utils.escape_html(r.message)}</code>`
				: __("No password is stored."),
		}),
	});
};
