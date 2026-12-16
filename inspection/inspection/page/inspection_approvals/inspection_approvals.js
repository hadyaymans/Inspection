// My Approvals (phase 2b): review and approve inspection records from one page.
const IA_METHOD = "inspection.inspection.page.inspection_approvals.inspection_approvals.";

frappe.pages["inspection-approvals"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("My Approvals"), single_column: true });
	wrapper.approvals = new InspectionApprovals(page);
};

frappe.pages["inspection-approvals"].on_page_show = function (wrapper) {
	wrapper.approvals && wrapper.approvals.load();
};

class InspectionApprovals {
	constructor(page) {
		this.page = page;
		this.$body = $(`<div class="inspection-approvals" style="max-width:960px;margin:0 auto"></div>`).appendTo(page.main);
		page.set_secondary_action(__("Refresh"), () => this.load(), "refresh");
	}

	esc(v) {
		return frappe.utils.escape_html(v == null ? "" : String(v));
	}

	load() {
		frappe.call(IA_METHOD + "get_pending").then(({ message }) => this.render(message || { records: [], others: [] }));
	}

	render(data) {
		this.$body.empty();
		if (!data.records.length && !data.others.length) {
			this.$body.html(`<div class="text-muted p-4">${__("Nothing is waiting for you.")}</div>`);
			return;
		}
		if (data.records.length) this.$body.append(`<h4 class="mb-3">${__("Inspection records")} (${data.records.length})</h4>`);
		data.records.forEach((r) => this.$body.append(this.record_card(r)));
		if (data.others.length) {
			this.$body.append(`<h4 class="mt-4 mb-3">${__("Other documents waiting for you")}</h4>`);
			const rows = data.others.map((o) => `<tr>
				<td>${__(o.doctype)}</td>
				<td><a href="/app/${frappe.router.slug(o.doctype)}/${encodeURIComponent(o.name)}">${this.esc(o.name)}</a></td>
				<td><span class="indicator-pill orange">${__(o.workflow_state)}</span></td>
				<td class="text-muted small">${o.actions.map((a) => __(a)).join(", ")}</td></tr>`).join("");
			this.$body.append(`<table class="table table-sm"><tbody>${rows}</tbody></table>`);
		}
	}

	record_card(r) {
		const changed = r.result !== r.computed_result;
		const color = r.result === "Unsafe" ? "red" : "green";
		const failing = r.failing.length
			? `<ul class="mb-1">${r.failing.map((f) => `<li>${this.esc(f.item_text)}:
				<b>${f.result ? __(f.result) : ""} ${f.measured_value != null && f.out_of_limits ? `${this.esc(f.measured_value)} ${this.esc(f.unit)} (${__("limits")} ${this.esc(f.limits[0] ?? "–")}…${this.esc(f.limits[1] ?? "–")})` : ""}</b>
				${f.remarks ? `<span class="text-muted">— ${this.esc(f.remarks)}</span>` : ""}
				${f.photo ? ` <a href="${encodeURI(f.photo)}" target="_blank">📷</a>` : ""}</li>`).join("")}</ul>`
			: `<div class="text-muted small">${__("All {0} checks passed.", [r.checks])}</div>`;
		const preview = `/printview?doctype=${encodeURIComponent("Inspection Record")}&name=${encodeURIComponent(r.name)}&format=${encodeURIComponent("Inspection Record")}&no_letterhead=1`;
		const $card = $(`<div class="border rounded p-3 mb-3" style="background:var(--card-bg)">
			<div class="d-flex justify-content-between flex-wrap">
				<div><h5 class="mb-1">${this.esc(r.client_equipment)} · ${this.esc(r.customer)}</h5>
					<div class="text-muted small">${this.esc(r.name)} · ${this.esc(r.equipment_type)} · ${this.esc(r.serial_no)} · ${this.esc(r.inspection_type)}
					· ${__("Inspector")}: ${this.esc(r.inspector)} · ${frappe.datetime.str_to_user(r.inspection_date)}</div></div>
				<div><span class="indicator-pill orange">${__(r.workflow_state)}</span>
					<span class="indicator-pill ${color}">${__(r.result)}</span></div>
			</div>
			${changed ? `<div class="alert alert-warning mt-2 mb-1 py-1">${__("Result changed from {0} to {1}", [__(r.computed_result), __(r.result)])}: ${this.esc(r.override_reason)}</div>` : ""}
			<div class="mt-2">${failing}</div>
			${r.findings ? `<div class="small mt-1"><b>${__("Findings")}:</b> ${this.esc(r.findings)}</div>` : ""}
			${r.result === "Safe" && r.certificate_period ? `<div class="small text-muted">${__("Certificate period")}: ${this.esc(r.certificate_period)} ${__("months")}</div>` : ""}
			<div class="d-flex gap-2 flex-wrap mt-3 ia-actions">
				<a class="btn btn-default btn-sm" href="${preview}" target="_blank">${__("Preview")}</a>
				<a class="btn btn-link btn-sm" href="/app/inspection-record/${encodeURIComponent(r.name)}">${__("Full form")}</a>
			</div>
		</div>`);
		const $actions = $card.find(".ia-actions");
		r.actions.forEach((action) => {
			const primary = ["Approve", "Review"].includes(action);
			$(`<button class="btn btn-sm ${primary ? "btn-primary" : "btn-default"}">${__(action)}</button>`)
				.on("click", () => frappe.confirm(__("{0} {1}?", [__(action), r.name]), () =>
					frappe.call({ method: IA_METHOD + "act", args: { name: r.name, action }, freeze: true }).then(({ message }) => {
						frappe.show_alert({
							message: message.certificate ? __("Approved. {0} issued and emailed.", [message.certificate]) : __("{0}: {1}", [r.name, __(message.workflow_state)]),
							indicator: "green",
						});
						this.load();
					})))
				.prependTo($actions);
		});
		return $card;
	}
}
