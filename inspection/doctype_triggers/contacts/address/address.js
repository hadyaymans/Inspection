// Site projects are picked from the active projects of the address's customer.
frappe.ui.form.on("Address", {
	setup(frm) {
		frm.set_query("project_code", "projects", () => ({
			query: "inspection.doctype_triggers.contacts.address.address.project_options",
			params: {
				customers: JSON.stringify(
					(frm.doc.links || []).filter((l) => l.link_doctype === "Customer").map((l) => l.link_name)
				),
			},
		}));
	},
});
