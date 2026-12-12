frappe.ui.form.on("Quality Document", {
	refresh(frm) {
		if (frm.doc.docstatus !== 1) return;
		if (frm.doc.document_status === "Current") {
			const me = (frm.doc.distribution || []).find(
				(r) => !r.received_on && !r.withdrawn_on && r.holder_user === frappe.session.user
			);
			(frm.doc.distribution || [])
				.filter((r) => !r.received_on && !r.withdrawn_on)
				.forEach((r) => {
					if (frappe.user.has_role("Quality Manager") || r === me) {
						frm.add_custom_button(r.holder_name || r.holder, () =>
							frappe.call({
								method: "inspection.inspection.doctype.quality_document.quality_document.acknowledge_receipt",
								args: { name: frm.doc.name, row: r.name },
							}).then(() => frm.reload_doc()),
							__("Confirm Receipt")
						);
					}
				});
			if (frappe.user.has_role("Quality Manager")) {
				frm.add_custom_button(__("Mark Reviewed"), () =>
					frappe.prompt({ fieldname: "note", fieldtype: "Small Text", label: __("Review note") }, (v) =>
						frappe.call({
							method: "inspection.inspection.doctype.quality_document.quality_document.mark_reviewed",
							args: { name: frm.doc.name, note: v.note },
						}).then(() => frm.reload_doc())
					)
				);
			}
			frm.add_custom_button(__("Request a Change"), () =>
				frappe.new_doc("Document Change Request", { quality_document: frm.doc.name })
			);
		}
	},
});
