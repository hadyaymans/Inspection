"""Phase 1: inspection master data. Everything rolls back after each test."""

import frappe
from frappe.model.workflow import apply_workflow
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, add_months, today

from inspection.doctype_triggers.assets.asset.asset import set_calibration_status
from inspection.inspection.doctype.inspection_checklist_template.inspection_checklist_template import (
	get_current_template,
)
from inspection.inspection.doctype.inspector_authorization.inspector_authorization import is_authorized

PREPARER = "p1-senior@example.com"
REVIEWER = "p1-technical@example.com"
APPROVER = "p1-quality@example.com"
GM = "p1-general@example.com"


def make_user(email, *roles):
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": email.split("@")[0], "send_welcome_email": 0}
		).insert(ignore_permissions=True)
	frappe.get_doc("User", email).add_roles(*roles)


def act(doc, user, action):
	frappe.set_user(user)
	return apply_workflow(frappe.get_doc(doc.doctype, doc.name).as_dict(), action)


def approve(doc):
	doc = act(doc, PREPARER, "Prepare")
	doc = act(doc, REVIEWER, "Review")
	doc = act(doc, APPROVER, "Approve")
	frappe.set_user("Administrator")
	return doc


def insert(values):
	return frappe.get_doc(values).insert()


class TestPhase1(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		make_user(PREPARER, "Senior Inspection Engineer")
		make_user(REVIEWER, "Technical Manager")
		make_user(APPROVER, "Quality Manager")
		make_user(GM, "General Manager")
		self.company = frappe.defaults.get_global_default("company")
		insert({"doctype": "Equipment Category", "category_name": "P1 Lifting"})
		insert(
			{
				"doctype": "Equipment Type",
				"type_code": "P1-OHC",
				"type_name": "P1 Overhead Crane",
				"equipment_category": "P1 Lifting",
				"attributes": [
					{"attribute_key": "capacity_t", "label": "Capacity", "data_type": "Float", "unit": "t",
					 "is_mandatory": 1},
					{"attribute_key": "span", "label": "Span", "data_type": "Float", "unit": "m"},
				],
			}
		)
		insert(
			{
				"doctype": "Reference Standard",
				"standard_code": "P1-STD",
				"title": "P1 crane standard",
				"acceptance_criteria": [
					{"parameter": "Hook wear", "min_value": 0, "max_value": 10, "unit": "%"},
					{"parameter": "Hook wear", "equipment_type": "P1-OHC", "min_value": 0, "max_value": 5,
					 "unit": "%"},
				],
			}
		)
		insert({"doctype": "Inspection Method", "method_code": "P1-VT", "method_name": "Visual and load test",
				"reference_standard": "P1-STD"})
		self.customer = frappe.get_all("Customer", pluck="name", limit=1) or [
			insert({"doctype": "Customer", "customer_name": "P1 Customer", "customer_type": "Company"}).name
		]
		self.customer = self.customer[0] if isinstance(self.customer, list) else self.customer

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def template(self, **values):
		frappe.set_user(PREPARER)
		doc = insert(
			{
				"doctype": "Inspection Checklist Template",
				"template_code": "P1-CL",
				"template_name": "Crane checklist",
				"equipment_type": "P1-OHC",
				"inspection_method": "P1-VT",
				"items": [
					{"section": "Hook", "item_text": "Hook throat opening", "result_type": "Measured Value",
					 "reference_standard": "P1-STD", "parameter": "Hook wear"},
					{"section": "Hook", "item_text": "Safety latch", "result_type": "Pass/Fail/N/A"},
					{"section": "Structure", "item_text": "Girder condition", "result_type": "Condition A/B/C/D"},
				],
				**values,
			}
		)
		frappe.set_user("Administrator")
		return doc

	def employee(self):
		emp = insert(
			{
				"doctype": "Employee",
				"first_name": "P1 Inspector",
				"gender": frappe.get_all("Gender", pluck="name", limit=1)[0],
				"date_of_birth": "1990-01-01",
				"date_of_joining": "2020-01-01",
				"company": self.company,
				"is_inspector": 1,
				"inspector_category": "Senior",
			}
		)
		return emp.name

	# --- equipment ---------------------------------------------------------
	def test_client_equipment_follows_its_type(self):
		customer = frappe.get_doc("Customer", self.customer)
		customer.append("projects", {"project_code": "prj-p1", "project_name": "Plant"})
		customer.save(ignore_permissions=True)
		site = insert({**site_address(self.customer, "P1 Plant"), "projects": [{"project_code": "PRJ-P1"}]})
		self.assertEqual(site.projects[0].project_name, "Plant")  # name taken from the customer
		eq = insert(
			{
				"doctype": "Client Equipment",
				"customer": self.customer,
				"site_address": site.name,
				"equipment_type": "P1-OHC",
				"serial_no": "P1-SN-1",
				"attributes": [{"attribute_key": "capacity_t", "value": "10"}, {"attribute_key": "old", "value": "x"}],
			}
		)
		self.assertEqual([a.attribute_key for a in eq.attributes], ["capacity_t", "span"])
		self.assertEqual(eq.attributes[0].value, "10")
		self.assertEqual(eq.attributes[0].unit, "t")

	def test_client_equipment_checks(self):
		base = {"doctype": "Client Equipment", "customer": self.customer, "equipment_type": "P1-OHC"}
		with self.assertRaises(frappe.ValidationError):  # mandatory capacity missing
			insert({**base, "serial_no": "P1-SN-2"})
		with self.assertRaises(frappe.ValidationError):  # not a number
			insert({**base, "serial_no": "P1-SN-3", "attributes": [{"attribute_key": "capacity_t", "value": "ten"}]})
		insert({**base, "serial_no": "P1-SN-4", "attributes": [{"attribute_key": "capacity_t", "value": "5"}]})
		with self.assertRaises(frappe.ValidationError):  # duplicate serial
			insert({**base, "serial_no": "P1-SN-4", "attributes": [{"attribute_key": "capacity_t", "value": "5"}]})

		other = insert({"doctype": "Customer", "customer_name": "P1 Other", "customer_type": "Company"})
		site = insert(site_address(other.name, "Elsewhere"))
		with self.assertRaises(frappe.ValidationError):  # site of another customer
			insert({**base, "serial_no": "P1-SN-5", "site_address": site.name,
					"attributes": [{"attribute_key": "capacity_t", "value": "5"}]})

	def test_customer_projects_reach_their_sites(self):
		customer = frappe.get_doc("Customer", self.customer)
		customer.append("projects", {"project_code": " prj-p1 ", "project_name": "Yard"})
		customer.save(ignore_permissions=True)
		self.assertEqual(customer.projects[-1].project_code, "PRJ-P1")
		site = insert({**site_address(self.customer, "P1 Yard"), "projects": [{"project_code": "PRJ-P1"}]})

		customer.projects[-1].project_name = "Yard extension"
		customer.save(ignore_permissions=True)
		self.assertEqual(frappe.get_doc("Address", site.name).projects[0].project_name, "Yard extension")

		with self.assertRaises(frappe.ValidationError):  # a site still uses it
			customer.projects = [p for p in customer.projects if p.project_code != "PRJ-P1"]
			customer.save(ignore_permissions=True)

	def test_project_codes_are_checked(self):
		customer = frappe.get_doc("Customer", self.customer)
		customer.append("projects", {"project_code": "PRJ-P1"})
		customer.save(ignore_permissions=True)
		other = insert({"doctype": "Customer", "customer_name": "P1 Other", "customer_type": "Company"})
		with self.assertRaises(frappe.ValidationError):  # another customer's code
			other.append("projects", {"project_code": "prj-p1"})
			other.save()
		with self.assertRaises(frappe.ValidationError):  # the same code twice
			insert({"doctype": "Customer", "customer_name": "P1 Twice", "customer_type": "Company",
					"projects": [{"project_code": "PRJ-T"}, {"project_code": "prj-t"}]})
		with self.assertRaises(frappe.ValidationError):  # not a project of the site's customer
			insert({**site_address(other.name, "P1 Other site"), "projects": [{"project_code": "PRJ-P1"}]})

	def test_rename_keeps_code_and_links(self):
		eq = insert({"doctype": "Client Equipment", "customer": self.customer, "equipment_type": "P1-OHC",
					 "serial_no": "P1-SN-R", "attributes": [{"attribute_key": "capacity_t", "value": "5"}]})
		frappe.rename_doc("Equipment Type", "P1-OHC", "P1-OHC2")
		self.assertEqual(frappe.db.get_value("Equipment Type", "P1-OHC2", "type_code"), "P1-OHC2")
		self.assertEqual(frappe.db.get_value("Client Equipment", eq.name, "equipment_type"), "P1-OHC2")
		frappe.rename_doc("Equipment Type", "P1-OHC2", "P1-OHC")

	def test_equipment_type_keys_are_checked(self):
		doc = frappe.get_doc("Equipment Type", "P1-OHC")
		doc.append("attributes", {"attribute_key": "Capacity T", "label": "Dup"})
		with self.assertRaises(frappe.ValidationError):
			doc.save()

	# --- standards and templates -----------------------------------------------
	def test_limits_are_checked(self):
		doc = frappe.get_doc("Reference Standard", "P1-STD")
		doc.append("acceptance_criteria", {"parameter": "Bad", "min_value": 9, "max_value": 1})
		with self.assertRaises(frappe.ValidationError):
			doc.save()

	def test_measured_item_takes_the_most_specific_limits(self):
		row = self.template().items[0]
		self.assertEqual((row.min_value, row.max_value, row.unit), (0, 5, "%"))

	def test_measured_item_needs_limits(self):
		with self.assertRaises(frappe.ValidationError):
			self.template(items=[{"section": "S", "item_text": "Load", "result_type": "Measured Value"}])

	def test_template_entry_is_cleaned(self):
		doc = self.template(
			template_code=" p1-clean ",
			items=[
				{"section": " Hook ", "item_text": "Latch  works", "result_type": "Pass/Fail/N/A",
				 "reference_standard": "P1-STD", "parameter": "Hook wear", "min_value": 1},
				{"section": "hook", "item_text": "Throat", "result_type": "Measured Value", "min_value": 0,
				 "max_value": 3, "unit": " mm "},
			],
		)
		self.assertEqual(doc.name, "P1-CLEAN-v1")
		latch, throat = doc.items
		self.assertEqual((latch.section, latch.item_text, throat.section, throat.unit), ("Hook", "Latch works", "Hook", "mm"))
		self.assertEqual((latch.reference_standard, latch.parameter, latch.min_value), (None, None, None))

	def test_template_refuses_wrong_entries(self):
		row = {"section": "Hook", "item_text": "Latch"}
		bad = [
			{"items": [row, {**row, "section": "hook ", "item_text": "latch"}]},  # same item twice
			{"items": [{**row, "result_type": "Measured Value", "min_value": 0, "max_value": 3}]},  # no unit
			{"items": [{**row, "result_type": "Measured Value", "parameter": "Hook wear"}]},  # no standard
		]
		for values in bad:
			with self.assertRaises(frappe.ValidationError):
				self.template(**values)

		frappe.set_user("Administrator")  # a failed template() leaves the preparer logged in
		insert({"doctype": "Equipment Type", "type_code": "P1-FLT", "type_name": "P1 Forklift",
				"equipment_category": "P1 Lifting"})
		method = frappe.get_doc("Inspection Method", "P1-VT")
		method.append("equipment_types", {"equipment_type": "P1-FLT"})
		method.save()
		with self.assertRaises(frappe.ValidationError):  # method is not for overhead cranes any more
			self.template()

	def test_only_the_approved_current_version_is_used(self):
		v1 = self.template()
		self.assertEqual((v1.name, v1.version), ("P1-CL-v1", 1))
		self.assertIsNone(get_current_template("P1-OHC", "P1-VT"))

		v1 = approve(v1)
		self.assertEqual([s.step for s in v1.approval_signatures], ["Prepared", "Reviewed", "Approved"])
		self.assertEqual(get_current_template("P1-OHC", "P1-VT"), "P1-CL-v1")

		v2 = self.template()
		self.assertEqual(v2.name, "P1-CL-v2")
		self.assertEqual(get_current_template("P1-OHC", "P1-VT"), "P1-CL-v1")  # draft not used
		approve(v2)
		self.assertEqual(get_current_template("P1-OHC", "P1-VT"), "P1-CL-v2")
		self.assertEqual(frappe.db.get_value("Inspection Checklist Template", "P1-CL-v1", "is_current"), 0)

	def test_template_needs_an_approved_procedure(self):
		frappe.set_user(PREPARER)
		proc = insert({"doctype": "Inspection Procedure", "procedure_code": "P1-IP", "title": "Crane procedure"})
		frappe.set_user("Administrator")
		with self.assertRaises(frappe.ValidationError):
			self.template(inspection_procedure=proc.name)
		approve(proc)
		self.assertEqual(self.template(inspection_procedure=proc.name).inspection_procedure, "P1-IP-v1")

	def test_reviewer_cannot_review_own_template(self):
		frappe.set_user(REVIEWER)
		doc = insert({"doctype": "Inspection Checklist Template", "template_code": "P1-OWN", "template_name": "Own",
					  "equipment_type": "P1-OHC", "items": [{"section": "S", "item_text": "x"}]})
		act(doc, REVIEWER, "Prepare")
		with self.assertRaises(frappe.ValidationError):
			act(doc, REVIEWER, "Review")

	# --- inspectors --------------------------------------------------------
	def competency(self, employee, **values):
		if isinstance(values.get("inspection_type"), str):
			values["inspection_type"] = [
				{"inspection_type": t.strip()} for t in values["inspection_type"].split(",")
			]
		return insert(
			{
				"doctype": "Inspector Competency",
				"employee": employee,
				"issue_date": add_days(today(), -30),
				"expiry_date": add_months(today(), 12),
				"equipment_type": "P1-OHC",
				**values,
			}
		)

	def authorization(self, employee, **values):
		from inspection.inspection.doctype.inspector_qualification.inspector_qualification import qualify

		scope = values.get("scope") or [{"equipment_type": "P1-OHC"}]
		qualify(employee, [r["equipment_type"] for r in scope], values.get("inspector_category", "Senior"))
		frappe.set_user(REVIEWER)
		doc = insert(
			{
				"doctype": "Inspector Authorization",
				"employee": employee,
				"inspector_category": "Senior",
				"valid_from": today(),
				"valid_to": add_months(today(), 6),
				"scope": [{"equipment_type": "P1-OHC"}],
				**values,
			}
		)
		frappe.set_user("Administrator")
		return doc

	def test_authorization_rests_on_a_competency(self):
		emp = self.employee()
		with self.assertRaises(frappe.ValidationError):
			self.authorization(emp)

		competency = self.competency(emp)
		auth = self.authorization(emp)
		self.assertEqual(auth.scope[0].competency, competency.name)
		self.assertFalse(is_authorized(emp, "P1-OHC"))  # not approved yet

		act(auth, REVIEWER, "Prepare")
		act(auth, GM, "Approve")
		frappe.set_user("Administrator")
		self.assertTrue(is_authorized(emp, "P1-OHC", "P1-VT", "PER"))
		self.assertFalse(is_authorized(emp, "P1-OHC", on_date=add_months(today(), 7)))

		frappe.db.set_value("Inspector Competency", competency.name, "expiry_date", add_days(today(), -1))
		self.assertFalse(is_authorized(emp, "P1-OHC"))  # competency lapsed

	def test_authorization_cannot_outlast_the_competency(self):
		emp = self.employee()
		self.competency(emp, expiry_date=add_months(today(), 2))
		with self.assertRaises(frappe.ValidationError):
			self.authorization(emp)

	def test_competency_scope_must_match(self):
		emp = self.employee()
		self.competency(emp, inspection_type="DES")
		with self.assertRaises(frappe.ValidationError):
			self.authorization(emp, scope=[{"equipment_type": "P1-OHC", "inspection_type": "PER"}])

	def test_scope_row_takes_several_inspection_types(self):
		emp = self.employee()
		self.competency(emp, inspection_type="PER")
		row = {"equipment_type": "P1-OHC", "inspection_type": "PER, INI"}
		with self.assertRaises(frappe.ValidationError):  # no competency covers INI
			self.authorization(emp, scope=[row])

		ini = self.competency(emp, inspection_type="INI", expiry_date=add_months(today(), 8))
		auth = self.authorization(emp, scope=[{**row, "inspection_type": "PER, INI, PER"}])
		self.assertEqual(auth.scope[0].inspection_type, "PER, INI")
		self.assertEqual(auth.scope[0].competency, ini.name)
		act(auth, REVIEWER, "Prepare")
		act(auth, GM, "Approve")
		frappe.set_user("Administrator")
		self.assertTrue(is_authorized(emp, "P1-OHC", inspection_type="PER"))
		self.assertTrue(is_authorized(emp, "P1-OHC", inspection_type="INI"))
		self.assertFalse(is_authorized(emp, "P1-OHC", inspection_type="TYP"))

	def test_competency_and_qualification_take_several_types(self):
		from inspection.inspection.doctype.inspector_qualification.inspector_qualification import (
			find_qualification,
			qualify,
		)

		emp = self.employee()
		competency = self.competency(emp, inspection_type="PER,INI, PER")
		self.assertEqual([r.inspection_type for r in competency.inspection_type], ["PER", "INI"])
		with self.assertRaises(frappe.ValidationError):
			self.competency(emp, inspection_type="PER, NOPE")

		qualify(emp, "P1-OHC")
		name = find_qualification(emp, "P1-OHC")
		frappe.db.set_value("Qualification Scope", {"parent": name}, "inspection_type", "PER, INI")
		self.assertEqual(find_qualification(emp, "P1-OHC", inspection_type="INI"), name)
		self.assertIsNone(find_qualification(emp, "P1-OHC", inspection_type="TYP"))

	def test_pick_list_follows_the_inspection_type(self):
		from inspection.inspection.doctype.inspector_authorization.inspector_authorization import (
			authorized_for_equipment,
			inspector_query,
		)

		emp = self.employee()
		self.competency(emp)
		auth = self.authorization(emp, scope=[{"equipment_type": "P1-OHC", "inspection_type": "PER, INI"}])
		act(auth, REVIEWER, "Prepare")
		act(auth, GM, "Approve")
		frappe.set_user("Administrator")

		def listed(inspection_type):
			rows = [{"equipment_type": "P1-OHC", "inspection_type": inspection_type}]
			return emp in [r[0] for r in inspector_query("Employee", emp, "name", 0, 50, {"equipment": rows})]

		self.assertTrue(listed("PER"))
		self.assertTrue(listed("INI"))
		self.assertFalse(listed("TYP"))
		self.assertTrue(authorized_for_equipment(emp, "P1-OHC", today()))

	def test_inspector_cannot_edit_masters(self):
		make_user("p1-inspector@example.com", "Inspector")
		frappe.set_user("p1-inspector@example.com")
		for doctype in ("Equipment Type", "Reference Standard", "Inspector Authorization", "Client Equipment"):
			self.assertFalse(frappe.has_permission(doctype, "create"), doctype)
		self.assertTrue(frappe.has_permission("Equipment Type", "read"))

	# --- company test equipment ------------------------------------------------
	def test_calibration_status(self):
		doc = frappe.new_doc("Asset")
		for expiry, status in (
			(add_months(today(), 6), "Valid"),
			(add_months(today(), 2), "Due"),
			(add_days(today(), -1), "Expired"),
		):
			doc.update({"requires_calibration": 1, "calibration_expiry": expiry})
			set_calibration_status(doc)
			self.assertEqual(doc.calibration_status, status)
		doc.requires_calibration = 0
		set_calibration_status(doc)
		self.assertEqual(doc.calibration_status, "Not Required")

	def test_seed_data(self):
		self.assertTrue(frappe.db.exists("Inspection Type", "PER"))
		self.assertEqual(frappe.db.get_value("Inspector Category", "Manager", "level"), 3)
		self.assertTrue(frappe.db.exists("Workflow", "Checklist Template Sign-off"))


def site_address(customer, title):
	return {"doctype": "Address", "address_title": title, "address_type": "Site", "address_line1": title,
			"city": "Jubail", "country": "Saudi Arabia", "links": [{"link_doctype": "Customer", "link_name": customer}]}
