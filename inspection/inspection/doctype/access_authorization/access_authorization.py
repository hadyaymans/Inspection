"""Who may enter which area, use which piece of equipment, or log in to which software.

Equipment marked "Only Authorized Users" is refused on a job order whose inspectors hold no authorization for it.
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, today


class AccessAuthorization(Document):
	def validate(self):
		target = {"Premises": "area", "Equipment": "asset", "Software": "software"}[self.access_type]
		if not self.get(target):
			frappe.throw(_("Name the {0} this authorization is for.").format(_(self.meta.get_label(target))))
		for other in set(("area", "asset", "software")) - {target}:
			self.set(other, None)
		if self.valid_to and getdate(self.valid_to) < getdate(self.valid_from):
			frappe.throw(_("Valid To cannot be before Valid From."))
		if self.is_new():
			self.granted_by = frappe.session.user


def is_authorized_for_asset(employee, asset, on_date=None):
	on_date = getdate(on_date or today())
	return bool(
		frappe.db.sql(
			"""select name from `tabAccess Authorization`
			where employee=%s and access_type='Equipment' and asset=%s and valid_from <= %s
				and (valid_to is null or valid_to >= %s) limit 1""",
			(employee, asset, on_date, on_date),
		)
	)
