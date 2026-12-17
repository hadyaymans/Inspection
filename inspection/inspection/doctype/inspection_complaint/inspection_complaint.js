frappe.ui.form.on("Inspection Complaint", {
	refresh(frm) {
		if (frm.is_new()) return;
		const step = (label, method, then) =>
			frm.add_custom_button(__(label), () =>
				frm.call(method).then((r) => (then ? then(r) : frm.reload_doc()))
			);
		if (frm.doc.status === "Open") step("Acknowledge", "acknowledge");
		if (frm.doc.status === "Under Investigation") step("Send Response", "send_response");
		if (frm.doc.justified === "Justified" && !frm.doc.nonconformity)
			step("Raise Nonconformity", "raise_nonconformity", (r) =>
				frappe.set_route("Form", "Nonconformity Report", r.message)
			);
		if (frm.doc.status === "Responded" && frm.doc.client_satisfied) step("Close", "close");
	},
});
