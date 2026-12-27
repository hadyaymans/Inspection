import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, getdate, today

from inspection.inspection.doctype.inspection_checklist_template.inspection_checklist_template import (
	get_current_template,
	template_method,
)
from inspection.inspection.doctype.inspector_competency.inspector_competency import (
	_covers,
	clean_types,
	covers_type,
	find_competency,
	split_types,
)
from inspection.inspection.doctype.inspector_conflict_of_interest.inspector_conflict_of_interest import has_conflict
from inspection.inspection.doctype.inspector_qualification.inspector_qualification import find_qualification


class InspectorAuthorization(Document):
	def validate(self):
		if getdate(self.valid_to) < getdate(self.valid_from):
			frappe.throw(_("Valid To cannot be before Valid From."))
		if not frappe.db.get_value("Employee", self.employee, "is_inspector"):
			frappe.throw(_("{0} is not marked as an inspector.").format(self.employee_name or self.employee))
		for row in self.scope:
			self.validate_scope_row(row)

	def validate_scope_row(self, row):
		"""Every inspection type picked on the row needs its own qualification and competency."""
		row.inspection_type = clean_types(row.inspection_type, row.idx)
		types = split_types(row.inspection_type)

		competencies = []
		for inspection_type in types or [None]:
			scope = " / ".join(filter(None, [row.equipment_type, inspection_type]))
			if not find_qualification(
				self.employee, row.equipment_type, row.inspection_method, inspection_type, self.inspector_category
			):
				frappe.throw(
					_("Row {0}: {1} has no submitted Inspector Qualification with status Qualified covering {2} "
					  "at category {3}.").format(row.idx, self.employee_name or self.employee, scope,
						self.inspector_category)
				)
			competency = find_competency(
				self.employee, row.equipment_type, row.inspection_method, inspection_type, self.valid_from
			)
			if not competency:
				frappe.throw(
					_("Row {0}: no competency valid on {1} covers {2}.").format(row.idx, self.valid_from, scope)
				)
			competencies.append(competency)

		# the row records the competency that expires first: it is the one that limits the authorization
		competency = min(competencies, key=lambda c: getdate(c.expiry_date))
		if getdate(self.valid_to) > getdate(competency.expiry_date):
			frappe.throw(
				_("Row {0}: the authorization cannot outlast competency {1} (expires {2}).").format(
					row.idx, competency.name, competency.expiry_date
				)
			)
		row.competency = competency.name


def is_authorized(employee, equipment_type, inspection_method=None, inspection_type=None, on_date=None):
	"""True when an approved authorization covers this inspection on that date (used by Phase 2)."""
	on_date = getdate(on_date or today())
	rows = frappe.db.sql(
		"""select s.inspection_method, s.inspection_type
		from `tabInspector Authorization Scope` s
		join `tabInspector Authorization` a on a.name = s.parent
		where a.docstatus = 1 and a.employee = %s and s.equipment_type = %s
			and a.valid_from <= %s and a.valid_to >= %s""",
		(employee, equipment_type, on_date, on_date),
		as_dict=True,
	)
	return any(
		_covers(r.inspection_method, inspection_method)
		and covers_type(r.inspection_type, inspection_type)
		for r in rows
	) and bool(find_competency(employee, equipment_type, inspection_method, inspection_type, on_date))


def authorized_for_equipment(employee, equipment_type, on_date):
	"""True when the employee may inspect this equipment type for at least one method and inspection type."""
	rows = frappe.db.sql(
		"""select s.inspection_method, s.inspection_type
		from `tabInspector Authorization Scope` s
		join `tabInspector Authorization` a on a.name = s.parent
		where a.docstatus = 1 and a.employee = %s and s.equipment_type = %s
			and a.valid_from <= %s and a.valid_to >= %s""",
		(employee, equipment_type, on_date, on_date),
		as_dict=True,
	)
	return any(
		find_competency(employee, equipment_type, r.inspection_method, inspection_type, on_date)
		for r in rows
		for inspection_type in split_types(r.inspection_type) or [None]
	)


def on_leave(employee, from_date, to_date=None):
	"""Name of an approved Leave Application overlapping the dates, if any."""
	to_date = getdate(to_date or from_date)
	return frappe.db.get_value(
		"Leave Application",
		{"employee": employee, "docstatus": 1, "status": "Approved",
		 "from_date": ("<=", to_date), "to_date": (">=", getdate(from_date))},
		"name",
	)


def is_available(employee, on_date):
	"""Active, not relieved, not on approved leave on that date."""
	emp = frappe.db.get_value("Employee", employee, ["status", "relieving_date"], as_dict=True)
	if not emp or emp.status != "Active":
		return False
	if emp.relieving_date and getdate(emp.relieving_date) <= getdate(on_date):
		return False
	return not on_leave(employee, on_date)


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def inspector_query(doctype, txt, searchfield, start, page_len, filters):
	"""Pick-list for scheduling: only inspectors authorized on the job date and available that day."""
	filters = frappe._dict(filters or {})
	on_date = getdate(filters.get("date") or today())
	scopes = job_scopes(filters.get("equipment"))
	rows = frappe.db.sql(
		"""select distinct e.name, e.employee_name
		from `tabEmployee` e
		join `tabInspector Authorization` a on a.employee = e.name and a.docstatus = 1
			and a.valid_from <= %(d)s and a.valid_to >= %(d)s
		where e.is_inspector = 1 and e.status = 'Active'
			and (e.relieving_date is null or e.relieving_date > %(d)s)
			and (e.name like %(txt)s or e.employee_name like %(txt)s)
		order by e.employee_name""",
		{"d": on_date, "txt": f"%{txt}%"},
		as_dict=True,
	)
	result = []
	for r in rows:
		if on_leave(r.name, on_date):
			continue
		if not all(is_authorized(r.name, e, m, t, on_date) for e, m, t in scopes):
			continue
		if filters.get("customer") and has_conflict(r.name, filters.customer, on_date):
			continue
		result.append((r.name, r.employee_name))
	return result[cint(start): cint(start) + cint(page_len)]


def job_scopes(rows):
	"""(equipment type, method, inspection type) of each machine, as the job order will check them."""
	scopes = set()
	for row in map(frappe._dict, rows or []):
		equipment_type = row.equipment_type or (
			row.client_equipment and frappe.db.get_value("Client Equipment", row.client_equipment, "equipment_type")
		)
		if not equipment_type:
			continue
		# a row with no method takes the one of its checklist template, like InspectionWorkOrder.set_templates
		method = row.inspection_method or template_method(get_current_template(equipment_type))
		scopes.add((equipment_type, method, row.inspection_type or None))
	return scopes


def suggest_replacements(customer, on_date, equipment, exclude=(), limit=3):
	"""Names of inspectors who could take the job instead: authorized, available, and with no tie to the client."""
	rows = inspector_query("Employee", "", "name", 0, 50,
						   {"date": str(getdate(on_date)), "equipment": equipment, "customer": customer})
	return [name for emp, name in rows if emp not in set(exclude)][:limit]


def authorization_expiry_alerts():
	"""Daily: tell the Technical Managers about authorizations expiring in the next 30 days."""
	from frappe.utils import add_days

	soon = frappe.get_all(
		"Inspector Authorization",
		filters={"docstatus": 1, "valid_to": ("between", [today(), add_days(today(), 30)])},
		fields=["name", "employee_name", "valid_to"],
	)
	if not soon:
		return
	users = frappe.get_all(
		"Has Role", {"role": "Technical Manager", "parenttype": "User"}, pluck="parent", distinct=True
	)
	for a in soon:
		subject = _("Authorization {0} of {1} expires on {2}").format(a.name, a.employee_name, a.valid_to)
		for user in users:
			if not frappe.db.exists("Notification Log", {"for_user": user, "subject": subject}):
				frappe.get_doc({
					"doctype": "Notification Log", "for_user": user, "type": "Alert", "subject": subject,
					"document_type": "Inspector Authorization", "document_name": a.name,
				}).insert(ignore_permissions=True)
