frappe.ui.form.on("Inspection Work Order", {
	setup(frm) {
		frm.set_query("client_equipment", "equipment", () => ({ filters: { customer: frm.doc.customer } }));
		// only inspectors authorized for this equipment and inspection type on the job date and not on leave (BR-P5)
		frm.set_query("employee", "inspectors", () => ({
			query: "inspection.inspection.doctype.inspector_authorization.inspector_authorization.inspector_query",
			filters: {
				date: frm.doc.scheduled_start,
				equipment: (frm.doc.equipment || []).map(({ client_equipment, equipment_type, inspection_method, inspection_type }) =>
					({ client_equipment, equipment_type, inspection_method, inspection_type })),
				customer: frm.doc.customer,
			},
		}));
		// expired or out-of-service test equipment is not offered (BR-P4); the server checks it again on submit
		frm.set_query("asset", "test_equipment", () => ({
			filters: { service_status: "In Service", calibration_status: ["!=", "Expired"], docstatus: ["<", 2] },
		}));
	},
	refresh(frm) {
		if (frm.doc.docstatus !== 1) return;
		const call = (method, args) =>
			frm.call(method, args || {}).then(() => frm.reload_doc());
		if (frm.doc.status === "Scheduled") {
			frm.add_custom_button(__("Start Job"), () => call("start_job")).addClass("btn-primary");
		}
		if (frm.doc.status === "In Progress") {
			frm.add_custom_button(__("Complete Site Visit"), () => {
				frappe.prompt(
					[
						{ fieldname: "site_conditions", fieldtype: "Small Text", label: __("Site Conditions"),
						  default: frm.doc.site_conditions },
						{ fieldname: "preliminary_findings", fieldtype: "Small Text", label: __("Preliminary Findings"),
						  reqd: 1, default: frm.doc.preliminary_findings },
					],
					(values) => call("complete_job", values),
					__("Preliminary site report"),
				);
			}).addClass("btn-primary");
		}
		if (["In Progress", "Completed"].includes(frm.doc.status)) {
			(frm.doc.equipment || []).forEach((row) => {
				frm.add_custom_button(row.client_equipment, () =>
					frm.call("make_inspection_record", { row_name: row.name }).then(({ message }) =>
						frappe.set_route("Form", "Inspection Record", message)),
					__("Checklist"));
			});
		}
	},
});
