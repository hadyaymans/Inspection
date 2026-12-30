// Inspection Request: the hub of the job (phase 2b). Stage bar, one "next step" button,
// progress per machine, and dialogs that create the Sales Order, the job orders and the invoice behind the scenes.

const IR_METHOD = "inspection.inspection.doctype.inspection_request.inspection_request.";

frappe.ui.form.on("Inspection Request", {
	setup(frm) {
		frm.set_query("address", () => ({
			query: "frappe.contacts.doctype.address.address.address_query",
			filters: { link_doctype: "Customer", link_name: frm.doc.customer },
		}));
		frm.set_query("contact_person", () => ({
			query: "frappe.contacts.doctype.contact.contact.contact_query",
			filters: { link_doctype: "Customer", link_name: frm.doc.customer },
		}));
		frm.set_query("client_equipment", "items", () => ({ filters: { customer: frm.doc.customer } }));
	},

	customer(frm) {
		frm.events.add_quick_buttons(frm);
	},

	refresh(frm) {
		frm.events.add_quick_buttons(frm);
		if (frm.is_new()) return;
		frappe.call(IR_METHOD + "get_progress", { name: frm.doc.name }).then(({ message }) => {
			if (!message) return;
			frm.__progress = message;
			frm.events.render_hub(frm, message);
			frm.events.add_next_step(frm, message);
		});
		if (frm.doc.docstatus === 1) {
			frm.add_custom_button(__("Change Request"), () =>
				frappe.new_doc("Inspection Change Request", { inspection_request: frm.doc.name }), __("Create"));
		}
	},

	// ------------------------------------------------------------------ hub
	render_hub(frm, p) {
		const current = p.stages.indexOf(p.stage);
		const cancelled = p.status === "Cancelled";
		const steps = p.stages
			.map((stage, i) => {
				const state = cancelled ? "todo" : i < current ? "done" : i === current ? "now" : "todo";
				return `<div class="ir-step ir-${state}"><span class="ir-dot">${i < current && !cancelled ? "✓" : i + 1}</span>
					<span class="ir-label">${__(stage)}</span></div>`;
			})
			.join('<div class="ir-line"></div>');

		const link = (doctype, name, label) =>
			name ? `<a href="/app/${frappe.router.slug(doctype)}/${encodeURIComponent(name)}">${frappe.utils.escape_html(label || name)}</a>` : "";
		const badge = (text, color) => (text ? `<span class="indicator-pill ${color || "gray"}">${__(text)}</span>` : "");

		const docs = [
			p.quotation && `${__("Quotation")}: ${link("Quotation", p.quotation.name)} ${badge(p.quotation.docstatus ? "Submitted" : "Draft", p.quotation.docstatus ? "green" : "orange")}`,
			p.sales_order && `${__("Sales Order")}: ${link("Sales Order", p.sales_order)} ${p.po_no ? `(${__("LPO")} ${frappe.utils.escape_html(p.po_no)})` : ""}`,
			p.sales_invoice && `${__("Sales Invoice")}: ${link("Sales Invoice", p.sales_invoice)}`,
		].filter(Boolean);

		const resultColor = { Safe: "green", Unsafe: "red" };
		const rows = p.rows
			.map((r) => {
				const job = r.job ? `${link("Inspection Work Order", r.job.name)} ${badge(r.job.status, "blue")}
					<div class="text-muted small">${frappe.datetime.str_to_user(r.job.scheduled_start)} · ${frappe.utils.escape_html(r.job.lead_inspector_name || "")}</div>` : `<span class="text-muted">${__("Not scheduled")}</span>`;
				const record = r.record ? `${link("Inspection Record", r.record.name)} ${badge(r.record.workflow_state, "orange")} ${badge(r.record.result, resultColor[r.record.result])}` : "";
				const cert = r.certificate ? `${link("Inspection Certificate", r.certificate.name)} ${badge(r.certificate.status, r.certificate.document_type === "Certificate" ? "green" : "red")}` : "";
				return `<tr><td>${r.client_equipment ? link("Client Equipment", r.client_equipment) : `<span class="text-muted">${__("Not registered")} × ${r.qty}</span>`}
					<div class="text-muted small">${frappe.utils.escape_html(r.equipment_type || "")} ${r.inspection_type ? "· " + frappe.utils.escape_html(r.inspection_type) : ""}</div></td>
					<td>${job}</td><td>${record}</td><td>${cert}</td></tr>`;
			})
			.join("");

		const html = `
			<style>
				.ir-steps{display:flex;align-items:center;flex-wrap:wrap;gap:4px;margin:6px 0 14px}
				.ir-step{display:flex;align-items:center;gap:6px;font-size:12px}
				.ir-dot{width:22px;height:22px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;
					background:var(--gray-200);color:var(--gray-700);font-weight:600}
				.ir-done .ir-dot{background:var(--green-500);color:#fff}
				.ir-now .ir-dot{background:var(--blue-500);color:#fff}
				.ir-now .ir-label{font-weight:600}
				.ir-line{flex:0 0 18px;height:2px;background:var(--gray-300)}
				.ir-table td{vertical-align:top;padding:6px 8px!important}
			</style>
			<div class="ir-steps">${steps}</div>
			${cancelled ? `<div class="text-danger mb-2">${__("This request is cancelled.")}</div>` : ""}
			${docs.length ? `<div class="mb-2">${docs.join(" &nbsp;·&nbsp; ")}</div>` : ""}
			${p.rows.length ? `<table class="table table-sm ir-table mb-0"><thead><tr>
				<th>${__("Equipment")}</th><th>${__("Job Order")}</th><th>${__("Inspection Record")}</th><th>${__("Certificate / Report")}</th>
				</tr></thead><tbody>${rows}</tbody></table>` : ""}`;
		frm.dashboard.add_section(html, __("Progress"));
		frm.dashboard.show();
	},

	add_next_step(frm, p) {
		const has = (...roles) => frappe.user.has_role(roles.concat(["System Manager"]));
		const step = (label, action) => frm.add_custom_button(label, action).addClass("btn-primary");
		const apply = (action) =>
			frappe.xcall("frappe.model.workflow.apply_workflow", { doc: frm.doc, action }).then(() => frm.reload_doc());
		const state = frm.doc.workflow_state || frm.doc.status;

		if (frm.doc.docstatus === 0) {
			if (state === "Draft" && has("Sales User", "Sales Manager") && !frm.is_dirty()) {
				step(__("Next: Send to Technical"), () => apply("Send to Technical"));
			} else if (state === "Technical Review" && has("Technical Manager") && !frm.is_dirty()) {
				step(__("Next: Approve Scope"), () => apply("Approve Scope"));
			}
			return;
		}
		if (frm.doc.docstatus !== 1) return;

		if (!p.quotation && has("Sales User", "Sales Manager")) {
			step(__("Next: Create Quotation"), () =>
				frappe.model.open_mapped_doc({ method: IR_METHOD + "make_quotation", frm }));
		} else if (p.quotation && !p.quotation.docstatus) {
			step(__("Next: Finish the Quotation"), () => frappe.set_route("Form", "Quotation", p.quotation.name));
		} else if (p.quotation && !p.sales_order && has("Sales User", "Sales Manager")) {
			const uploaded = p.lpo.status === "Pending Review";
			step(uploaded ? __("Next: Review Client LPO") : __("Next: Client Accepted"), () => frm.events.accept_dialog(frm));
			if (uploaded) {
				frm.dashboard.set_headline(__("The client sent their purchase order on the portal. Review it."), "orange");
			}
		} else if (p.sales_order && p.unscheduled.length && has("Technical Manager", "General Manager")) {
			step(__("Next: Schedule"), () => frm.events.schedule_dialog(frm));
		} else if (p.status === "Certified" && !p.sales_invoice && has("Accounts User", "Accounts Manager", "Sales User", "Sales Manager")) {
			step(__("Next: Create Invoice"), () =>
				frappe.model.open_mapped_doc({ method: IR_METHOD + "make_sales_invoice", frm }));
		} else if (p.status === "Scheduled") {
			frm.dashboard.set_headline(__("Waiting for the inspectors' records and their approval."));
		}
	},

	// ------------------------------------------------------------------ dialogs
	accept_dialog(frm) {
		const lpo = frm.__progress.lpo;
		const uploaded = lpo.status === "Pending Review";
		const d = new frappe.ui.Dialog({
			title: __("Client accepted the quotation"),
			fields: [
				...(uploaded ? [{ fieldtype: "HTML", options: `<p>${__("Sent by the client on the portal. Check it against the copy:")}
					<a href="${encodeURI(lpo.po_file)}" target="_blank" rel="noopener">${__("Open LPO Copy")}</a></p>` }] : []),
				{ fieldname: "po_no", fieldtype: "Data", label: __("Customer LPO No."), reqd: 1, default: uploaded ? lpo.po_no : "" },
				{ fieldname: "po_date", fieldtype: "Date", label: __("LPO Date"), reqd: 1, default: uploaded ? lpo.po_date : frappe.datetime.get_today() },
				{ fieldname: "po_file", fieldtype: "Attach", label: __("LPO Copy"), default: uploaded ? lpo.po_file : "" },
				{ fieldtype: "HTML", options: `<p class="text-muted small">${__("The Sales Order is created and submitted automatically.")}</p>` },
			],
			primary_action_label: __("Confirm"),
			primary_action(values) {
				frappe.call({
					method: IR_METHOD + "accept_quotation",
					args: { request: frm.doc.name, ...values },
					freeze: true,
				}).then(({ message }) => {
					d.hide();
					frappe.show_alert({ message: __("Sales Order {0} created", [message]), indicator: "green" });
					frm.reload_doc();
				});
			},
		});
		if (uploaded) {
			d.set_secondary_action_label(__("Return to Client"));
			d.set_secondary_action(() => {
				d.hide();
				frappe.prompt({ fieldname: "reason", fieldtype: "Small Text", label: __("Reason for Returning"), reqd: 1 },
					({ reason }) => frappe.xcall(IR_METHOD + "return_lpo", { request: frm.doc.name, reason })
						.then(() => frm.reload_doc()),
					__("Return to Client"));
			});
		}
		d.show();
	},

	schedule_dialog(frm) {
		frappe.call(IR_METHOD + "get_schedule_defaults", { request: frm.doc.name }).then(({ message }) => {
			// only inspectors authorized for the equipment and inspection type (the row's, or every row's for "all rows") on the start date, not on leave (BR-P5), with no tie to the client (BR-P7)
			const inspector_query = (row) => ({
				query: "inspection.inspection.doctype.inspector_authorization.inspector_authorization.inspector_query",
				filters: {
					date: (d && d.get_value("start_all")) || message.start,
					equipment: row && row.client_equipment ? [row] : message.rows,
					customer: frm.doc.customer,
				},
			});
			const d = new frappe.ui.Dialog({
				title: __("Schedule the inspection"),
				size: "extra-large",
				fields: [
					{ fieldtype: "HTML", options: `<p class="text-muted small">${__("Rows with the same inspectors and times become one job order. Every check (authorization, availability, conflict of interest, calibration) runs when you confirm.")}</p>` },
					{ fieldname: "lead_all", fieldtype: "Link", options: "Employee", label: __("Lead inspector for all rows"),
					  get_query: inspector_query,
					  onchange() { const v = this.get_value(); if (v) set_all("lead_inspector", v); } },
					{ fieldtype: "Column Break" },
					{ fieldname: "start_all", fieldtype: "Datetime", label: __("Start for all rows"), default: message.start,
					  onchange() { const v = this.get_value(); if (v) set_all("scheduled_start", v); } },
					{ fieldtype: "Column Break" },
					{ fieldname: "end_all", fieldtype: "Datetime", label: __("End for all rows"), default: message.end,
					  onchange() { const v = this.get_value(); if (v) set_all("scheduled_end", v); } },
					{ fieldtype: "Section Break" },
					{
						fieldname: "rows", fieldtype: "Table", label: __("Equipment"), cannot_add_rows: true, in_place_edit: true,
						data: message.rows.map((r) => ({ ...r, scheduled_start: message.start, scheduled_end: message.end })),
						fields: [
							{ fieldname: "client_equipment", fieldtype: "Link", options: "Client Equipment", label: __("Equipment"), read_only: 1, in_list_view: 1, columns: 2 },
							{ fieldname: "serial_no", fieldtype: "Data", label: __("Serial No."), read_only: 1, in_list_view: 1, columns: 1 },
							{ fieldname: "lead_inspector", fieldtype: "Link", options: "Employee", label: __("Lead Inspector"), reqd: 1, in_list_view: 1, columns: 2, get_query: inspector_query },
							{ fieldname: "assistant", fieldtype: "Link", options: "Employee", label: __("Assistant"), in_list_view: 1, columns: 2, get_query: inspector_query },
							{ fieldname: "scheduled_start", fieldtype: "Datetime", label: __("Start"), reqd: 1, in_list_view: 1, columns: 2 },
							{ fieldname: "scheduled_end", fieldtype: "Datetime", label: __("End"), reqd: 1, in_list_view: 1, columns: 1 },
						],
					},
					{
						fieldname: "test_equipment", fieldtype: "Table", label: __("Test equipment (taken on every job)"),
						fields: [{
							fieldname: "asset", fieldtype: "Link", options: "Asset", label: __("Asset"), in_list_view: 1, reqd: 1,
							get_query: () => ({ filters: { service_status: "In Service", calibration_status: ["!=", "Expired"], docstatus: ["<", 2] } }),
						}],
					},
				],
				primary_action_label: __("Schedule"),
				primary_action(values) {
					frappe.call({
						method: IR_METHOD + "schedule_jobs",
						args: { request: frm.doc.name, rows: values.rows || [], test_equipment: values.test_equipment || [] },
						freeze: true,
						freeze_message: __("Checking inspectors and equipment..."),
					}).then(({ message }) => {
						d.hide();
						frappe.show_alert({ message: __("Scheduled: {0}", [message.join(", ")]), indicator: "green" });
						frm.reload_doc();
					});
				},
			});
			const set_all = (field, value) => {
				(d.fields_dict.rows.df.data || []).forEach((row) => (row[field] = value));
				d.fields_dict.rows.grid.refresh();
			};
			d.show();
		});
	},

	// ------------------------------------------------------------------ quick add (S7)
	add_quick_buttons(frm) {
		if (frm.doc.docstatus !== 0 || !frm.doc.customer) return;
		const group = __("Add");
		if (frappe.model.can_create("Address")) {
			frm.add_custom_button(__("Site"), () => frm.events.quick_site(frm), group);
		}
		if (frappe.model.can_create("Contact")) {
			frm.add_custom_button(__("Contact"), () => frm.events.quick_contact(frm), group);
		}
		if (frappe.model.can_create("Client Equipment")) {
			frm.add_custom_button(__("Equipment"), () => frm.events.quick_equipment(frm), group);
		}
	},

	quick_site(frm) {
		frappe.prompt(
			[
				{ fieldname: "address_title", fieldtype: "Data", label: __("Site Name"), reqd: 1 },
				{ fieldname: "address_line1", fieldtype: "Data", label: __("Address"), reqd: 1 },
				{ fieldname: "city", fieldtype: "Data", label: __("City"), reqd: 1 },
				{ fieldname: "country", fieldtype: "Link", options: "Country", label: __("Country"), reqd: 1,
				  default: frappe.defaults.get_default("country") },
			],
			(v) =>
				frappe.db.insert({
					doctype: "Address", address_type: "Site", ...v,
					links: [{ link_doctype: "Customer", link_name: frm.doc.customer }],
				}).then((doc) => frm.set_value("address", doc.name)),
			__("New Site"),
		);
	},

	quick_contact(frm) {
		frappe.prompt(
			[
				{ fieldname: "first_name", fieldtype: "Data", label: __("Name"), reqd: 1 },
				{ fieldname: "email", fieldtype: "Data", options: "Email", label: __("Email") },
				{ fieldname: "mobile", fieldtype: "Data", options: "Phone", label: __("Mobile") },
			],
			(v) =>
				frappe.db.insert({
					doctype: "Contact", first_name: v.first_name,
					email_ids: v.email ? [{ email_id: v.email, is_primary: 1 }] : [],
					phone_nos: v.mobile ? [{ phone: v.mobile, is_primary_mobile_no: 1 }] : [],
					links: [{ link_doctype: "Customer", link_name: frm.doc.customer }],
				}).then((doc) => frm.set_value("contact_person", doc.name)),
			__("New Contact"),
		);
	},

	quick_equipment(frm) {
		// the equipment type brings its own attributes (some mandatory, e.g. Safe Working Load): ask for them here
		let attributes = [];
		const base = [
			{ fieldname: "equipment_type", fieldtype: "Link", options: "Equipment Type", label: __("Equipment Type"), reqd: 1,
			  onchange: () => load_attributes() },
			{ fieldname: "serial_no", fieldtype: "Data", label: __("Serial No."), reqd: 1 },
			{ fieldname: "manufacturer", fieldtype: "Data", label: __("Manufacturer") },
			{ fieldname: "model", fieldtype: "Data", label: __("Model") },
		];
		let d;
		let shown_type = null;
		const show = (values, extra) => {
			d = new frappe.ui.Dialog({
				title: __("New Equipment"),
				fields: base.concat(extra),
				primary_action_label: __("Add"),
				primary_action(v) {
					frappe.db.insert({
						doctype: "Client Equipment", customer: frm.doc.customer, site_address: frm.doc.address,
						equipment_type: v.equipment_type, serial_no: v.serial_no, manufacturer: v.manufacturer, model: v.model,
						attributes: attributes.map((a) => ({ attribute_key: a.attribute_key, value: v["attr_" + a.attribute_key] })),
					}).then((doc) => {
						d.hide();
						// the new form starts with one empty row: fill it rather than add a second
						const row = (frm.doc.items || []).find((r) => !r.client_equipment && !r.equipment_type)
							|| frm.add_child("items");
						Object.assign(row, { client_equipment: doc.name, equipment_type: doc.equipment_type, qty: 1 });
						frm.refresh_field("items");
						set_totals(frm);
						frm.dirty();
						frappe.show_alert({ message: __("{0} added to the request", [doc.name]), indicator: "green" });
					});
				},
			});
			d.set_values(values);
			d.show();
		};
		const load_attributes = () => {
			const type = d.get_value("equipment_type");
			if (!type || type === shown_type) return;
			shown_type = type;
			frappe.call({
				method: "inspection.inspection.doctype.client_equipment.client_equipment.get_attribute_rows",
				args: { equipment_type: type },
			}).then(({ message }) => {
				attributes = message || [];
				const values = d.get_values(true);
				d.hide();
				show(values, attributes.map((a) => ({
					fieldname: "attr_" + a.attribute_key,
					fieldtype: a.data_type === "Date" ? "Date" : "Data",
					label: a.unit ? `${__(a.label)} (${a.unit})` : __(a.label),
					reqd: a.is_mandatory,
				})));
			});
		};
		show({}, []);
	},
});

function set_totals(frm) {
	const rows = frm.doc.items || [];
	frm.set_value("total_qty", rows.reduce((t, r) => t + cint(r.qty), 0));
	frm.set_value("total_rate", rows.reduce((t, r) => t + flt(r.rate), 0));
	frm.set_value("total_amount", rows.reduce((t, r) => t + cint(r.qty) * flt(r.rate), 0));
}

frappe.ui.form.on("Inspection Request Item", {
	qty: set_totals,
	rate: set_totals,
	items_remove: set_totals,
	client_equipment(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (row.client_equipment) {
			frappe.db.get_value("Client Equipment", row.client_equipment, "equipment_type").then(({ message }) =>
				frappe.model.set_value(cdt, cdn, "equipment_type", message.equipment_type));
		}
	},
});
