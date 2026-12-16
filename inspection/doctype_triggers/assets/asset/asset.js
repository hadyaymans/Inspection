// Asset (test equipment): calibration, service log and the stored device password, for the Technical Manager.
// The buttons are added on "form-refresh", not in a refresh handler: ERPNext's own Asset refresh needs rights a
// read-only Technical Manager does not have, and when it fails the refresh handlers after it never run.
$(document)
	.off("form-refresh.inspection_asset")
	.on("form-refresh.inspection_asset", (e, frm) => {
		if (frm.doctype !== "Asset" || frm.is_new() || !frappe.user.has_role(["Technical Manager", "System Manager"])) return;
		frm.add_custom_button(__("Show Device Password"), () => inspection_reveal_password(frm), __("Test Equipment"));
		frm.add_custom_button(__("Log Service Entry"), () => {
			frappe.new_doc("Equipment Service Log", { asset: frm.doc.name });
		}, __("Test Equipment"));
		frm.add_custom_button(__("Record Calibration"), () => {
			frappe.new_doc("Calibration Record", { asset: frm.doc.name });
		}, __("Test Equipment"));
	});

// ERPNext draws the depreciation chart of a submitted asset with a server call that Frappe treats as an update after
// submit, so it needs the right to submit an Asset. Anyone without it (the Technical Manager reading test equipment)
// got a "Not permitted" message on every open. They skip the chart; it is accounting, not theirs.
(() => {
	const list = frappe.ui.form.get_event_handler_list("Asset", "setup_chart_and_depr_schedule_view");
	if (list.inspection_guarded) return;
	const erpnext_handlers = list.splice(0);
	list.push(async (frm) => {
		if (frm.doc.docstatus === 1 && !frappe.model.can_submit("Asset")) return;
		for (const fn of erpnext_handlers) await fn(frm);
	});
	list.inspection_guarded = true;
})();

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
