"""Corrective / preventive action (ISO/IEC 17020 8.7, 8.8).

Status follows the record: Open -> In Progress (a follow-up is logged) -> Pending Verification (a follow-up
says Completed) -> Closed (verified Effective by someone other than the person responsible) or Not Effective
(a follow-on action is opened). Closing it closes its nonconformity report.
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, getdate, today


class CorrectiveAction(Document):
	def validate(self):
		if self.action_type == "Corrective" and not self.nonconformity:
			frappe.throw(_("A corrective action answers a nonconformity report: pick it."))
		for row in self.follow_ups:
			if getdate(row.follow_up_date) > getdate(today()):
				frappe.throw(_("Follow-up row {0}: the date cannot be in the future.").format(row.idx))
		completed = [r for r in self.follow_ups if r.state == "Completed"]
		if self.effectiveness_result:
			self.check_verification(completed)
		before = self.get_doc_before_save()
		if before and before.status in ("Closed", "Not Effective") and self.status == before.status:
			return
		if self.effectiveness_result == "Effective":
			self.status = "Closed"
			self.closed_on = today()
		elif self.effectiveness_result == "Not Effective":
			self.status = "Not Effective"
		elif completed:
			self.status = "Pending Verification"
		elif self.follow_ups:
			self.status = "In Progress"
		else:
			self.status = "Open"

	def check_verification(self, completed):
		if not completed:
			frappe.throw(_("Log a Completed follow-up before judging whether the action worked."))
		missing = [label for field, label in (("root_cause", _("Root Cause")), ("action_plan", _("Action Plan")),
											  ("verified_by", _("Verified By")), ("verified_on", _("Verified On")))
				   if not self.get(field)]
		if missing:
			frappe.throw(_("Fill {0} first.").format(", ".join(missing)))
		if self.verified_by == self.responsible:
			frappe.throw(_("The person responsible for the action cannot verify that it worked."))
		last = max(getdate(r.follow_up_date) for r in completed)
		if getdate(self.verified_on) < last:
			frappe.throw(_("Verify after the action was completed ({0}).").format(last))

	def on_update(self):
		if self.status == "Closed" and self.nonconformity:
			ncr = frappe.get_doc("Nonconformity Report", self.nonconformity)
			if ncr.status != "Closed":
				ncr.db_set({"status": "Closed", "closed_on": today(), "corrective_action": ncr.corrective_action or self.name})
				ncr.add_comment("Info", _("Closed: corrective action {0} was verified effective.").format(self.name))

	@frappe.whitelist()
	def make_follow_on_action(self):
		self.check_permission("write")
		if self.status != "Not Effective":
			frappe.throw(_("Only an action found Not Effective needs a follow-on action."))
		if self.next_action:
			return self.next_action
		new = frappe.get_doc({
			"doctype": "Corrective Action",
			"action_type": self.action_type,
			"title": _("{0} (second attempt)").format(self.title),
			"nonconformity": self.nonconformity,
			"problem": "\n\n".join(filter(None, [self.problem, _("The first action {0} did not work: {1}").format(
				self.name, self.effectiveness_evidence or "")])),
			"root_cause": self.root_cause,
			"responsible": self.responsible,
			"due_date": add_days(today(), 30),
		}).insert()
		self.db_set("next_action", new.name)
		if self.nonconformity:
			frappe.db.set_value("Nonconformity Report", self.nonconformity, "corrective_action", new.name)
		return new.name


def notify_role(role, subject, doctype, name, extra_users=()):
	"""System notification (no e-mail), once per subject and user."""
	users = set(frappe.get_all("Has Role", {"role": role, "parenttype": "User"}, pluck="parent", distinct=True))
	notify_users(users | set(extra_users), subject, doctype, name)


def notify_users(users, subject, doctype, name):
	"""System notification to these users, once per subject and user."""
	for user in {u for u in users if u} - {"Administrator", "Guest"}:
		if not frappe.db.exists("Notification Log", {"for_user": user, "subject": subject}):
			frappe.get_doc({
				"doctype": "Notification Log", "for_user": user, "type": "Alert", "subject": subject,
				"document_type": doctype, "document_name": name,
			}).insert(ignore_permissions=True)


def overdue_alerts():
	"""Daily: actions past their due date, to the Quality Managers and the person responsible."""
	late = frappe.get_all(
		"Corrective Action",
		{"status": ("in", ("Open", "In Progress")), "due_date": ("<", today())},
		["name", "title", "due_date", "responsible"],
	)
	for a in late:
		user = frappe.db.get_value("Employee", a.responsible, "user_id")
		notify_role("Quality Manager", _("Corrective action {0} ({1}) was due on {2}").format(a.name, a.title, a.due_date),
					"Corrective Action", a.name, extra_users=[user])
