// BR-P7: after login, each employee reads and acknowledges every current policy they have not yet acknowledged
// (again after each new version), and is asked for the yearly confidentiality and impartiality declaration.
(() => {
	let shown = false;
	const ACK = "inspection.inspection.doctype.policy_acknowledgement.policy_acknowledgement.acknowledge";

	function policy_dialog(policies, done) {
		if (!policies.length) return done();
		const p = policies[0];
		const d = new frappe.ui.Dialog({
			title: __("Please read: {0}", [p.title]),
			size: "large",
			static: true,
			fields: [
				{
					fieldtype: "HTML",
					options: `<p class="text-muted">${frappe.utils.escape_html(p.doc_code || "")} · ${__("Issue / Revision")} ${frappe.utils.escape_html(p.issue_revision || "")}</p>
						${p.purpose ? `<p>${frappe.utils.escape_html(p.purpose)}</p>` : ""}
						<div>${p.content || ""}</div>
						${p.file ? `<p><a href="${encodeURI(p.file)}" target="_blank">${__("Open the document")}</a></p>` : ""}`,
				},
			],
			primary_action_label: __("I have read and understood it"),
			primary_action() {
				frappe.call(ACK, { policy: p.name }).then(() => {
					d.hide();
					policy_dialog(policies.slice(1), done);
				});
			},
		});
		d.show();
	}

	function declaration_dialog(year) {
		if (!year) return;
		frappe.confirm(
			__("Your confidentiality and impartiality declaration for {0} is due. Make it now?", [year]),
			() => frappe.new_doc("Impartiality Declaration")
		);
	}

	function show() {
		const pending = frappe.boot && frappe.boot.inspection_pending;
		if (shown || !pending) return;
		shown = true;
		policy_dialog(pending.policies || [], () => declaration_dialog(pending.declaration_year));
	}

	$(document).on("app_ready", () => setTimeout(show, 800));
})();
