frappe.ui.form.on("Document Change Request", {
	setup(frm) {
		frm.set_query("quality_document", () => ({ filters: { document_status: "Current" } }));
	},
	refresh(frm) {
		if (frm.doc.docstatus !== 1 || frm.doc.status !== "Approved") return;
		const base = "inspection.inspection.doctype.document_change_request.document_change_request.";
		if (frm.doc.change_type === "Withdraw") {
			frm.add_custom_button(__("Withdraw Document"), () =>
				frappe.call({ method: base + "withdraw_document", args: { name: frm.doc.name } }).then(() => frm.reload_doc())
			);
		} else {
			frm.add_custom_button(__("Create New Version"), () =>
				frappe.call({ method: base + "make_new_version", args: { name: frm.doc.name } }).then((r) =>
					frappe.set_route("Form", "Quality Document", r.message)
				)
			);
		}
	},
});
