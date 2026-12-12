"""Phase 1 green scenario: an administrator sets up overhead-crane inspection without code."""

import json

import frappe
from frappe.model.workflow import apply_workflow
from frappe.utils import add_days, add_months, today

from inspection.doctype_triggers.assets.asset.asset import set_calibration_status
from inspection.inspection.doctype.inspection_checklist_template.inspection_checklist_template import (
	get_current_template,
)
from inspection.inspection.doctype.inspector_authorization.inspector_authorization import is_authorized
from inspection.doc_builder.stories import STORIES, STORIES_AR

TITLE = "Phase 1: Inspection master data"
TITLE_AR = "المرحلة 1: البيانات الأساسية للفحص"
DOC_CODE = "QF-GS-1"
FILE_NAME = "GS-P1-Master-Data.pdf"
SCOPE = "BR4 (equipment types, checklists), BR5, BR14 (list of activities). Decisions D2 and D3 kept configurable."

USERS = {
	"Admin (System Manager)": "gs1-admin@example.com",
	"Senior Inspection Engineer": "gs1-senior@example.com",
	"Technical Manager": "gs1-technical@example.com",
	"Quality Manager": "gs1-quality@example.com",
	"General Manager": "gs1-general@example.com",
}
ROLES = {
	"gs1-admin@example.com": ("System Manager", "Sales Master Manager"),
	"gs1-senior@example.com": ("Senior Inspection Engineer",),
	"gs1-technical@example.com": ("Technical Manager",),
	"gs1-quality@example.com": ("Quality Manager",),
	"gs1-general@example.com": ("General Manager",),
}
ADMIN, SENIOR, TM, QM, GM = USERS.values()


def run():
	for email, roles in ROLES.items():
		if not frappe.db.exists("User", email):
			frappe.get_doc(
				{"doctype": "User", "email": email, "first_name": "GS " + email.split("@")[0][4:].title(),
				 "send_welcome_email": 0}
			).insert(ignore_permissions=True)
		frappe.get_doc("User", email).add_roles(*roles)

	steps = []
	stories = iter(zip(STORIES["1"], STORIES_AR["1"], strict=True))

	def step(role, action, expected, check):
		story, story_ar = next(stories)
		actual, passed = check()
		steps.append({"role": role, "action": action, "story": story, "story_ar": story_ar,
					  "expected": expected, "actual": actual, "passed": passed})

	def as_user(user, values):
		frappe.set_user(user)
		return frappe.get_doc(values).insert()

	def act(doc, user, action):
		frappe.set_user(user)
		return apply_workflow(frappe.get_doc(doc.doctype, doc.name).as_dict(), action)

	def crane_type():
		as_user(ADMIN, {"doctype": "Equipment Category", "category_name": "GS Lifting Equipment"})
		doc = as_user(ADMIN, {
			"doctype": "Equipment Type", "type_code": "GS-OHC", "type_name": "Overhead Crane",
			"equipment_category": "GS Lifting Equipment", "default_certificate_period": "12",
			"attributes": [
				{"attribute_key": "capacity_t", "label": "Safe Working Load", "data_type": "Float", "unit": "t",
				 "is_mandatory": 1},
				{"attribute_key": "span_m", "label": "Span", "data_type": "Float", "unit": "m"},
			],
		})
		return f"{doc.type_name}: {', '.join(a.label for a in doc.attributes)}", len(doc.attributes) == 2

	step("Admin", "Create equipment category and type 'Overhead Crane' with attributes", "Saved with its attributes", crane_type)

	def standard():
		doc = as_user(TM, {
			"doctype": "Reference Standard", "standard_code": "GS-ASME-B30.2", "title": "Overhead and gantry cranes",
			"authority": "ASME", "current_version": "2022",
			"acceptance_criteria": [{"parameter": "Hook throat opening increase", "equipment_type": "GS-OHC",
									 "min_value": 0, "max_value": 5, "unit": "%", "is_mandatory": 1}],
		})
		c = doc.acceptance_criteria[0]
		return f"{doc.name}: {c.parameter} {c.min_value:g}-{c.max_value:g} {c.unit}", c.max_value == 5

	step("Technical Manager", "Create a reference standard with a measurable limit", "Standard saved with its acceptance criterion", standard)

	def method():
		if not frappe.db.exists("Asset Category", "GS Load Cell"):
			frappe.set_user("Administrator")
			cat = frappe.get_doc({"doctype": "Asset Category", "asset_category_name": "GS Load Cell"})
			cat.flags.ignore_mandatory = True
			cat.insert()
		doc = as_user(TM, {"doctype": "Inspection Method", "method_code": "GS-VLT", "method_name": "Visual and load test",
						   "reference_standard": "GS-ASME-B30.2", "equipment_types": [{"equipment_type": "GS-OHC"}],
						   "test_equipment_categories": [{"asset_category": "GS Load Cell"}]})
		cats = [r.asset_category for r in doc.test_equipment_categories]
		ok = cats == ["GS Load Cell"] and bool(frappe.db.exists("Inspection Type", "PER"))
		return f"{doc.method_name}; required test equipment: {', '.join(cats)}; inspection type PER available", ok

	step("Technical Manager", "Create the inspection method with its required test equipment category; pick the inspection type",
		 "Method linked to the standard and asks for a Load Cell category; type selectable", method)

	def template():
		doc = as_user(SENIOR, {
			"doctype": "Inspection Checklist Template", "template_code": "GS-CL-OHC", "template_name": "Overhead crane periodic",
			"equipment_type": "GS-OHC", "inspection_method": "GS-VLT",
			"items": [
				{"section": "Hook", "item_text": "Hook throat opening", "result_type": "Measured Value",
				 "reference_standard": "GS-ASME-B30.2", "parameter": "Hook throat opening increase", "requires_photo": 1},
				{"section": "Hook", "item_text": "Safety latch present and working"},
				{"section": "Structure", "item_text": "Girders and end carriages", "result_type": "Condition A/B/C/D"},
			],
		})
		act(doc, SENIOR, "Prepare")
		act(doc, TM, "Review")
		act(doc, QM, "Approve")
		frappe.set_user("Administrator")
		current = get_current_template("GS-OHC", "GS-VLT")
		limit = frappe.get_doc("Inspection Checklist Template", doc.name).items[0]
		return (f"{current} approved and current; measured item limits {limit.min_value:g}-{limit.max_value:g} {limit.unit} "
				"taken from the standard"), current == doc.name

	step("Senior Engineer, TM, QM", "Create checklist template v1 and approve it", "Version 1 Approved and current", template)

	def client_crane():
		customer = as_user(ADMIN, {"doctype": "Customer", "customer_name": "GS Client Steel Co.", "customer_type": "Company",
								   "projects": [{"project_code": "GS1-PRJ-01", "project_name": "Rolling mill upgrade"}]})
		site = as_user(ADMIN, {"doctype": "Address", "address_title": "Rolling mill", "address_type": "Site",
							   "address_line1": "Rolling mill", "city": "Jubail", "country": "Saudi Arabia",
							   "links": [{"link_doctype": "Customer", "link_name": customer.name}],
							   "projects": [{"project_code": "GS1-PRJ-01"}]})
		eq = as_user(ADMIN, {"doctype": "Client Equipment", "customer": customer.name, "site_address": site.name,
							 "equipment_type": "GS-OHC", "serial_no": "GS-CR-0001", "manufacturer": "Demag",
							 "attributes": [{"attribute_key": "capacity_t", "value": "20"}]})
		spec = json.loads(frappe.db.get_value("Report", "Customer Projects", "json"))
		rows = frappe.get_list("Customer", fields=[f"`tab{dt}`.`{f}`" for f, dt in spec["fields"]], as_list=True,
							   filters=spec["filters"] + [["Customer Project", "project_code", "=", "GS1-PRJ-01"]])
		in_report = [list(r) for r in rows] == [[customer.name, customer.customer_name, "GS1-PRJ-01", "Rolling mill upgrade", 1]]
		ok = eq.site_address == site.name and site.projects[0].project_name == "Rolling mill upgrade" and in_report
		project = f"{site.projects[0].project_code} {site.projects[0].project_name}"
		report = "listed in Customer Projects" if in_report else "missing from Customer Projects"
		return f"{eq.name}, serial {eq.serial_no}, SWL {eq.attributes[0].value} t at {site.address_title} (project {project}, {report})", ok

	step("Admin", "Add a customer site address and a client crane", "Site lists a project picked from the customer's projects; the project shows in the Customer Projects report; equipment linked to customer, site and type", client_crane)

	def instrument():
		frappe.set_user(ADMIN)
		asset = frappe.new_doc("Asset")
		asset.update({"asset_category": "GS Load Cell", "requires_calibration": 1, "calibration_certificate_no": "GS-CAL-778",
					  "calibration_date": add_days(today(), -10), "calibration_expiry": add_months(today(), 11)})
		set_calibration_status(asset)
		usable_rule = asset.calibration_status == "Valid"
		return (f"Load cell (category {asset.asset_category}), calibration GS-CAL-778, expires {asset.calibration_expiry}, status {asset.calibration_status}",
				usable_rule)

	step("Admin", "Register a test instrument with a valid calibration", "Calibration number, expiry and status Valid", instrument)

	def inspector():
		frappe.set_user("Administrator")
		emp = frappe.get_doc({
			"doctype": "Employee", "first_name": "GS Inspector", "gender": frappe.get_all("Gender", pluck="name", limit=1)[0],
			"date_of_birth": "1990-01-01", "date_of_joining": "2020-01-01",
			"company": frappe.defaults.get_global_default("company"), "is_inspector": 1, "inspector_category": "Senior",
		}).insert()
		as_user(TM, {"doctype": "Inspector Competency", "employee": emp.name, "certification_no": "GS-LEEA-123",
					 "issue_date": add_days(today(), -60), "expiry_date": add_months(today(), 24),
					 "equipment_type": "GS-OHC"})
		from inspection.inspection.doctype.inspector_qualification.inspector_qualification import qualify

		qualify(emp.name, "GS-OHC")
		auth = as_user(TM, {"doctype": "Inspector Authorization", "employee": emp.name, "inspector_category": "Senior",
							"valid_from": today(), "valid_to": add_months(today(), 12),
							"scope": [{"equipment_type": "GS-OHC", "inspection_method": "GS-VLT"}]})
		act(auth, TM, "Prepare")
		act(auth, GM, "Approve")
		frappe.set_user("Administrator")
		ok = is_authorized(emp.name, "GS-OHC", "GS-VLT", "PER")
		return f"{auth.name} approved; {emp.employee_name} may inspect overhead cranes until {auth.valid_to}", ok

	step("Technical Manager, GM", "Record competency and authorize the inspector", "Authorization active with its validity dates", inspector)

	def rename_code():
		frappe.set_user(ADMIN)
		crane = frappe.db.get_value("Client Equipment", {"serial_no": "GS-CR-0001"}, "name")
		frappe.rename_doc("Equipment Type", "GS-OHC", "GS-OHC-01")
		code = frappe.db.get_value("Equipment Type", "GS-OHC-01", "type_code")
		linked = frappe.db.get_value("Client Equipment", crane, "equipment_type")
		return f"Renamed GS-OHC to GS-OHC-01; Type Code {code}; crane {crane} now points to {linked}", code == linked == "GS-OHC-01"

	step("Admin", "Correct a wrong equipment type code with Rename", "Code field and every linked document follow the new code", rename_code)

	return steps, []
