// Inspection dashboard (Desk page). Data: inspection.dashboard_page.get_dashboard. Every number, bar, point,
// slice, stage and row opens the documents behind it.
const IDASH_KEY = "inspection-dashboard-period";

const IDASH_ICONS = {
	file: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/>',
	award: '<circle cx="12" cy="8" r="6"/><path d="M15.5 13 17 22l-5-3-5 3 1.5-9"/>',
	alert: '<path d="m21.7 18-8-14a2 2 0 0 0-3.4 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.7-3Z"/><path d="M12 9v4M12 17h.01"/>',
	money: '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="2"/><path d="M6 12h.01M18 12h.01"/>',
	wallet: '<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/>',
	cart: '<circle cx="8" cy="21" r="1"/><circle cx="19" cy="21" r="1"/><path d="M2 2h3l2.7 12.4a2 2 0 0 0 2 1.6h9.7a2 2 0 0 0 2-1.6L23 6H6"/>',
	shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10"/><path d="m9 12 2 2 4-4"/>',
	check: '<path d="M22 11.1V12a10 10 0 1 1-5.9-9.1"/><path d="M22 4 12 14l-3-3"/>',
	calendar: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
	list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
	inbox: '<path d="M22 12h-6l-2 3h-4l-2-3H2"/><path d="M5.4 5.1 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.4-6.9A2 2 0 0 0 16.8 4H7.2a2 2 0 0 0-1.8 1.1"/>',
	globe: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20 15 15 0 0 1 0-20"/>',
	send: '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
	trophy: '<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6M18 9h1.5a2.5 2.5 0 0 0 0-5H18M4 22h16M10 14.7V17c0 .6-.5 1-1 1.2C7.8 18.8 7 20.2 7 22M14 14.7V17c0 .6.5 1 1 1.2 1.2.6 2 2 2 3.8"/><path d="M18 2H6v7a6 6 0 0 0 12 0z"/>',
	clipboard: '<rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="m9 14 2 2 4-4"/>',
	truck: '<path d="M10 17h4V5H2v12h3M20 17h2v-3.3a1 1 0 0 0-.2-.6l-3.5-4.4a1 1 0 0 0-.8-.4H14v8.7"/><circle cx="7.5" cy="17.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/>',
	clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
	gauge: '<path d="m12 14 4-4"/><path d="M3.3 19a10 10 0 1 1 17.4 0"/>',
	tool: '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.8-3.8a6 6 0 0 1-7.9 7.9l-6.9 6.9a2.1 2.1 0 0 1-3-3l6.9-6.9a6 6 0 0 1 7.9-7.9z"/>',
	thermo: '<path d="M14 4v10.5a4 4 0 1 1-4 0V4a2 2 0 0 1 4 0Z"/>',
	users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8"/>',
};

frappe.pages["inspection-dashboard"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Dashboard"), single_column: true });
	wrapper.dashboard = new InspectionDashboard(page);
};

frappe.pages["inspection-dashboard"].on_page_show = function (wrapper) {
	wrapper.dashboard && wrapper.dashboard.load();
};

frappe.pages["inspection-dashboard"].on_page_hide = function () {
	$(".idash-drawer, .idash-shade, .idash-tip").remove();
};

const idEsc = (s) => frappe.utils.escape_html(s == null ? "" : String(s));
const idIcon = (name) =>
	`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${IDASH_ICONS[name] || IDASH_ICONS.file}</svg>`;
const idNum = (v, currency) =>
	typeof v === "string" ? v : currency ? format_currency(v, currency, 0) : format_number(v, null, 0);
const idShort = (v) =>
	Math.abs(v) >= 1e6 ? `${+(v / 1e6).toFixed(1)}M` : Math.abs(v) >= 1e3 ? `${+(v / 1e3).toFixed(1)}K` : `${+v.toFixed(1)}`;
const idStill = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// set when a click leaves the dashboard, so coming back can return to the card that was clicked
let idashLeft = false;

function idGo(route, filters) {
	if (!route) return;
	idashLeft = true;
	$(".idash-drawer, .idash-shade, .idash-tip").remove();
	if (route[0] === "List") {
		const options = JSON.parse(JSON.stringify(Object.assign({}, filters || {}, route[2] || {})));
		// the list view only knows the capitalised operator
		Object.values(options).forEach((v) => Array.isArray(v) && v[0] === "between" && (v[0] = "Between"));
		frappe.route_options = options;
		frappe.set_route("List", route[1]);
	} else {
		frappe.set_route(...route);
	}
}

// Makes an element open something on click and on Enter.
function idClick(el, fn) {
	el.classList.add("link");
	el.setAttribute("tabindex", "0");
	el.setAttribute("role", "button");
	el.addEventListener("click", fn);
	el.addEventListener("keydown", (e) => e.key === "Enter" && fn(e));
}

function idTip(el, html) {
	const tip = () => $(".idash-tip")[0] || $('<div class="idash-tip"></div>').appendTo("body")[0];
	el.addEventListener("mousemove", (e) => {
		const t = tip();
		t.innerHTML = html;
		t.style.display = "block";
		t.style.left = `${Math.min(e.clientX + 14, window.innerWidth - t.offsetWidth - 8)}px`;
		t.style.top = `${e.clientY + 14}px`;
	});
	el.addEventListener("mouseleave", () => $(".idash-tip").remove());
}

function idCountUp(el, value, currency) {
	if (typeof value === "string" || !value || idStill()) return (el.textContent = idNum(value, currency));
	const start = performance.now();
	const step = (now) => {
		const p = Math.min((now - start) / 900, 1);
		el.textContent = idNum(p === 1 ? value : Math.round(value * (1 - Math.pow(1 - p, 3))), currency);
		if (p < 1) requestAnimationFrame(step);
	};
	requestAnimationFrame(step);
}

class InspectionDashboard {
	constructor(page) {
		this.page = page;
		this.$root = $(`<div class="idash">
			<div class="idash-head">
				<div><div class="idash-hello"></div><div class="idash-date"></div></div>
				<div class="idash-periods"></div>
			</div>
			<nav class="idash-nav"></nav>
			<div class="idash-body"><div class="idash-skeleton"><i></i><i></i><i></i><i></i></div></div>
		</div>`).appendTo(page.main);
		this.root = this.$root[0];
		page.set_secondary_action(__("Refresh"), () => this.load(), "refresh");
		// capture phase: remember the card before the click navigates away
		const remember = (e) => {
			const card = e.target.closest(".idash-anim");
			if (card) this.clicked = [...this.root.querySelectorAll(".idash-anim")].indexOf(card);
		};
		this.root.addEventListener("click", remember, true);
		this.root.addEventListener("keydown", remember, true);
		this.$root.on("click", "button[data-p]", (e) => this.load(e.currentTarget.dataset.p));
	}

	load(period) {
		period = period || localStorage.getItem(IDASH_KEY) || "month";
		localStorage.setItem(IDASH_KEY, period);
		frappe
			.call({ method: "inspection.dashboard_page.get_dashboard", args: { period } })
			.then((r) => this.render(r.message));
	}

	render(data) {
		const q = (s) => this.root.querySelector(s);
		$(".idash-tip").remove();
		q(".idash-hello").textContent = `${data.greeting}, ${data.name}`;
		q(".idash-date").textContent = `${data.date} · ${data.period_label}`;
		q(".idash-periods").innerHTML = Object.entries(data.periods)
			.map(([k, label]) => `<button data-p="${k}" class="${k === data.period ? "on" : ""}">${idEsc(label)}</button>`)
			.join("");

		const body = q(".idash-body");
		body.innerHTML = "";
		const nav = q(".idash-nav");
		nav.innerHTML = "";
		const section = (title) => {
			const el = $(`<section class="idash-section"><h3>${idEsc(title)}</h3></section>`).appendTo(body)[0];
			const chip = $(`<button type="button">${idEsc(title)}</button>`).appendTo(nav)[0];
			chip.addEventListener("click", () => el.scrollIntoView({ behavior: "smooth", block: "start" }));
			return el;
		};

		if (data.pipeline.length) this.pipeline(section(__("Request pipeline")), data.pipeline);
		data.sections.forEach((s) => {
			const el = section(s.title);
			const tiles = $('<div class="idash-tiles"></div>').appendTo(el)[0];
			(s.tiles || []).forEach((t) => this.tile(tiles, t));
			if (!(s.charts || []).length && !(s.lists || []).length) return;
			const grid = $('<div class="idash-grid"></div>').appendTo(el)[0];
			(s.charts || []).forEach((c) => this.chart(grid, c));
			(s.lists || []).forEach((l) => this.list(grid, l.title, l.items, l.empty));
		});
		if (data.activity.length) {
			const el = section(__("Recent activity"));
			const items = data.activity.map((a) => ({
				title: a.title,
				subtitle: `${a.doctype} · ${a.name} · ${frappe.datetime.comment_when(a.when, true)}`,
				color: a.color,
				route: a.route,
				dot: true,
			}));
			this.list(el, __("Latest changes"), items);
		}
		this.animate(body);
		this.comeBack(body);
	}

	comeBack(body) {
		if (!idashLeft) return;
		idashLeft = false;
		const card = body.querySelectorAll(".idash-anim")[this.clicked];
		if (!card) return;
		// after the desk has finished its own scrolling for the route change
		setTimeout(() => {
			card.scrollIntoView({ block: "center" });
			card.classList.add("idash-back");
			setTimeout(() => card.classList.remove("idash-back"), 2200);
		}, 250);
	}

	// Cards rise in, one after another, as they scroll into view.
	animate(body) {
		this.observer && this.observer.disconnect();
		let order = 0;
		let reset;
		this.observer = new IntersectionObserver((entries) => {
			entries
				.filter((e) => e.isIntersecting)
				.forEach((e) => {
					e.target.style.setProperty("--d", `${Math.min(order++, 12) * 55}ms`);
					e.target.classList.add("in");
					e.target.querySelectorAll("[data-count]").forEach((n) => idCountUp(n, n._value, n._currency));
					this.observer.unobserve(e.target);
				});
			clearTimeout(reset);
			reset = setTimeout(() => (order = 0), 200);
		});
		body.querySelectorAll(".idash-anim").forEach((el) => this.observer.observe(el));
	}

	tile(parent, t) {
		let trend = "";
		if (t.trend !== undefined && t.trend !== null) {
			const up = t.trend >= 0;
			trend = `<span class="idash-trend ${up ? "up" : "down"}">${up ? "▲" : "▼"} ${Math.abs(t.trend)}%</span>`;
		} else if (t.previous === 0 && t.value) {
			trend = `<span class="idash-trend up">▲ ${__("new")}</span>`;
		}
		const before =
			t.previous === undefined ? "" : `<span>${__("before: {0}", [idNum(t.previous, t.currency)])}</span>`;
		const el = $(`<div class="idash-tile idash-anim" style="--c:${t.color}">
			<div class="idash-icon">${idIcon(t.icon)}</div>
			<div class="idash-tile-main">
				<div class="idash-value" data-count>${idEsc(idNum(t.value, t.currency))}</div>
				<div class="idash-label">${idEsc(t.label)}</div>
				<div class="idash-meta">${trend}${before}${t.hint ? `<span>${idEsc(t.hint)}</span>` : ""}</div>
			</div>
			<span class="idash-go">&rarr;</span>
		</div>`).appendTo(parent)[0];
		Object.assign(el.querySelector("[data-count]"), { _value: t.value, _currency: t.currency });
		if (t.route) idClick(el, () => (t.route[0] === "List" ? this.drawer(t) : idGo(t.route)));
	}

	// The records behind a tile, without leaving the page.
	drawer(t) {
		const doctype = t.route[1];
		$(".idash-drawer, .idash-shade").remove();
		const $shade = $('<div class="idash-shade"></div>').appendTo("body");
		const $d = $(`<aside class="idash-drawer" style="--c:${t.color}">
			<header><div><div class="idash-drawer-title">${idEsc(t.label)}</div>
				<div class="idash-row-sub">${idEsc(__(doctype))} · ${idEsc(idNum(t.value, t.currency))}</div></div>
				<button type="button" class="btn btn-sm btn-default" aria-label="${__("Close")}">✕</button></header>
			<div class="idash-drawer-body"><div class="idash-empty">${__("Loading…")}</div></div>
			<footer><button type="button" class="btn btn-primary btn-sm">${__("Open full list")}</button></footer>
		</aside>`).appendTo("body");
		const close = () => $d.add($shade).remove();
		$shade.on("click", close);
		$d.find("header button").on("click", close);
		$d.find("footer button").on("click", () => idGo(t.route, t.filters));
		$(document).off("keydown.idash").on("keydown.idash", (e) => e.key === "Escape" && close());

		const $body = $d.find(".idash-drawer-body");
		frappe.model.with_doctype(doctype, () => {
			const title = frappe.get_meta(doctype).title_field;
			const fields = ["name", "modified"].concat(title && title !== "name" ? [title] : []);
			frappe.db
				.get_list(doctype, { filters: t.filters || {}, fields, order_by: "modified desc", limit: 25 })
				.then((rows) => {
					$body.empty();
					if (!rows.length) return $body.html(`<div class="idash-empty">${__("Nothing here")}</div>`);
					rows.forEach((r, i) => {
						const el = $(`<div class="idash-row slide" style="--d:${i * 35}ms"><div>
							<div class="idash-row-title">${idEsc(r[title] || r.name)}</div>
							<div class="idash-row-sub">${idEsc(r.name)} · ${frappe.datetime.comment_when(r.modified, true)}</div>
						</div><span>&rarr;</span></div>`).appendTo($body)[0];
						idClick(el, () => idGo(["Form", doctype, r.name]));
					});
				})
				.catch(() => $body.html(`<div class="idash-empty">${__("You cannot read these records.")}</div>`));
		});
	}

	pipeline(parent, stages) {
		const max = Math.max(1, ...stages.map((s) => s.value));
		const wrap = $('<div class="idash-card idash-anim idash-pipe"></div>').appendTo(parent)[0];
		stages.forEach((s, i) => {
			const el = $(`<div class="idash-stage" style="--i:${i};--h:${(s.value / max) * 100}%">
				<b>${idEsc(idNum(s.value))}</b><div class="idash-stage-track"><i></i></div><span>${idEsc(s.label)}</span>
			</div>`).appendTo(wrap)[0];
			idClick(el, () => idGo(s.route));
		});
	}

	list(parent, title, items, empty) {
		const card = $(`<div class="idash-card idash-anim"><div class="idash-card-title">${idEsc(title)}</div></div>`)
			.appendTo(parent)[0];
		if (!items.length) $(card).append(`<div class="idash-empty">${idEsc(empty || __("Nothing here"))}</div>`);
		items.forEach((it) => {
			const el = $(`<div class="idash-row" style="--c:${it.color}">
				<div class="d-flex align-items-center">${it.dot ? '<i class="idash-dot"></i>' : ""}<div>
					<div class="idash-row-title">${idEsc(it.title)}</div>
					<div class="idash-row-sub">${it.dot ? it.subtitle : idEsc(it.subtitle || "")}</div></div></div>
				${it.badge ? `<span class="idash-badge">${idEsc(it.badge)}</span>` : ""}
			</div>`).appendTo(card)[0];
			if (it.route) idClick(el, () => idGo(it.route));
		});
	}

	chart(parent, c) {
		const card = $(`<div class="idash-card idash-anim"><div class="idash-card-head">
			<div class="idash-card-title">${idEsc(c.title)}</div>
			<button type="button" class="idash-toggle">${__("Table")}</button></div>
			<div class="idash-plot"></div><div class="idash-table" hidden></div></div>`).appendTo(parent)[0];
		const plot = card.querySelector(".idash-plot");
		const sets = c.data.datasets;
		const labels = c.data.labels;
		if (!sets.some((d) => d.values.some((v) => v))) {
			card.querySelector(".idash-toggle").remove();
			plot.innerHTML = `<div class="idash-empty">${__("No data yet")}</div>`;
			return;
		}
		const name = (j, i) => sets[j].name || labels[i];
		const mark = (el, j, i) => {
			idTip(el, `<b>${idEsc(idNum(sets[j].values[i], c.currency))}</b><br>${idEsc(labels[i])}${
				sets[j].name ? ` · ${idEsc(sets[j].name)}` : ""}`);
			el.setAttribute("aria-label", `${name(j, i)} ${labels[i]}: ${sets[j].values[i]}`);
			idClick(el, () => idGo(c.links[j][i]));
		};
		if (c.type === "donut") this.donut(plot, c, mark);
		else if (c.type === "line") this.line(plot, c, mark);
		else this.bars(plot, c, mark);

		if (c.type !== "donut" && sets.length > 1) {
			$(plot).append(`<div class="idash-legend">${sets
				.map((d, j) => `<span><i style="--c:${c.colors[j]}"></i>${idEsc(d.name)}</span>`)
				.join("")}</div>`);
		}

		const table = card.querySelector(".idash-table");
		table.innerHTML = `<table class="table table-sm"><thead><tr><th></th>${sets
			.map((d) => `<th class="text-right">${idEsc(d.name || c.title)}</th>`)
			.join("")}</tr></thead><tbody>${labels
			.map((l, i) => `<tr><td>${idEsc(l)}</td>${sets
				.map((d) => `<td class="text-right">${idEsc(idNum(d.values[i], c.currency))}</td>`)
				.join("")}</tr>`)
			.join("")}</tbody></table>`;
		card.querySelector(".idash-toggle").addEventListener("click", (e) => {
			table.hidden = !table.hidden;
			plot.hidden = !table.hidden;
			e.target.textContent = table.hidden ? __("Table") : __("Chart");
		});
	}

	bars(plot, c, mark) {
		const sets = c.data.datasets;
		const max = Math.max(...sets.flatMap((d) => d.values));
		const wrap = $(`<div class="idash-bars"><div class="idash-max">${idShort(max)}</div></div>`).appendTo(plot)[0];
		c.data.labels.forEach((label, i) => {
			const group = $(`<div class="idash-group"><div class="idash-cols"></div>
				<span title="${idEsc(label)}">${idEsc(label)}</span></div>`).appendTo(wrap)[0];
			sets.forEach((d, j) => {
				const col = $(`<div class="idash-col" style="--c:${c.colors[j]};--h:${(Math.max(d.values[i], 0) / max) * 100}%;--i:${i}">
					<i></i></div>`).appendTo(group.querySelector(".idash-cols"))[0];
				if (d.values[i]) mark(col, j, i);
			});
		});
	}

	line(plot, c, mark) {
		const values = c.data.datasets[0].values;
		const max = Math.max(...values) || 1;
		const x = (i) => ((i + 0.5) / values.length) * 100;
		const y = (v) => 96 - (Math.max(v, 0) / max) * 88;
		const path = values.map((v, i) => `${i ? "L" : "M"}${x(i)},${y(v)}`).join(" ");
		const wrap = $(`<div class="idash-line" style="--c:${c.colors[0]}">
			<div class="idash-max">${idShort(max)}</div>
			<div class="idash-line-area">
				<svg viewBox="0 0 100 100" preserveAspectRatio="none">
					<path class="area" d="${path} L${x(values.length - 1)},96 L${x(0)},96 Z"/>
					<path class="stroke" d="${path}"/>
				</svg>
			</div>
			<div class="idash-axis">${c.data.labels.map((l) => `<span>${idEsc(l)}</span>`).join("")}</div>
		</div>`).appendTo(plot)[0];
		values.forEach((v, i) => {
			const dot = $(`<i class="idash-point" style="left:${x(i)}%;top:${y(v)}%;--i:${i}"></i>`)
				.appendTo(wrap.querySelector(".idash-line-area"))[0];
			mark(dot, 0, i);
		});
	}

	donut(plot, c, mark) {
		const values = c.data.datasets[0].values;
		const sum = values.reduce((a, b) => a + b, 0);
		const R = 42;
		const len = 2 * Math.PI * R;
		const wrap = $(`<div class="idash-donut"><svg viewBox="0 0 100 100"></svg>
			<div class="idash-total">${idEsc(idNum(sum))}</div><div class="idash-keys"></div></div>`).appendTo(plot)[0];
		let at = 0;
		values.forEach((v, i) => {
			if (v) {
				const part = (v / sum) * len;
				const arc = document.createElementNS("http://www.w3.org/2000/svg", "circle");
				Object.entries({ cx: 50, cy: 50, r: R }).forEach(([k, val]) => arc.setAttribute(k, val));
				arc.style.cssText = `stroke:${c.colors[i]};--len:${Math.max(part - 1.5, 0.5)};--full:${len};stroke-dashoffset:${-at}`;
				wrap.querySelector("svg").appendChild(arc);
				mark(arc, 0, i);
				at += part;
			}
			const key = $(`<div class="idash-row"><span><i class="idash-dot" style="--c:${c.colors[i]}"></i>${idEsc(c.data.labels[i])}</span>
				<b>${idEsc(idNum(v))}</b></div>`).appendTo(wrap.querySelector(".idash-keys"))[0];
			idClick(key, () => idGo(c.links[0][i]));
		});
	}
}
