"""Quarterly review of whether each inspection activity can be delivered (personnel, equipment, procedure).

Submitted by the General Manager; valid three months. While a submitted review marks an activity as not
available, a request for it is accepted only with an approved subcontractor or an approved Capability Exception.
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, getdate, today


class CapabilityReview(Document):
	def validate(self):
		if not self.activities:
			for activity in frappe.get_all("Inspection Activity", pluck="name", order_by="name"):
				self.append("activities", {"activity": activity, "personnel_available": 1,
										   "equipment_available": 1, "procedure_available": 1})
		seen = set()
		for row in self.activities:
			if row.activity in seen:
				frappe.throw(_("Row {0}: {1} is listed twice.").format(row.idx, row.activity))
			seen.add(row.activity)
			row.available = int(bool(row.personnel_available and row.equipment_available and row.procedure_available))
			if row.subcontractor and not frappe.db.get_value("Supplier", row.subcontractor, "is_subcontractor"):
				frappe.throw(_("Row {0}: {1} is not an inspection subcontractor.").format(row.idx, row.subcontractor))
		self.unavailable_count = sum(1 for row in self.activities if not row.available)
		self.valid_until = add_months(self.review_date, 3)

	def before_submit(self):
		self.reviewed_by = frappe.session.user


def current_row(activity, on_date=None):
	"""The activity's row in the review in force on that date, or None."""
	on_date = getdate(on_date or today())
	rows = frappe.db.sql(
		"""select r.name as review, a.available, a.subcontractor
		from `tabCapability Review` r join `tabCapability Review Activity` a on a.parent = r.name
		where r.docstatus = 1 and a.activity = %s and r.review_date <= %s and r.valid_until >= %s
		order by r.review_date desc, r.creation desc limit 1""",
		(activity, on_date, on_date),
		as_dict=True,
	)
	return rows[0] if rows else None


def check_request(request):
	"""Refuse a service order whose activities are not available, unless covered (BR-P4)."""
	from inspection.doctype_triggers.buying.supplier.supplier import is_approved

	for item in request.items:
		category = frappe.db.get_value("Equipment Type", item.equipment_type, "equipment_category")
		activities = frappe.get_all(
			"Inspection Activity",
			filters={"inspection_type": item.inspection_type, "equipment_category": category},
			pluck="name",
		)
		for activity in activities:
			row = current_row(activity, request.request_date)
			if not row or row.available:
				continue
			if item.subcontractor:
				sub = frappe.db.get_value("Supplier", item.subcontractor, ["is_subcontractor"], as_dict=True)
				approved_for = frappe.get_all(
					"Supplier Approved Activity",
					filters={"parent": item.subcontractor, "parenttype": "Supplier"},
					pluck="activity",
				)
				if sub and sub.is_subcontractor and is_approved(item.subcontractor) and activity in approved_for:
					continue
				frappe.throw(
					_("Row {0}: {1} is not an approved subcontractor for {2}.").format(
						item.idx, item.subcontractor, activity
					)
				)
			if frappe.db.exists(
				"Capability Exception",
				{"inspection_request": request.name, "activity": activity, "docstatus": 1},
			):
				continue
			frappe.throw(
				_(
					"Row {0}: we cannot currently deliver {1} (capability review {2}). Name an approved "
					"subcontractor on the row, or get a Capability Exception approved by the General Manager."
				).format(item.idx, activity, row.review)
			)


def review_reminder():
	"""Daily: when no submitted review is in force any more, tell the Quality and General Managers once."""
	from inspection.inspection.doctype.inspection_work_order.inspection_work_order import _users_with_role

	if frappe.db.exists("Capability Review", {"docstatus": 1, "valid_until": (">=", today())}):
		return
	last = frappe.db.get_value("Capability Review", {"docstatus": 1}, "valid_until", order_by="valid_until desc")
	subject = _("The quarterly capability review is due (last one valid until {0}).").format(last or _("never done"))
	for user in set(_users_with_role("Quality Manager")) | set(_users_with_role("General Manager")):
		if not frappe.db.exists("Notification Log", {"for_user": user, "subject": subject}):
			frappe.get_doc({"doctype": "Notification Log", "for_user": user, "type": "Alert",
							"document_type": "Capability Review", "subject": subject}).insert(ignore_permissions=True)
