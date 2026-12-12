// Default criteria (weights add up to 100); the evaluator fills in the scores.
const DEFAULT_CRITERIA = [
	["Quality of products or services", 30],
	["On-time delivery", 25],
	["Technical capability and accreditation", 20],
	["Price", 15],
	["Response and communication", 10],
];

frappe.ui.form.on("Supplier Evaluation", {
	onload(frm) {
		if (frm.is_new() && !(frm.doc.criteria || []).length) {
			DEFAULT_CRITERIA.forEach(([criterion, weight]) => frm.add_child("criteria", { criterion, weight }));
			frm.refresh_field("criteria");
		}
	},
});
