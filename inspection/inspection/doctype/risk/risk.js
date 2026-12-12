frappe.ui.form.on("Risk", {
	refresh(frm) {
		const colors = { High: "red", Medium: "orange", Low: "green" };
		if (frm.doc.level) frm.dashboard.set_headline(__("Score {0}: {1}", [frm.doc.score, __(frm.doc.level)]), colors[frm.doc.level]);
	},
});
