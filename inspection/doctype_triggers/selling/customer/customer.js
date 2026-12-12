// Customer: give a client's employee access to the client portal (/client).
frappe.ui.form.on("Customer", {
	refresh(frm) {
		if (frm.is_new() || !frm.perm[0]?.write) return;
		frm.add_custom_button(__("Add Portal User"), () => {
			frappe.prompt([
				{ fieldname: "email", fieldtype: "Data", options: "Email", label: __("Email"), reqd: 1 },
				{ fieldname: "first_name", fieldtype: "Data", label: __("First Name"), reqd: 1 },
				{ fieldname: "last_name", fieldtype: "Data", label: __("Last Name") },
				{ fieldname: "send_welcome_email", fieldtype: "Check", label: __("Send welcome email to set a password"), default: 1 },
			], (values) => frappe.call({
				method: "inspection.portal.invite_portal_user",
				args: { customer: frm.doc.name, ...values },
				freeze: true,
				callback: () => { frappe.show_alert({ message: __("Portal access given"), indicator: "green" }); frm.reload_doc(); },
			}), __("Client Portal Access"), __("Give Access"));
		});
	},
});
