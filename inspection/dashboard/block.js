// Inspection home dashboard. Runs inside the Custom HTML Block's shadow root (`root_element`).
// Source of truth: apps/inspection/inspection/dashboard/block.js (installed on migrate).
const $root = root_element;
const KEY = "inspection-dashboard-period";

const ICONS = {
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

const esc = (s) => frappe.utils.escape_html(s == null ? "" : String(s));
const icon = (name) =>
	`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ICONS[name] || ICONS.file}</svg>`;

function fmt(value, currency) {
	if (typeof value === "string") return esc(value);
	if (currency) return esc(format_currency(value, currency, 0));
	return esc(format_number(value, null, 0));
}

function go(route, filters) {
	if (!route) return;
	if (route[0] === "List") {
		frappe.route_options = Object.assign({}, filters || {}, route[2] || {});
		frappe.set_route("List", route[1]);
	} else {
		frappe.set_route(...route);
	}
}

function tileHtml(t, i) {
	let trend = "";
	if (t.trend !== undefined && t.trend !== null) {
		const up = t.trend >= 0;
		trend = `<span class="idash-trend ${up ? "up" : "down"}">${up ? "▲" : "▼"} ${Math.abs(t.trend)}%</span>`;
	} else if (t.previous === 0 && t.value) {
		trend = `<span class="idash-trend up">▲ ${__("new")}</span>`;
	}
	return `<div class="idash-tile" data-i="${i}" style="--c:${t.color}">
		<div class="idash-icon">${icon(t.icon)}</div>
		<div class="idash-tile-main">
			<div class="idash-value">${fmt(t.value, t.currency)}</div>
			<div class="idash-label">${esc(t.label)}</div>
			<div class="idash-meta">${trend}${t.hint ? `<span>${esc(t.hint)}</span>` : ""}</div>
		</div>
	</div>`;
}

function listHtml(l, s, k) {
	const rows = l.items.length
		? l.items
				.map(
					(it, j) => `<div class="idash-row" data-s="${s}" data-k="${k}" data-l="${j}">
				<div><div class="idash-row-title">${esc(it.title)}</div>
				${it.subtitle ? `<div class="idash-row-sub">${esc(it.subtitle)}</div>` : ""}</div>
				${it.badge ? `<span class="idash-badge" style="--c:${it.color}">${esc(it.badge)}</span>` : ""}
			</div>`
				)
				.join("")
		: `<div class="idash-empty">${esc(l.empty || __("Nothing here"))}</div>`;
	return `<div class="idash-card"><div class="idash-card-title">${esc(l.title)}</div>${rows}</div>`;
}

function hasData(c) {
	return c.data.datasets.some((d) => d.values.some((v) => v));
}

function render(data) {
	$root.querySelector(".idash-hello").textContent = `${data.greeting}, ${data.name}`;
	$root.querySelector(".idash-date").textContent = `${data.date} · ${data.period_label}`;
	$root.querySelector(".idash-periods").innerHTML = Object.entries(data.periods)
		.map(([k, label]) => `<button data-p="${k}" class="${k === data.period ? "on" : ""}">${esc(label)}</button>`)
		.join("");

	const body = $root.querySelector(".idash-body");
	body.innerHTML = data.sections
		.map(
			(s, si) => `<section class="idash-section">
		<h3>${esc(s.title)}</h3>
		<div class="idash-tiles">${(s.tiles || []).map((t, i) => tileHtml(t, `${si}-${i}`)).join("")}</div>
		${
			(s.charts || []).length || (s.lists || []).length
				? `<div class="idash-grid">
			${(s.charts || [])
				.map(
					(c, ci) => `<div class="idash-card"><div class="idash-card-title">${esc(c.title)}</div>
				${hasData(c) ? `<div class="idash-chart" data-c="${si}-${ci}"></div>` : `<div class="idash-empty">${__("No data yet")}</div>`}</div>`
				)
				.join("")}
			${(s.lists || []).map((l, k) => listHtml(l, si, k)).join("")}
		</div>`
				: ""
		}
	</section>`
		)
		.join("");

	body.querySelectorAll(".idash-tile").forEach((el) => {
		const [si, i] = el.dataset.i.split("-");
		const t = data.sections[si].tiles[i];
		if (t.route) el.classList.add("link");
		el.addEventListener("click", () => go(t.route, t.filters));
	});
	body.querySelectorAll(".idash-row").forEach((el) => {
		const it = data.sections[el.dataset.s].lists[el.dataset.k].items[el.dataset.l];
		if (it && it.route) {
			el.classList.add("link");
			el.addEventListener("click", () => go(it.route));
		}
	});
	body.querySelectorAll(".idash-chart").forEach((el) => {
		const [si, ci] = el.dataset.c.split("-");
		const c = data.sections[si].charts[ci];
		const money = (v) => (c.currency ? format_currency(v, c.currency, 0) : format_number(v, null, 0));
		new frappe.Chart(el, {
			type: c.type,
			data: c.data,
			colors: c.colors,
			height: 230,
			barOptions: { stacked: c.stacked || 0, spaceRatio: 0.45 },
			lineOptions: { regionFill: 1, dotSize: 4 },
			axisOptions: { xIsSeries: c.type === "line", shortenYAxisNumbers: 1 },
			tooltipOptions: { formatTooltipY: money },
			maxSlices: 6,
		});
	});
}

function load(period) {
	period = period || localStorage.getItem(KEY) || "month";
	localStorage.setItem(KEY, period);
	$root.querySelector(".idash-refresh").classList.add("spin");
	frappe
		.call({ method: "inspection.dashboard.get_dashboard", args: { period } })
		.then((r) => render(r.message))
		.catch(() => {
			$root.querySelector(".idash-body").innerHTML = `<div class="idash-empty">${__("The dashboard could not be loaded.")}</div>`;
		})
		.finally(() => $root.querySelector(".idash-refresh").classList.remove("spin"));
}

$root.querySelector(".idash-periods").addEventListener("click", (e) => {
	const b = e.target.closest("button[data-p]");
	if (b) load(b.dataset.p);
});
$root.querySelector(".idash-refresh").addEventListener("click", () => load());
load();
