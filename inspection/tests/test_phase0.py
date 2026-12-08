"""Phase 0 end-to-end and negative permission tests."""

import frappe
from frappe.model.workflow import WorkflowPermissionError, WorkflowTransitionError, apply_workflow
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, today

from inspection import approvals

PREPARER = "p0-inspector@example.com"
REVIEWER = "p0-technical@example.com"
APPROVER = "p0-general@example.com"
DEPUTY = "p0-deputy@example.com"


def make_user(email, *roles):
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": email.split("@")[0], "send_welcome_email": 0}
		).insert(ignore_permissions=True)
	frappe.get_doc("User", email).add_roles(*roles)


class TestPhase0(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		make_user(PREPARER, "Inspector")
		make_user(REVIEWER, "Technical Manager")
		make_user(APPROVER, "General Manager")
		make_user(DEPUTY, "Inspector")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def new_sample(self, **values):
		frappe.set_user(PREPARER)
		return frappe.get_doc({"doctype": "Approval Sample", "title": "Phase 0", **values}).insert()

	def act(self, doc, user, action):
		frappe.set_user(user)
		return apply_workflow(frappe.get_doc(doc.doctype, doc.name).as_dict(), action)

	def delegate(self, **values):
		frappe.set_user("Administrator")
		doc = frappe.get_doc(
			{
				"doctype": "Approval Delegation",
				"delegator": REVIEWER,
				"delegate": DEPUTY,
				"role": "Technical Manager",
				"from_date": today(),
				"to_date": add_days(today(), 5),
				"reason": "Leave",
				**values,
			}
		).insert()
		doc.submit()
		return doc

	def test_full_cycle_is_signed_by_the_server(self):
		doc = self.new_sample()
		doc = self.act(doc, PREPARER, "Prepare")
		doc = self.act(doc, REVIEWER, "Review")
		doc = self.act(doc, APPROVER, "Approve")

		self.assertEqual(doc.docstatus, 1)
		self.assertEqual([r.step for r in doc.approval_signatures], ["Prepared", "Reviewed", "Approved"])
		self.assertEqual([r.user for r in doc.approval_signatures], [PREPARER, REVIEWER, APPROVER])
		self.assertTrue(all(r.signed_on and r.signer_name for r in doc.approval_signatures))

		doc = self.act(doc, APPROVER, "Cancel")
		self.assertEqual(doc.docstatus, 2)
		self.assertEqual(doc.approval_signatures[-1].step, "Cancelled")

	def test_signature_table_has_no_full_name_column(self):
		# Frappe's User link formatter prints a row's full_name in every User cell, even empty ones,
		# which showed the signer as "On Behalf Of" on screen.
		self.assertIsNone(frappe.get_meta("Approval Signature").get_field("full_name"))

	def test_typed_signatures_are_discarded(self):
		doc = self.new_sample(approval_signatures=[{"step": "Approved", "user": APPROVER}])
		self.assertEqual(len(doc.approval_signatures), 0)

		doc.append("approval_signatures", {"step": "Approved", "user": APPROVER})
		doc.save()
		self.assertEqual(len(doc.approval_signatures), 0)

	def test_wrong_order_and_wrong_role_are_refused(self):
		doc = self.new_sample()
		with self.assertRaises(WorkflowTransitionError):
			self.act(doc, APPROVER, "Approve")

		self.act(doc, PREPARER, "Prepare")
		with self.assertRaises(WorkflowTransitionError):
			self.act(doc, PREPARER, "Review")

	def test_direct_submit_and_direct_state_change_are_refused(self):
		doc = self.new_sample()
		frappe.set_user("Administrator")
		with self.assertRaises(WorkflowPermissionError):
			frappe.get_doc(doc.doctype, doc.name).submit()

		jumped = frappe.get_doc(doc.doctype, doc.name)
		jumped.workflow_state = "Approved"
		with self.assertRaises(WorkflowPermissionError):
			jumped.save()

	def test_signed_content_is_locked(self):
		doc = self.new_sample()
		self.act(doc, PREPARER, "Prepare")

		frappe.set_user(REVIEWER)
		changed = frappe.get_doc(doc.doctype, doc.name)
		changed.title = "Altered after signing"
		with self.assertRaises(WorkflowPermissionError):
			changed.save()

	def test_send_back_voids_earlier_signatures(self):
		doc = self.new_sample()
		self.act(doc, PREPARER, "Prepare")
		doc = self.act(doc, REVIEWER, "Send Back")

		self.assertEqual(doc.workflow_state, "Draft")
		self.assertTrue(all(r.is_void for r in doc.approval_signatures))

	def test_self_approval_is_refused_on_direct_save(self):
		frappe.set_user("Administrator")
		frappe.get_doc("User", PREPARER).add_roles("Technical Manager")
		doc = self.new_sample()
		self.act(doc, PREPARER, "Prepare")

		own = frappe.get_doc(doc.doctype, doc.name)
		own.workflow_state = "Reviewed"
		with self.assertRaises(WorkflowPermissionError):
			own.save()

	def test_delegate_signs_on_behalf_and_loses_role_on_cancel(self):
		delegation = self.delegate()
		self.assertIn("Technical Manager", frappe.get_roles(DEPUTY))

		doc = self.new_sample()
		self.act(doc, PREPARER, "Prepare")
		doc = self.act(doc, DEPUTY, "Review")
		self.assertEqual(doc.approval_signatures[-1].on_behalf_of, REVIEWER)

		frappe.set_user("Administrator")
		frappe.get_doc("Approval Delegation", delegation.name).cancel()
		self.assertNotIn("Technical Manager", frappe.get_roles(DEPUTY))

	def test_delegation_scope_and_expiry_are_enforced(self):
		delegation = self.delegate(document_type="Inspection Request")
		doc = self.new_sample()
		self.act(doc, PREPARER, "Prepare")
		with self.assertRaises(WorkflowPermissionError):
			self.act(doc, DEPUTY, "Review")

		# Expired but the daily job has not run yet: still refused.
		frappe.set_user("Administrator")
		frappe.db.set_value(
			"Approval Delegation",
			delegation.name,
			{"document_type": None, "from_date": add_days(today(), -9), "to_date": add_days(today(), -1)},
		)
		with self.assertRaises(WorkflowPermissionError):
			self.act(doc, DEPUTY, "Review")

		frappe.set_user("Administrator")
		approvals.sync_all_delegations()
		self.assertNotIn("Technical Manager", frappe.get_roles(DEPUTY))

	def test_delegation_never_removes_a_role_the_user_already_had(self):
		frappe.get_doc("User", DEPUTY).add_roles("Technical Manager")
		self.delegate().cancel()
		self.assertIn("Technical Manager", frappe.get_roles(DEPUTY))

	def test_administrative_roles_cannot_be_delegated(self):
		with self.assertRaises(frappe.ValidationError):
			self.delegate(delegator="Administrator", role="System Manager")

	def test_inspector_cannot_create_a_delegation(self):
		frappe.set_user(PREPARER)
		self.assertFalse(frappe.has_permission("Approval Delegation", "create"))

	def test_setup_data(self):
		self.assertEqual(
			frappe.db.get_value("ISO Clause", "ISO 17020:2012-6.1", "parent_clause"), "ISO 17020:2012-6"
		)
		self.assertEqual(frappe.db.get_single_value("Inspection Settings", "report_sla_hours"), 48)

	def test_another_standard_can_reuse_clause_numbers(self):
		frappe.get_doc({"doctype": "ISO Standard", "standard_code": "ISO TEST:1", "title": "Test"}).insert()
		clause = {"doctype": "ISO Clause", "standard": "ISO TEST:1", "clause_no": "6.1", "title": "Own 6.1"}
		self.assertEqual(frappe.get_doc(clause).insert().name, "ISO TEST:1-6.1")

		wrong_parent = {**clause, "clause_no": "6.2", "parent_clause": "ISO 17020:2012-6"}
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc(wrong_parent).insert()

	def test_print_format_has_control_box_and_signatures(self):
		doc = self.new_sample()
		self.act(doc, PREPARER, "Prepare")
		frappe.set_user("Administrator")
		html = frappe.get_print(doc.doctype, doc.name, "Approval Sample Sign-off")

		for expected in ('id="header-html"', 'class="topage"', "الاعتماد", "تم الإعداد", "p0-inspector"):
			self.assertIn(expected, html)
