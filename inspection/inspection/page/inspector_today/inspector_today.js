// Inspector Today (phase 2b): jobs and checklists on one page, made for a phone.
const IT_METHOD = "inspection.inspection.page.inspector_today.inspector_today.";

frappe.pages["inspector-today"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Inspector Today"), single_column: true });
	wrapper.today = new InspectorToday(page);
};

frappe.pages["inspector-today"].on_page_show = function (wrapper) {
	wrapper.today && wrapper.today.load();
};

class InspectorToday {
	constructor(page) {
		this.page = page;
		this.$body = $(`<div class="inspector-today"></div>`).appendTo(page.main);
		page.set_secondary_action(__("Refresh"), () => this.load(), "refresh");
		this.add_style();
	}

	add_style() {
		if ($("#inspector-today-style").length) return;
		$(`<style id="inspector-today-style">
			.inspector-today{max-width:780px;margin:0 auto}
			.it-job{border:1px solid var(--border-color);border-radius:10px;padding:12px 14px;margin-bottom:14px;background:var(--card-bg)}
			.it-job h5{margin:0 0 4px}
			.it-actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
			.it-actions .btn{min-height:40px}
			.it-eq{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:10px 0;border-top:1px solid var(--border-color)}
			.it-item{border-bottom:1px solid var(--border-color);padding:10px 0}
			.it-item .it-q{font-weight:500}
			.it-item .btn-group .btn{min-width:56px;min-height:38px}
			.it-photo{max-height:90px;border-radius:6px;margin-top:6px}
			.it-section{margin-top:12px;font-size:12px;text-transform:uppercase;color:var(--text-muted)}
			.it-bad{color:var(--red-600);font-weight:600}
		</style>`).appendTo("head");
	}

	esc(v) {
		return frappe.utils.escape_html(v == null ? "" : String(v));
	}

	load() {
		this.record = null;
		this.page.set_title(__("Inspector Today"));
		frappe.call(IT_METHOD + "get_jobs").then(({ message }) => this.render_jobs(message || { jobs: [] }));
	}

	render_jobs(data) {
		this.$body.empty();
		if (!data.employee && !data.jobs.length) {
			this.$body.html(`<div class="text-muted p-4">${__("Your user is not linked to an Employee record.")}</div>`);
			return;
		}
		const today = data.jobs.filter((j) => j.is_today);
		const later = data.jobs.filter((j) => !j.is_today);
		if (!data.jobs.length) {
			this.$body.html(`<div class="text-muted p-4">${__("No open jobs. Enjoy your day.")}</div>`);
			return;
		}
		if (today.length) this.$body.append(`<h4 class="mb-3">${__("Today")}</h4>`);
		today.forEach((job) => this.$body.append(this.job_card(job, true)));
		if (later.length) this.$body.append(`<h4 class="mt-4 mb-3 text-muted">${__("Coming up")}</h4>`);
		later.forEach((job) => this.$body.append(this.job_card(job, false)));
	}

	job_card(job, actionable) {
		const site = job.site ? [job.site.address_title, job.site.address_line1, job.site.city].filter(Boolean).join(", ") : "";
		const $card = $(`<div class="it-job">
			<div class="d-flex justify-content-between"><h5>${this.esc(job.customer_name || job.customer)}</h5>
				<span class="indicator-pill blue">${__(job.status)}</span></div>
			<div class="text-muted small">${this.esc(job.name)} · ${frappe.datetime.str_to_user(job.scheduled_start)} → ${frappe.datetime.str_to_user(job.scheduled_end)}</div>
			${site ? `<div class="small">📍 ${this.esc(site)}</div>` : ""}
			<div class="it-list mt-2"></div>
			<div class="it-actions"></div>
		</div>`);
		const $list = $card.find(".it-list");
		job.equipment.forEach((row) => {
			const rec = row.record;
			const state = rec ? `<span class="indicator-pill ${rec.docstatus === 1 ? "green" : "orange"}">${__(rec.workflow_state || "Draft")}</span>` : "";
			const $row = $(`<div class="it-eq"><div><b>${this.esc(row.client_equipment)}</b>
				<div class="text-muted small">${this.esc(row.equipment_type)} · ${this.esc(row.serial_no)} · ${this.esc(row.inspection_type)}</div></div>
				<div class="d-flex align-items-center gap-2">${state}</div></div>`);
			if (actionable && ["In Progress", "Completed"].includes(job.status)) {
				const label = !rec ? __("Start checklist") : rec.workflow_state === "Draft" || !rec.workflow_state ? __("Continue") : __("View");
				$(`<button class="btn btn-sm ${rec && rec.workflow_state !== "Draft" ? "btn-default" : "btn-primary"}">${label}</button>`)
					.on("click", () => this.open_record(job, row))
					.appendTo($row.find(".d-flex"));
			}
			$list.append($row);
		});
		const $actions = $card.find(".it-actions");
		if (actionable && job.status === "Scheduled") {
			$(`<button class="btn btn-primary">${__("Start Job")}</button>`).on("click", () =>
				frappe.call({ method: IT_METHOD + "start_job", args: { job: job.name }, freeze: true }).then(() => this.load())
			).appendTo($actions);
		}
		if (actionable && job.status === "In Progress") {
			$(`<button class="btn btn-default">${__("Complete Site Visit")}</button>`).on("click", () =>
				frappe.prompt(
					[
						{ fieldname: "site_conditions", fieldtype: "Small Text", label: __("Site Conditions"), default: job.site_conditions },
						{ fieldname: "preliminary_findings", fieldtype: "Small Text", label: __("Preliminary Findings"), reqd: 1, default: job.preliminary_findings },
					],
					(v) => frappe.call({ method: IT_METHOD + "complete_job", args: { job: job.name, ...v }, freeze: true }).then(() => this.load()),
					__("Preliminary site report"),
				)
			).appendTo($actions);
		}
		$(`<a class="btn btn-link btn-sm" href="/app/inspection-work-order/${encodeURIComponent(job.name)}">${__("Full form")}</a>`).appendTo($actions);
		return $card;
	}

	open_record(job, row) {
		const go = (name) => frappe.call(IT_METHOD + "get_record", { name }).then(({ message }) => this.render_record(message));
		if (row.record) return go(row.record.name);
		frappe.call({ method: IT_METHOD + "open_record", args: { job: job.name, row_name: row.name }, freeze: true }).then(({ message }) => go(message));
	}

	render_record(rec) {
		this.record = rec;
		this.page.set_title(rec.client_equipment);
		this.$body.empty();
		const editable = rec.editable;
		const $head = $(`<div class="mb-3">
			<button class="btn btn-default btn-sm mb-2">← ${__("Back to my jobs")}</button>
			<div class="text-muted small">${this.esc(rec.name)} · ${this.esc(rec.equipment_type)} · ${this.esc(rec.serial_no)}</div>
			<div>${__("Result so far")}: <b class="${rec.computed_result === "Unsafe" ? "it-bad" : "text-success"}">${__(rec.computed_result || "")}</b>
				&nbsp;<span class="indicator-pill orange">${__(rec.workflow_state || "Draft")}</span></div>
		</div>`);
		$head.find("button").on("click", () => this.load());
		this.$body.append($head);

		let section = null;
		rec.items.forEach((item) => {
			if (item.section && item.section !== section) {
				section = item.section;
				this.$body.append(`<div class="it-section">${this.esc(section)}</div>`);
			}
			this.$body.append(this.item_row(item, editable));
		});
		const $findings = $(`<div class="mt-3"><label class="small text-muted">${__("Findings")}</label>
			<textarea class="form-control" rows="3" ${editable ? "" : "disabled"}>${this.esc(rec.findings)}</textarea></div>`);
		this.$body.append($findings);
		this.$findings = $findings.find("textarea");
		if (editable) {
			const $bar = $(`<div class="it-actions mt-3 mb-5">
				<button class="btn btn-default it-save">${__("Save")}</button>
				<button class="btn btn-primary it-send">${__("Send for Review")}</button></div>`);
			$bar.find(".it-save").on("click", () => this.save(false));
			$bar.find(".it-send").on("click", () =>
				frappe.confirm(__("Send this checklist for review? You cannot edit it afterwards."), () => this.save(true)));
			this.$body.append($bar);
		}
	}

	item_row(item, editable) {
		const dis = editable ? "" : "disabled";
		const $row = $(`<div class="it-item" data-name="${item.name}">
			<div class="it-q">${item.is_mandatory ? '<span class="text-danger">*</span> ' : ""}${this.esc(item.item_text)}</div>
			<div class="it-input mt-2"></div>
			<input class="form-control form-control-sm mt-2 it-remarks" placeholder="${__("Remarks")}" value="${this.esc(item.remarks)}" ${dis}>
			<div class="it-photo-wrap mt-2"></div>
		</div>`);
		const $input = $row.find(".it-input");
		const choices = item.result_type === "Condition A/B/C/D" ? ["A", "B", "C", "D", "N/A"] : ["Pass", "Fail", "N/A"];
		if (item.result_type === "Measured Value") {
			const limits = [item.min_value, item.max_value].some((v) => v !== null && v !== undefined)
				? `${__("Limits")}: ${item.min_value ?? "–"} … ${item.max_value ?? "–"} ${this.esc(item.unit)}` : "";
			$input.html(`<div class="d-flex align-items-center gap-2">
				<input type="number" step="any" inputmode="decimal" class="form-control it-measure" style="max-width:160px"
					value="${item.measured_value ?? ""}" ${dis}> <span>${this.esc(item.unit)}</span>
				<label class="ml-2 small"><input type="checkbox" class="it-na" ${item.result === "N/A" ? "checked" : ""} ${dis}> ${__("N/A")}</label></div>
				<div class="small text-muted">${limits} ${item.out_of_limits ? `<span class="it-bad">${__("Out of limits")}</span>` : ""}</div>`);
		} else if (item.result_type === "Text") {
			$input.html(`<textarea class="form-control it-text" rows="2" ${dis}>${this.esc(item.text_value)}</textarea>`);
		} else {
			const $group = $(`<div class="btn-group" role="group"></div>`);
			choices.forEach((c) => {
				const active = item.result === c;
				const color = active ? (["Fail", "D"].includes(c) ? "btn-danger" : "btn-primary") : "btn-default";
				$(`<button type="button" class="btn ${color}" ${dis}>${__(c)}</button>`)
					.on("click", () => {
						$group.find(".btn").removeClass("btn-primary btn-danger").addClass("btn-default");
						const $b = $group.find(".btn").filter((_, el) => $(el).text() === __(c));
						$b.removeClass("btn-default").addClass(["Fail", "D"].includes(c) ? "btn-danger" : "btn-primary");
						$row.data("result", c);
					})
					.appendTo($group);
			});
			$input.append($group);
		}
		$row.data("result", item.result);
		$row.data("photo", item.photo);
		this.render_photo($row, item, editable);
		return $row;
	}

	render_photo($row, item, editable) {
		const $wrap = $row.find(".it-photo-wrap").empty();
		const photo = $row.data("photo");
		if (photo) $wrap.append(`<a href="${encodeURI(photo)}" target="_blank"><img class="it-photo" src="${encodeURI(photo)}"></a> `);
		if (editable && (item.requires_photo || photo)) {
			$(`<button class="btn btn-default btn-sm">📷 ${photo ? __("Replace photo") : __("Add photo")}${item.requires_photo ? " *" : ""}</button>`)
				.on("click", () =>
					new frappe.ui.FileUploader({
						doctype: "Inspection Record",
						docname: this.record.name,
						restrictions: { allowed_file_types: ["image/*"] },
						allow_take_photo: true,
						on_success: (file) => {
							$row.data("photo", file.file_url);
							this.render_photo($row, item, editable);
						},
					}))
				.appendTo($wrap);
		} else if (editable) {
			$(`<button class="btn btn-link btn-sm p-0">${__("Add photo")}</button>`).on("click", () => {
				item.requires_photo = 1;
				this.render_photo($row, item, editable);
			}).appendTo($wrap);
		}
	}

	collect() {
		return this.$body.find(".it-item").map((_, el) => {
			const $row = $(el);
			const entry = { name: $row.data("name"), remarks: $row.find(".it-remarks").val(), photo: $row.data("photo") || null };
			const $m = $row.find(".it-measure");
			if ($m.length) {
				entry.measured_value = $m.val();
				entry.result = $row.find(".it-na").is(":checked") ? "N/A" : null;
			} else if ($row.find(".it-text").length) {
				entry.text_value = $row.find(".it-text").val();
			} else {
				entry.result = $row.data("result") || null;
			}
			return entry;
		}).get();
	}

	save(send) {
		const args = { name: this.record.name, items: this.collect(), findings: this.$findings.val() };
		frappe.call({ method: IT_METHOD + (send ? "send_for_review" : "save_record"), args, freeze: true }).then(({ message }) => {
			frappe.show_alert({ message: send ? __("Sent for review") : __("Saved"), indicator: "green" });
			if (send) this.load();
			else this.render_record(message);
		});
	}
}
