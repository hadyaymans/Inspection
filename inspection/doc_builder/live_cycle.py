"""Full-cycle data for the development site, KEPT on the site (user, 2026-12-12): phases 0 to 5 run end to end
the way the company would use them, by named people with their own logins, through the same functions the
screens call. Nothing is rolled back, so the result can be opened and tried by hand afterwards.

    bench --site <site> execute inspection.doc_builder.live_cycle.run

Runs once (it stops if the demo client already exists). All names, companies and e-mails are fictional; the
e-mail addresses end in .example, and any e-mail the run queues to them is cancelled so nothing is sent.
Every login below uses the password PASSWORD.
"""

import base64
import io

import frappe
from frappe.model.workflow import apply_workflow
from frappe.utils import add_days, add_months, add_to_date, getdate, now_datetime, today
from frappe.utils.password import update_password

PASSWORD = "Demo@2026!"
STAFF_DOMAIN = "nds-inspection.example"
STAFF = {  # email local part: (first name, last name, roles, employee?)
	"omar.haddad": ("Omar", "Haddad", ("Sales User",), False),
	"khaled.mansour": ("Khaled", "Mansour", ("Technical Manager",), True),
	"rania.fawzi": ("Rania", "Fawzi", ("Senior Inspection Engineer", "Employee"), True),
	"yousef.nabil": ("Yousef", "Nabil", ("Inspector", "Employee"), True),
	"ahmed.samir": ("Ahmed", "Samir", ("Inspector", "Employee"), True),
	"mahmoud.saleh": ("Mahmoud", "Saleh", ("General Manager",), False),
	"dina.farouk": ("Dina", "Farouk", ("Quality Manager",), False),
	"hala.mostafa": ("Hala", "Mostafa", ("Accounts User",), False),
	"tamer.adel": ("Tamer", "Adel", ("Purchase User", "Stock User"), False),
	"salma.hussein": ("Salma", "Hussein", ("HR Manager", "HR User"), False),
}
CLIENT_A, CLIENT_B = "Al Noor Cement Company", "Gulf Coast Steel Works"
PORTAL_A, PORTAL_B = "procurement@alnoor-cement.example", "maintenance@gulfcoast-steel.example"


def staff(key):
	return f"{key}@{STAFF_DOMAIN}"


SALES, TM, SENIOR, YOUSEF, AHMED, GM, QM, ACCOUNTS, BUYER, HR = (staff(k) for k in STAFF)
HIRE = staff("karim.adel")  # hired during phase 5
LOG = []


def note(text):
	LOG.append(text)
	print(text)


def as_(user, fn, *args, **kwargs):
	frappe.set_user(user)
	try:
		return fn(*args, **kwargs)
	finally:
		frappe.set_user("Administrator")


def act(user, doc, action):
	return as_(user, apply_workflow, frappe.get_doc(doc.doctype, doc.name), action)


def new(user, values):
	return as_(user, lambda: frappe.get_doc(values).insert())


def submit(user, doc):
	return as_(user, lambda: frappe.get_doc(doc.doctype, doc.name).submit())


def refused(user, fn, *args):
	"""Run something that must be refused; return the system's message (or None if it went through)."""
	frappe.db.savepoint("live_refusal")
	try:
		as_(user, fn, *args)
	except (frappe.ValidationError, frappe.PermissionError) as e:
		frappe.db.rollback(save_point="live_refusal")
		frappe.clear_messages()
		return frappe.utils.strip_html(str(e))
	return None


def pdf(title, lines):
	"""A small real PDF (accreditation certificate, programme...) for the documents library."""
	from frappe.utils.pdf import get_chrome_pdf

	body = "".join(f"<p>{line}</p>" for line in lines)
	html = f"<html><body style='font-family:sans-serif;padding:40px'><h1>{title}</h1>{body}</body></html>"
	return get_chrome_pdf(None, html, {}, None, pdf_generator="chrome")


def photo(label):
	"""A site photo placeholder with its caption, as a real PNG file."""
	from PIL import Image, ImageDraw

	img = Image.new("RGB", (640, 420), (214, 219, 223))
	draw = ImageDraw.Draw(img)
	draw.rectangle((20, 20, 620, 400), outline=(90, 98, 105), width=4)
	draw.text((40, 190), label, fill=(30, 30, 30))
	buffer = io.BytesIO()
	img.save(buffer, "PNG")
	return save_file(f"{frappe.scrub(label)}.png", buffer.getvalue(), private=1)


def save_file(name, content, private=1, doctype=None, docname=None):
	return frappe.get_doc({"doctype": "File", "file_name": name, "content": content, "is_private": private,
						   "attached_to_doctype": doctype, "attached_to_name": docname}).insert(
		ignore_permissions=True).file_url


# ====================================================================== phase 0: people
def people(company):
	for key, (first, last, roles, _emp) in STAFF.items():
		email = staff(key)
		if not frappe.db.exists("User", email):
			frappe.get_doc({"doctype": "User", "email": email, "first_name": first, "last_name": last,
							"send_welcome_email": 0}).insert(ignore_permissions=True)
		frappe.get_doc("User", email).add_roles(*roles)
		update_password(email, PASSWORD)
	gender = frappe.get_all("Gender", pluck="name", limit=1)[0]
	employees = {}
	for key, (first, last, _roles, is_emp) in STAFF.items():
		if not is_emp:
			continue
		inspector = key in ("rania.fawzi", "yousef.nabil", "ahmed.samir")
		emp = frappe.db.get_value("Employee", {"user_id": staff(key)}) or frappe.get_doc({
			"doctype": "Employee", "first_name": first, "last_name": last, "gender": gender,
			"date_of_birth": "1988-04-12", "date_of_joining": "2019-02-01", "company": company,
			"user_id": staff(key), "is_inspector": int(inspector),
			"inspector_category": "Senior" if key != "ahmed.samir" else "Junior",
			"designation": None,
		}).insert(ignore_permissions=True).name
		employees[key] = emp
	note(f"Phase 0: {len(STAFF)} staff logins ({', '.join(staff(k) for k in STAFF)}), "
		 f"{len(employees)} employees, password {PASSWORD}")
	return employees


# ====================================================================== phase 1: master data
def master_data(company, employees):
	group = "Services" if frappe.db.exists("Item Group", "Services") else frappe.db.get_value("Item Group", {"is_group": 0})
	for code, name in (("SVC-CRANE-INSP", "Crane periodic inspection"), ("SVC-FLT-INSP", "Forklift periodic inspection")):
		if not frappe.db.exists("Item", code):
			frappe.get_doc({"doctype": "Item", "item_code": code, "item_name": name, "item_group": group,
							"is_stock_item": 0, "stock_uom": "Nos", "is_sales_item": 1}).insert(ignore_permissions=True)
	for cat in ("Cranes and Hoists", "Industrial Trucks"):
		if not frappe.db.exists("Equipment Category", cat):
			frappe.get_doc({"doctype": "Equipment Category", "category_name": cat}).insert(ignore_permissions=True)
	types = {
		"EOT": ("Electric Overhead Travelling Crane", "Cranes and Hoists", "SVC-CRANE-INSP"),
		"MOB": ("Mobile Crane", "Cranes and Hoists", "SVC-CRANE-INSP"),
		"FLT": ("Forklift Truck", "Industrial Trucks", "SVC-FLT-INSP"),
	}
	for code, (name, cat, item) in types.items():
		frappe.get_doc({"doctype": "Equipment Type", "type_code": code, "type_name": name, "equipment_category": cat,
						"default_certificate_period": "12", "service_item": item,
						"attributes": [{"attribute_key": "swl_t", "label": "Safe Working Load", "data_type": "Float",
										"unit": "t", "is_mandatory": 1}]}).insert(ignore_permissions=True)
	new(TM, {"doctype": "Reference Standard", "standard_code": "BS-7121", "title": "Code of practice for the safe use of cranes",
			 "authority": "BSI", "current_version": "2016", "acceptance_criteria": [
				 {"parameter": "Hook throat opening increase", "min_value": 0, "max_value": 5, "unit": "%", "is_mandatory": 1},
				 {"parameter": "Wire rope diameter reduction", "min_value": 0, "max_value": 10, "unit": "%", "is_mandatory": 1}]})
	new(TM, {"doctype": "Reference Standard", "standard_code": "ISO-3691-1", "title": "Industrial trucks — Safety requirements",
			 "authority": "ISO", "current_version": "2011", "acceptance_criteria": [
				 {"parameter": "Fork blade thickness wear", "min_value": 0, "max_value": 10, "unit": "%", "is_mandatory": 1},
				 {"parameter": "Mast drift in 10 minutes", "min_value": 0, "max_value": 50, "unit": "mm"}]})
	new(TM, {"doctype": "Inspection Method", "method_code": "VPL", "method_name": "Visual examination and proof load test",
			 "reference_standard": "BS-7121", "equipment_types": [{"equipment_type": "EOT"}, {"equipment_type": "MOB"}]})
	new(TM, {"doctype": "Inspection Method", "method_code": "VFT", "method_name": "Visual and functional test",
			 "reference_standard": "ISO-3691-1", "equipment_types": [{"equipment_type": "FLT"}]})

	crane_items = [
		{"section": "Hook block", "item_text": "Hook throat opening", "result_type": "Measured Value", "is_mandatory": 1,
		 "reference_standard": "BS-7121", "parameter": "Hook throat opening increase", "requires_photo": 1},
		{"section": "Hook block", "item_text": "Safety latch fitted and working", "result_type": "Pass/Fail/N/A", "is_mandatory": 1},
		{"section": "Wire rope", "item_text": "Rope diameter at most worn section", "result_type": "Measured Value",
		 "is_mandatory": 1, "reference_standard": "BS-7121", "parameter": "Wire rope diameter reduction"},
		{"section": "Structure", "item_text": "Girders, end carriages and connections", "result_type": "Condition A/B/C/D"},
		{"section": "Controls", "item_text": "Limit switches and emergency stop", "result_type": "Pass/Fail/N/A", "is_mandatory": 1},
		{"section": "Load test", "item_text": "Proof load at 110 % SWL held 10 minutes", "result_type": "Pass/Fail/N/A", "is_mandatory": 1},
	]
	forklift_items = [
		{"section": "Forks", "item_text": "Fork blade thickness at heel", "result_type": "Measured Value", "is_mandatory": 1,
		 "reference_standard": "ISO-3691-1", "parameter": "Fork blade thickness wear", "requires_photo": 1},
		{"section": "Mast", "item_text": "Mast drift with rated load", "result_type": "Measured Value",
		 "reference_standard": "ISO-3691-1", "parameter": "Mast drift in 10 minutes"},
		{"section": "Mast", "item_text": "Lift chains and anchors", "result_type": "Condition A/B/C/D", "is_mandatory": 1},
		{"section": "Safety", "item_text": "Brakes, horn, lights and seat belt", "result_type": "Pass/Fail/N/A", "is_mandatory": 1},
	]
	templates = []
	for code, name, etype, method, items in (
		("CL-EOT", "EOT crane periodic examination", "EOT", "VPL", crane_items),
		("CL-MOB", "Mobile crane periodic examination", "MOB", "VPL", crane_items),
		("CL-FLT", "Forklift periodic examination", "FLT", "VFT", forklift_items),
	):
		t = new(SENIOR, {"doctype": "Inspection Checklist Template", "template_code": code, "template_name": name,
						 "equipment_type": etype, "inspection_method": method, "items": items})
		act(SENIOR, t, "Prepare")
		act(TM, t, "Review")
		act(QM, t, "Approve")
		templates.append(t.name)

	activities = {
		"crane": ("Periodic inspection of cranes and hoists", "PER", "Cranes and Hoists"),
		"forklift": ("Periodic inspection of forklift trucks", "PER", "Industrial Trucks"),
		"heavy": ("Initial inspection and load test of cranes over 50 t", "INI", "Cranes and Hoists"),
	}
	for name, itype, cat in activities.values():
		frappe.get_doc({"doctype": "Inspection Activity", "activity_name": name, "inspection_type": itype,
						"equipment_category": cat, "published_on_website": 1}).insert(ignore_permissions=True)

	scopes = {"rania.fawzi": ("EOT", "MOB", "FLT"), "yousef.nabil": ("EOT", "MOB", "FLT"), "ahmed.samir": ("FLT", "EOT")}
	for key, etypes in scopes.items():
		emp = employees[key]
		for etype in etypes:
			new(TM, {"doctype": "Inspector Competency", "employee": emp, "issue_date": add_months(today(), -14),
					 "expiry_date": add_months(today(), 22), "equipment_type": etype,
					 "certification_no": f"LEEA-{emp[-4:]}-{etype}"})
		from inspection.inspection.doctype.inspector_qualification.inspector_qualification import qualify

		qualify(emp, list(etypes), frappe.db.get_value("Employee", emp, "inspector_category"))
		auth = new(TM, {"doctype": "Inspector Authorization", "employee": emp,
						"inspector_category": frappe.db.get_value("Employee", emp, "inspector_category"),
						"valid_from": today(), "valid_to": add_months(today(), 12),
						"scope": [{"equipment_type": e} for e in etypes]})
		act(TM, auth, "Prepare")
		act(GM, auth, "Approve")
	note(f"Phase 1: types EOT/MOB/FLT, standards BS-7121 and ISO-3691-1, methods VPL/VFT, checklists {templates} "
		 "approved Senior→TM→QM, 3 activities, 3 inspectors authorized by the General Manager")
	return {k: v[0] for k, v in activities.items()}


def clients():
	from inspection import portal

	def customer(name, email, projects, sites, equipment, portal_email, portal_name):
		cust = new(SALES, {"doctype": "Customer", "customer_name": name, "customer_type": "Company",
						   "customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
						   "territory": "Saudi Arabia" if frappe.db.exists("Territory", "Saudi Arabia") else None,
						   "email_id": email, "projects": [{"project_code": c, "project_name": n, "is_active": 1}
														   for c, n in projects]}).name
		site_names = {}
		for title, city, codes in sites:
			site_names[title] = new(SALES, {"doctype": "Address", "address_title": title, "address_type": "Site",
											"address_line1": title, "city": city, "country": "Saudi Arabia",
											"links": [{"link_doctype": "Customer", "link_name": cust}],
											"projects": [{"project_code": c} for c in codes]}).name
		eq = {}
		for no, etype, serial, make, model, swl, site in equipment:
			eq[no] = new(SALES, {"doctype": "Client Equipment", "customer": cust, "site_address": site_names[site],
								 "equipment_no": no, "equipment_type": etype, "serial_no": serial, "manufacturer": make,
								 "model": model, "attributes": [{"attribute_key": "swl_t", "value": swl}]}).name
		as_(SALES, portal.invite_portal_user, cust, portal_email, portal_name, send_welcome_email=0)
		update_password(portal_email, PASSWORD)
		return cust, site_names, eq

	a = customer(CLIENT_A, "info@alnoor-cement.example",
				 [("NCC-KILN", "Kiln line 2 expansion"), ("NCC-PORT", "Clinker export jetty")],
				 [("Kiln Line 2 — Yanbu plant", "Yanbu", ["NCC-KILN"]), ("Export Jetty — Yanbu port", "Yanbu", ["NCC-PORT"])],
				 [("EOT-01", "EOT", "DEM-2019-4471", "Demag", "DR-Pro 20 t", "20", "Kiln Line 2 — Yanbu plant"),
				  ("EOT-02", "EOT", "DEM-2019-4472", "Demag", "DR-Pro 20 t", "20", "Kiln Line 2 — Yanbu plant"),
				  ("MC-07", "MOB", "LIE-091-2231", "Liebherr", "LTM 1100-4.2", "100", "Export Jetty — Yanbu port"),
				  ("FL-12", "FLT", "TYT-8FD-55120", "Toyota", "8FD50N", "5", "Export Jetty — Yanbu port")],
				 PORTAL_A, "Faisal")
	b = customer(CLIENT_B, "info@gulfcoast-steel.example", [("GCS-MILL", "Rolling mill maintenance")],
				 [("Rolling Mill — Jubail", "Jubail", ["GCS-MILL"])],
				 [("FL-03", "FLT", "HYS-H50-33871", "Hyster", "H5.0FT", "5", "Rolling Mill — Jubail"),
				  ("GCS-EOT-1", "EOT", "KON-CXT-77812", "Konecranes", "CXT 10 t", "10", "Rolling Mill — Jubail")],
				 PORTAL_B, "Saeed")
	note(f"Phase 1: clients {CLIENT_A} (2 projects, 2 sites, 4 machines) and {CLIENT_B} (1 project, 2 machines); "
		 f"portal logins {PORTAL_A} and {PORTAL_B}")
	return a, b


# ====================================================================== phase 4: suppliers, equipment, capability
def suppliers(activities):
	group = "Services" if frappe.db.exists("Supplier Group", "Services") else "All Supplier Groups"
	out = {}
	for key, name, sub in (("lab", "Precision Calibration Lab", 0), ("sub", "Arabian Lifting Services", 1),
						   ("cheap", "Al Waha General Trading", 0)):
		out[key] = frappe.get_doc({"doctype": "Supplier", "supplier_name": name, "supplier_group": group,
								   "country": "Saudi Arabia", "is_subcontractor": sub,
								   "approved_activities": [{"activity": activities["heavy"]}] if sub else []}
								  ).insert(ignore_permissions=True).name
	scores = {"lab": (95, 90, 92, 80, 90), "sub": (78, 70, 80, 72, 65), "cheap": (55, 60, 40, 90, 50)}
	criteria = ("Quality of products or services", "On-time delivery", "Technical capability and accreditation",
				"Price", "Response and communication")
	weights = (30, 25, 20, 15, 10)
	for key, marks in scores.items():
		ev = new(QM, {"doctype": "Supplier Evaluation", "supplier": out[key], "evaluation_type": "Initial",
					  "criteria": [{"criterion": c, "weight": w, "score": s} for c, w, s in zip(criteria, weights, marks, strict=True)]})
		submit(QM, ev)
		ev.reload()
		note(f"Phase 4: {ev.name} {ev.supplier_name}: {ev.total_score} % → {ev.grade}")
	return out


def test_equipment(company, sup, employees):
	if not frappe.db.exists("Location", "Head Office Lab"):
		frappe.get_doc({"doctype": "Location", "location_name": "Head Office Lab"}).insert(ignore_permissions=True)
	if not frappe.db.exists("Asset Category", "Test Equipment"):
		frappe.get_doc({"doctype": "Asset Category", "asset_category_name": "Test Equipment", "accounts": [{
			"company_name": company,
			"fixed_asset_account": "1211 - Inspection and Test Equipment - NDS",
			"accumulated_depreciation_account": "1221 - Accumulated Depreciation - Equipment - NDS",
			"depreciation_expense_account": "5216 - Depreciation - NDS"}]}).insert(ignore_permissions=True)
	if not frappe.db.exists("Item", "TEST-EQUIPMENT"):
		frappe.get_doc({"doctype": "Item", "item_code": "TEST-EQUIPMENT", "item_name": "Inspection test equipment",
						"item_group": frappe.db.get_value("Item Group", {"is_group": 0}), "is_stock_item": 0,
						"is_fixed_asset": 1, "asset_category": "Test Equipment", "stock_uom": "Nos"}
					   ).insert(ignore_permissions=True)
	specs = {  # name: (value, restricted, maintenance months, calibrated months ago, valid months, accessories)
		"Load cell 25 t — LC-25-017": (38000, 1, 6, 4, 12, [("Wireless display unit", "WD-5521"), ("Shackle 25 t", "SH-25-09")]),
		"Ultrasonic thickness gauge — UTG-04": (14500, 0, 12, 10, 12, [("Dual-element probe 5 MHz", "PRB-77"), ("Step wedge", "SW-3")]),
		"Dynamometer 10 t — DYN-02": (9800, 0, 6, 13, 12, [("Carry case", "")]),
	}
	assets = {}
	for name, (value, restricted, maint, ago, valid, accessories) in specs.items():
		asset = frappe.get_doc({
			"doctype": "Asset", "asset_name": name, "item_code": "TEST-EQUIPMENT", "company": company,
			"location": "Head Office Lab", "is_existing_asset": 1, "purchase_date": "2023-03-01",
			"available_for_use_date": "2023-03-01", "gross_purchase_amount": value, "net_purchase_amount": value,
			"calculate_depreciation": 0, "service_status": "In Service", "requires_calibration": 1,
			"restricted_use": restricted, "maintenance_frequency_months": maint,
			"accessories": [{"accessory": a, "serial_no": s} for a, s in accessories],
			"device_login": "admin" if "UTG" in name else None,
		})
		asset.insert(ignore_permissions=True)
		if "UTG" in name:
			asset.device_password = "UTG04-setup!"
			asset.save(ignore_permissions=True)
		asset.submit()
		assets[name.split(" — ")[1]] = asset.name
		cal = new(TM, {"doctype": "Calibration Record", "asset": asset.name, "calibration_body": sup["lab"],
					   "certificate_no": f"PCL-{asset.name[-5:]}-{getdate(add_months(today(), -ago)).year}",
					   "calibration_date": add_months(today(), -ago), "expiry_date": add_months(today(), valid - ago),
					   "certificate_file": save_file(f"calibration-{asset.name}.pdf", pdf("Calibration certificate", [
						   f"Instrument: {name}", "Laboratory: Precision Calibration Lab (fictional)",
						   "Results within tolerance; traceable to national standards."])),
					   "results_within_tolerance": 1, "traceable": 1, "review_result": "Accepted",
					   "review_notes": "Reviewed against the manufacturer's tolerance."})
		submit(TM, cal)
	from inspection.doctype_triggers.assets.asset.asset import refresh_calibration_status

	refresh_calibration_status()
	status = {k: frappe.db.get_value("Asset", v, "calibration_status") for k, v in assets.items()}
	note(f"Phase 4: test equipment {assets}, calibration reviewed and accepted by the TM; status now {status}")

	lc, utg, dyn = assets["LC-25-017"], assets["UTG-04"], assets["DYN-02"]
	for user, values in (
		(YOUSEF, {"asset": lc, "log_type": "Preventive Maintenance", "log_date": add_months(today(), -2),
				  "performed_by": employees["yousef.nabil"], "description": "Battery replaced, cable and connectors cleaned"}),
		(SENIOR, {"asset": utg, "log_type": "Intermediate Check", "result": "OK", "performed_by": employees["rania.fawzi"],
				  "description": "Checked on step wedge 5/10/20 mm, readings within ±0.05 mm"}),
		(AHMED, {"asset": dyn, "log_type": "Fault", "performed_by": employees["ahmed.samir"],
				 "description": "Zero drifts by 40 kg; calibration also expired"}),
	):
		log = new(user, {"doctype": "Equipment Service Log", **values})
		submit(user, log)
	note(f"Phase 4: maintenance on LC-25-017, intermediate check on UTG-04, fault on DYN-02 → "
		 f"{frappe.db.get_value('Asset', dyn, 'service_status')}")

	for key in ("yousef.nabil", "ahmed.samir", "rania.fawzi"):
		new(TM, {"doctype": "Access Authorization", "employee": employees[key], "access_type": "Premises",
				 "area": "Calibration room and equipment store"})
	for key in ("yousef.nabil", "rania.fawzi"):
		new(TM, {"doctype": "Access Authorization", "employee": employees[key], "access_type": "Equipment", "asset": lc})
	software = new(TM, {"doctype": "Lab Software", "software_name": "LoadCalc Pro", "version": "3.2", "vendor": "LoadSoft (fictional)",
						"installed_on": lc, "purpose": "Reads the load cell and prints the load-test curve",
						"login_user": "lab", "password": "LoadCalc#32", "validations": [
							{"validated_on": add_days(today(), -20), "version": "3.2", "method": "Known weights 5/10/20 t",
							 "result": "Pass", "validated_by": TM}]})
	new(TM, {"doctype": "Access Authorization", "employee": employees["rania.fawzi"], "access_type": "Software",
			 "software": software.name})
	for days, result, size in ((-2, "Successful", 412.5), (-1, "Failed", 0), (0, "Successful", 415.1)):
		new(TM, {"doctype": "Backup Log", "backup_date": add_to_date(now_datetime(), days=days, hours=-3),
				 "system": "Inspection system database", "backup_type": "Full", "location": "Off-site NAS (Riyadh)",
				 "size_mb": size, "result": result, "restore_tested": int(days == 0),
				 "notes": "Disk full on NAS; space freed and backup rerun next night" if result == "Failed" else None})
	for hours, temp, hum, action in ((-72, 23.5, 48, None), (-48, 24.1, 51, None), (-24, 33.8, 55,
									  "AC unit failed; instruments moved to room 2 and AC repaired the same day"),
									 (-2, 22.9, 46, None)):
		new(YOUSEF, {"doctype": "Storage Condition Log", "location": "Equipment store — head office",
					 "reading_time": add_to_date(now_datetime(), hours=hours), "temperature": temp, "humidity": hum,
					 "action_taken": action})
	note("Phase 4: access lists (premises, LC-25-017, LoadCalc Pro), software validated, 3 backup logs, "
		 "4 storage readings (one out of limits with action)")
	return assets


def capability(activities, sup):
	rows = []
	for activity in frappe.get_all("Inspection Activity", pluck="name", order_by="name"):
		heavy = activity == activities["heavy"]
		rows.append({"activity": activity, "personnel_available": 1, "equipment_available": int(not heavy),
					 "procedure_available": 1, "subcontractor": sup["sub"] if heavy else None,
					 "notes": "No 100 t load cell owned; purchase requested" if heavy else None})
	review = new(QM, {"doctype": "Capability Review", "activities": rows,
					  "summary": "All activities available except heavy crane initial load tests (equipment)."})
	submit(GM, review)
	note(f"Phase 4: capability review {review.name} approved by the GM; not available: {activities['heavy']} "
		 "(covered by Arabian Lifting Services)")


def purchasing(company):
	if not frappe.db.exists("Item", "SLING-2T"):
		frappe.get_doc({"doctype": "Item", "item_code": "SLING-2T", "item_name": "Wire rope sling 2 t (test rigging)",
						"item_group": "Consumable" if frappe.db.exists("Item Group", "Consumable") else
						frappe.db.get_value("Item Group", {"is_group": 0}),
						"is_stock_item": 1, "stock_uom": "Nos", "is_purchase_item": 1}).insert(ignore_permissions=True)
	warehouse = frappe.db.get_value("Warehouse", {"company": company, "warehouse_name": "Stores"})
	mr = new(TM, {"doctype": "Material Request", "material_request_type": "Purchase", "company": company,
				  "schedule_date": add_days(today(), 10), "set_warehouse": warehouse,
				  "items": [{"item_code": "SLING-2T", "qty": 6, "schedule_date": add_days(today(), 10), "warehouse": warehouse}]})
	act(TM, mr, "Send for Technical Review")
	act(TM, mr, "Technically Approve")
	act(GM, mr, "Approve")
	quotes = {}
	for supplier, rate in (("Al Waha General Trading", 310), ("Arabian Lifting Services", 365)):
		sq = new(BUYER, {"doctype": "Supplier Quotation", "supplier": supplier, "company": company,
						 "items": [{"item_code": "SLING-2T", "qty": 6, "rate": rate, "material_request": mr.name,
									"material_request_item": frappe.get_doc("Material Request", mr.name).items[0].name,
									"warehouse": warehouse}]})
		submit(BUYER, sq)
		quotes[supplier] = sq.name

	def po_for(supplier, quotation):
		row = frappe.get_doc("Material Request", mr.name).items[0]
		return frappe.get_doc({"doctype": "Purchase Order", "supplier": supplier, "company": company,
							   "schedule_date": add_days(today(), 10), "set_warehouse": warehouse,
							   "items": [{"item_code": "SLING-2T", "qty": 6, "rate": 310 if "Waha" in supplier else 365,
										  "schedule_date": add_days(today(), 10), "warehouse": warehouse,
										  "material_request": mr.name, "material_request_item": row.name,
										  "supplier_quotation": quotation}]})

	why = refused(BUYER, lambda: po_for("Al Waha General Trading", quotes["Al Waha General Trading"]).insert())
	po = as_(BUYER, lambda: po_for("Arabian Lifting Services", quotes["Arabian Lifting Services"]).insert())
	submit(BUYER, po)
	from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt

	pr = as_(BUYER, make_purchase_receipt, po.name)
	pr.receipt_evaluation = "Accepted with Remarks"
	pr.receipt_evaluation_notes = "6 slings received; certificates of conformity attached; one tag reprinted"
	as_(BUYER, pr.insert)
	submit(BUYER, pr)
	note(f"Phase 4: purchase request {mr.name} (TM review, GM approval), quotations {list(quotes.values())}; "
		 f"cheapest supplier refused ({why}); {po.name} to Arabian Lifting Services; receipt {pr.name} evaluated")


# ====================================================================== phases 2-3: the inspection cycle
def inspection_cycle(a, b, employees, assets):
	from inspection import portal
	from inspection.inspection.doctype.inspection_request import inspection_request as hub
	from inspection.inspection.page.inspection_approvals import inspection_approvals as approvals
	from inspection.inspection.page.inspector_today import inspector_today as field

	cust_a, sites_a, eq_a = a
	cust_b, sites_b, eq_b = b
	start = add_to_date(getdate(add_days(today(), 1)), hours=8)

	def through_to_order(request_name, rates, user_set_scope):
		req = frappe.get_doc("Inspection Request", request_name)
		for row in req.items:
			row.rate = rates[row.equipment_type]
		as_(SALES, req.save)
		act(SALES, req, "Send to Technical")
		req = frappe.get_doc("Inspection Request", request_name)
		for row in req.items:
			row.inspection_type = "PER"
			row.inspection_method = user_set_scope[row.equipment_type]
		as_(TM, req.save)
		act(TM, req, "Approve Scope")
		q = as_(SALES, hub.make_quotation, request_name)
		as_(SALES, q.insert)
		submit(SALES, q)
		return q

	def field_work(job_name, inspector, results, period=None):
		as_(inspector, field.start_job, job_name)
		job = frappe.get_doc("Inspection Work Order", job_name)
		records = []
		for row in job.equipment:
			name = as_(inspector, field.open_record, job_name, row.name)
			items = as_(inspector, field.get_record, name)["items"]
			measured = results[row.client_equipment]
			entries = []
			for item in items:
				e = {"name": item["name"]}
				if item["result_type"] == "Measured Value":
					e["measured_value"] = measured.pop(0) if measured else (item["min_value"] or 0)
				elif item["result_type"] == "Condition A/B/C/D":
					e["result"] = "B"
				else:
					e["result"] = "Pass"
				if item["requires_photo"]:
					e["photo"] = photo(f"{row.client_equipment} {item['item_text']}")
				entries.append(e)
			unsafe = any(e.get("measured_value") is not None and items[i]["max_value"] is not None
						 and e["measured_value"] > items[i]["max_value"] for i, e in enumerate(entries))
			findings = ("Hook throat opening 7.2 % over original (limit 5 %). Hook to be replaced before use."
						if unsafe else "No defects found. Equipment fit for continued service.")
			as_(inspector, field.save_record, name, entries, findings)
			if period and row.client_equipment in period:
				rec = frappe.get_doc("Inspection Record", name)
				rec.certificate_period = period[row.client_equipment]
				as_(inspector, rec.save)
			as_(inspector, field.send_for_review, name)
			records.append(name)
		as_(inspector, field.complete_job, job_name, "Dry, 31 °C, wind 12 km/h",
			"Site work finished; findings explained to the client's maintenance supervisor.")
		return records

	def approve(records):
		certs = []
		for name in records:
			as_(SENIOR, approvals.act, name, "Review")
			certs.append(as_(TM, approvals.act, name, "Approve")["certificate"])
		return certs

	def schedule(request_name, lead, assistant=None, test_equipment=None):
		rows = as_(TM, hub.get_schedule_defaults, request_name)["rows"]
		plan = [{"client_equipment": r["client_equipment"], "lead_inspector": lead, "assistant": assistant,
				 "scheduled_start": str(start), "scheduled_end": str(add_to_date(start, hours=7))} for r in rows]
		return as_(TM, hub.schedule_jobs, request_name, plan, test_equipment or [])

	# ---- client A: request from the portal, kiln cranes; and a phone request for the jetty mobile crane
	req1 = as_(PORTAL_A, portal.submit_request, "New Inspection",
			   [{"client_equipment": eq_a["EOT-01"]}, {"client_equipment": eq_a["EOT-02"]}],
			   sites_a["Kiln Line 2 — Yanbu plant"], str(add_days(today(), 1)),
			   "Annual examination before the kiln shutdown. Gate pass via the security office.")
	q1 = through_to_order(req1, {"EOT": 1850}, {"EOT": "VPL"})
	as_(SALES, hub.accept_quotation, req1, "NCC-PO-2026-1184", today())
	jobs1 = schedule(req1, employees["yousef.nabil"], employees["ahmed.samir"], [{"asset": assets["LC-25-017"]}])
	out = new(YOUSEF, {"doctype": "Equipment Service Log", "asset": assets["LC-25-017"], "log_type": "Check-out",
					   "result": "OK", "work_order": jobs1[0], "description": "Zero checked before leaving for Yanbu"})
	submit(YOUSEF, out)
	recs1 = field_work(jobs1[0], YOUSEF, {eq_a["EOT-01"]: [2.1, 4.0], eq_a["EOT-02"]: [7.2, 6.5]})
	back = new(YOUSEF, {"doctype": "Equipment Service Log", "asset": assets["LC-25-017"], "log_type": "Check-in",
						"result": "OK", "work_order": jobs1[0], "description": "Returned undamaged; zero within 0.1 %"})
	submit(YOUSEF, back)
	certs1 = approve(recs1)
	inv1 = as_(ACCOUNTS, hub.make_sales_invoice, req1)
	as_(ACCOUNTS, inv1.insert)
	submit(ACCOUNTS, inv1)
	note(f"Phases 2-3: {CLIENT_A} asked on the portal ({req1}); quotation {q1.name}; LPO NCC-PO-2026-1184; "
		 f"job {jobs1[0]} with LC-25-017 checked out and back; issued {certs1}; invoice {inv1.name}")

	req2 = new(SALES, {"doctype": "Inspection Request", "customer": cust_a, "address": sites_a["Export Jetty — Yanbu port"],
					   "request_source": "Phone", "contact_email": PORTAL_A,
					   "items": [{"client_equipment": eq_a["MC-07"], "equipment_type": "MOB"}]}).name
	through_to_order(req2, {"MOB": 2400}, {"MOB": "VPL"})
	as_(SALES, hub.accept_quotation, req2, "NCC-PO-2026-1203", today())
	jobs2 = schedule(req2, employees["rania.fawzi"], None, [{"asset": assets["LC-25-017"]}])
	recs2 = field_work(jobs2[0], SENIOR, {eq_a["MC-07"]: [3.0, 8.9]}, period={eq_a["MC-07"]: "1"})
	certs2 = []
	for name in recs2:  # Rania inspected, so another person reviews: the TM reviews and the GM approves
		as_(TM, approvals.act, name, "Review")
		certs2.append(as_(GM, approvals.act, name, "Approve")["certificate"])
	note(f"Phases 2-3: MC-07 inspected by Rania (rope wear 8.9 %, close to the limit) → {certs2}, "
		 "valid 1 month only, so the portal flags it as expiring soon")

	reinspect = as_(PORTAL_A, portal.submit_request, "Re-inspection", [{"client_equipment": eq_a["EOT-02"],
						"description": "Hook replaced on " + str(today())}], sites_a["Kiln Line 2 — Yanbu plant"])
	heavy = as_(PORTAL_A, portal.submit_request, "New Inspection",
				[{"equipment_type": "MOB", "qty": 1, "description": "New 120 t crawler crane arriving next month"}],
				sites_a["Export Jetty — Yanbu port"], None, "Initial inspection and load test needed")
	note(f"Phase 3: {CLIENT_A} asked on the portal for a re-inspection of EOT-02 ({reinspect}) and a new 120 t crane "
		 f"({heavy}); both wait for Sales (try Approve Scope on {heavy} with type INI: it needs the subcontractor)")

	# ---- client B: type C refusal, then the job
	crane = frappe.get_doc("Client Equipment", eq_b["FL-03"])
	crane.append("work_history", {"employee": employees["ahmed.samir"], "work_date": add_days(today(), -58),
								  "work_kind": "Repair", "reference": "Hydraulic hose replacement, job card RC-2291",
								  "notes": "Done before Ahmed joined the inspection team"})
	as_(TM, crane.save)
	req3 = new(SALES, {"doctype": "Inspection Request", "customer": cust_b, "address": sites_b["Rolling Mill — Jubail"],
					   "request_source": "Email", "contact_email": PORTAL_B,
					   "items": [{"client_equipment": eq_b["FL-03"], "equipment_type": "FLT"},
								 {"client_equipment": eq_b["GCS-EOT-1"], "equipment_type": "EOT"}]}).name
	through_to_order(req3, {"FLT": 950, "EOT": 1850}, {"FLT": "VFT", "EOT": "VPL"})
	as_(SALES, hub.accept_quotation, req3, "GCS/PO/88412", today())
	why = refused(TM, schedule, req3, employees["ahmed.samir"])
	jobs3 = schedule(req3, employees["yousef.nabil"], None, [{"asset": assets["LC-25-017"]}])
	recs3 = field_work(jobs3[0], YOUSEF, {eq_b["FL-03"]: [4.5, 18], eq_b["GCS-EOT-1"]: [1.2, 3.1]})
	certs3 = approve(recs3)
	inv3 = as_(ACCOUNTS, hub.make_sales_invoice, req3)
	as_(ACCOUNTS, inv3.insert)
	submit(ACCOUNTS, inv3)
	note(f"Phases 2-4: {CLIENT_B}: Ahmed refused for FL-03 ({why}); Yousef did job {jobs3[0]} → {certs3}; "
		 f"invoice {inv3.name}")
	return certs1 + certs2 + certs3


def documents(cust_a):
	shared = save_file("NDS-ISO17020-accreditation.pdf", pdf("Certificate of Accreditation — ISO/IEC 17020:2012", [
		"National Digital Solutions — Inspection Body Type A (fictional demo document)",
		"Scope: periodic and initial inspection of cranes, hoists and industrial trucks.",
		f"Valid until {add_months(today(), 30)}"]))
	programme = save_file("AlNoor-inspection-programme-2027.pdf", pdf("Inspection programme 2027 — Al Noor Cement", [
		"EOT-01, EOT-02: annual, February", "MC-07: after boom repair, then annual", "FL-12: first inspection, January"]))
	new(SALES, {"doctype": "Client Document", "title": "ISO/IEC 17020 accreditation certificate", "category": "Accreditation",
				"file": shared, "valid_until": add_months(today(), 30),
				"description": "Our accreditation, shared with every client."})
	new(SALES, {"doctype": "Client Document", "title": "Inspection programme 2027", "category": "Inspection Program",
				"customer": cust_a, "file": programme, "description": "Planned dates for your equipment next year."})
	note("Phase 3: documents library: accreditation certificate (all clients), 2027 programme (Al Noor only)")


# ====================================================================== phase 5: people and competence
P5_PROGRAM = "Lifting equipment inspection orientation"


def people_and_competence(company, employees, client_a):
	"""Hiring to authorization: Karim is interviewed, hired, trained, qualified, authorized and scheduled; Nader is
	rejected with a letter; Yousef's approved leave and an expiring authorization show the scheduling blocks."""
	from hrms.hr.doctype.job_offer.job_offer import make_employee

	from inspection.inspection.doctype.inspection_request import inspection_request as hub
	from inspection.inspection.doctype.inspector_authorization.inspector_authorization import (
		authorization_expiry_alerts,
		inspector_query,
	)

	cust_a, sites_a, eq_a = client_a
	gender = frappe.get_all("Gender", pluck="name", limit=1)[0]
	start = add_to_date(getdate(add_days(today(), 3)), hours=8)

	def pick_list(on_date, etypes):
		return [r[0] for r in as_(TM, inspector_query, "Employee", "", "name", 0, 100,
								  {"date": str(on_date), "equipment_types": etypes})]

	# ---- job requirements, opening, applicants, interviews
	if not frappe.db.exists("Training Program", P5_PROGRAM):
		frappe.get_doc({"doctype": "Training Program", "training_program": P5_PROGRAM,
						"description": "BS 7121 / ISO 3691 basics, our checklists, photo evidence and report writing"}
					   ).insert(ignore_permissions=True)
	designation = frappe.get_doc({
		"doctype": "Designation", "designation_name": "Lifting Equipment Inspector", "is_inspection_job": 1,
		"default_inspector_category": "Senior", "min_education": "BSc Mechanical Engineering",
		"min_experience_years": 3, "required_trainings": [{"training_program": P5_PROGRAM}],
		"job_description": "<p>Inspects overhead cranes, mobile cranes and forklifts on client sites, records the "
						   "results with photos and writes the report for review.</p>",
	}).insert(ignore_permissions=True).name
	opening = new(HR, {"doctype": "Job Opening", "job_title": "Lifting Equipment Inspector — Yanbu",
					   "designation": designation, "company": company, "status": "Open", "publish": 1,
					   "description": "Inspector for cranes and forklifts, based in Yanbu, travel to client sites."}).name
	karim = new(HR, {"doctype": "Job Applicant", "applicant_name": "Karim Adel", "status": "Open",
					 "email_id": HIRE, "job_title": opening}).name
	nader = new(HR, {"doctype": "Job Applicant", "applicant_name": "Nader Fikry", "status": "Open",
					 "email_id": "nader.fikry@mail.example", "job_title": opening}).name
	for skill in ("Lifting standards (BS 7121, ISO 3691)", "Report writing"):
		if not frappe.db.exists("Skill", skill):
			frappe.get_doc({"doctype": "Skill", "skill_name": skill}).insert(ignore_permissions=True)
	itype = frappe.get_doc({"doctype": "Interview Type", "interview_type_name": "Technical interview — inspectors",
							"designation": designation, "expected_average_rating": 0.6,
							"expected_skill_set": [{"skill": "Lifting standards (BS 7121, ISO 3691)"},
												   {"skill": "Report writing"}],
							"interviewers": [{"user": TM}]}).insert(ignore_permissions=True).name
	for applicant, rating, result in ((karim, 0.8, "Cleared"), (nader, 0.4, "Rejected")):
		iv = frappe.get_doc({"doctype": "Interview", "interview_type": itype, "job_applicant": applicant,
							 "scheduled_on": add_days(today(), -40), "from_time": "10:00:00", "to_time": "11:00:00",
							 "status": "Pending", "interview_details": [{"interviewer": TM}]}).insert(ignore_permissions=True)
		fb = new(TM, {"doctype": "Interview Feedback", "interview": iv.name, "interviewer": TM, "result": result,
					  "skill_assessment": [{"skill": "Lifting standards (BS 7121, ISO 3691)", "rating": rating},
										   {"skill": "Report writing", "rating": rating}],
					  "feedback": "Strong on standards, clear reports." if result == "Cleared"
					  else "Limited site experience; report sample incomplete."})
		submit(TM, fb)
		iv.reload()
		iv.status = result
		iv.flags.ignore_permissions = True
		iv.submit()
		frappe.db.set_value("Job Applicant", applicant, "status", "Accepted" if result == "Cleared" else "Rejected")
	note(f"Phase 5: opening {opening} for {designation}; Karim Adel cleared the technical interview, "
		 f"Nader Fikry rejected (print Job Applicant {nader} › Rejection Letter)")

	# ---- offer and hiring
	offer = new(HR, {"doctype": "Job Offer", "job_applicant": karim, "applicant_name": "Karim Adel",
					 "applicant_email": HIRE, "designation": designation, "company": company,
					 "offer_date": add_days(today(), -35), "status": "Accepted"})
	submit(HR, offer)
	if not frappe.db.exists("User", HIRE):
		frappe.get_doc({"doctype": "User", "email": HIRE, "first_name": "Karim", "last_name": "Adel",
						"send_welcome_email": 0}).insert(ignore_permissions=True)
	frappe.get_doc("User", HIRE).add_roles("Inspector", "Employee")
	update_password(HIRE, PASSWORD)
	emp = make_employee(offer.name)
	emp.update({"first_name": "Karim", "last_name": "Adel", "gender": gender, "date_of_birth": "1994-05-10",
				"date_of_joining": add_days(today(), -30), "company": company, "designation": designation,
				"user_id": HIRE, "inspector_category": "Senior"})
	emp.insert(ignore_permissions=True)
	hire = emp.name
	before = hire in pick_list(start, ["FLT"])
	note(f"Phase 5: offer {offer.name} accepted; employee {hire} (login {HIRE}); in the scheduling list yet: {before}")

	# ---- training: plan, request, event, feedback
	year = getdate().year
	plan = None
	if not frappe.db.exists("Training Program", "First aid at work"):
		frappe.get_doc({"doctype": "Training Program", "training_program": "First aid at work",
						"description": "Red Crescent first aid course"}).insert(ignore_permissions=True)
	if not frappe.db.exists("Training Plan", {"year": year, "docstatus": ("<", 2)}):
		plan = new(HR, {"doctype": "Training Plan", "year": year, "company": company, "items": [
			{"training_program": P5_PROGRAM, "designation": designation, "planned_month": getdate().strftime("%B"),
			 "participants": 1, "estimated_cost": 4500},
			{"training_program": "First aid at work", "planned_month": "March", "participants": 6,
			 "estimated_cost": 3000}]})
		submit(HR, plan)
	req = new(TM, {"doctype": "Training Request", "employee": hire, "training_program": P5_PROGRAM,
				   "needed_by": add_days(today(), -25), "reason": "New hire: orientation before supervised work"})
	act(TM, req, "Send for Approval")
	act(HR, req, "Approve")
	begin = add_to_date(getdate(add_days(today(), -28)), hours=8)
	event = new(HR, {"doctype": "Training Event", "event_name": "Inspector orientation — " + str(getdate(begin)),
					 "training_program": P5_PROGRAM, "event_status": "Completed", "type": "Workshop",
					 "company": company, "location": "Head office — training room", "start_time": begin,
					 "end_time": add_to_date(begin, hours=7), "trainer_name": "Rania Fawzi",
					 "introduction": "Our checklists, photo evidence and report writing for lifting equipment",
					 "employees": [{"employee": hire, "attendance": "Present"}]})
	submit(HR, event)
	fb = frappe.get_doc({"doctype": "Training Feedback", "employee": hire, "training_event": event.name,
						 "feedback": "Clear and practical; more time on forklift masts would help. Satisfaction 4/5."})
	as_(HIRE, fb.insert)
	submit(HIRE, fb)
	note(f"Phase 5: training request {req.name} approved by HR → "
		 f"{frappe.db.get_value('Training Request', req.name, 'status')}; event {event.name} attended; "
		 f"plan {plan.name if plan else '(existing)'}")

	# ---- qualification: under the pass score refused, then qualified
	values = {"doctype": "Inspector Qualification", "employee": hire, "inspector_category": "Senior",
			  "supervisor": employees["rania.fawzi"], "start_date": add_days(today(), -27), "years_experience": 4,
			  "scope": [{"equipment_type": "FLT"}, {"equipment_type": "EOT"}],
			  "orientation": [{"training_event": event.name, "evaluation": "Satisfactory", "duration": "1 day"}],
			  "recommendation": "Qualify", "supervisor_remarks": "Works safely; reports need little correction."}
	first = new(SENIOR, {**values, "supervised_work": [
		{"activity": "Forklift periodic inspection (supervised)", "work_date": add_days(today(), -20), "score": 68}]})
	why_low = refused(TM, lambda: frappe.get_doc("Inspector Qualification", first.name).submit())
	q = new(SENIOR, {**values, "supervised_work": [
		{"activity": "Forklift periodic inspection (supervised)", "work_date": add_days(today(), -14), "score": 82},
		{"activity": "Overhead crane periodic inspection (supervised)", "work_date": add_days(today(), -7), "score": 88}]})
	submit(TM, q)
	note(f"Phase 5: qualification {first.name} at 68 % refused ({why_low}); {q.name} "
		 f"{frappe.db.get_value('Inspector Qualification', q.name, 'average_score')} % → Qualified "
		 "(draft one left for comparison)")

	# ---- competency and authorization
	for etype in ("FLT", "EOT"):
		new(TM, {"doctype": "Inspector Competency", "employee": hire, "issue_date": add_days(today(), -6),
				 "expiry_date": add_months(today(), 24), "equipment_type": etype, "certification_no": f"LEEA-KA-{etype}"})
	auth = new(TM, {"doctype": "Inspector Authorization", "employee": hire, "inspector_category": "Senior",
					"valid_from": add_days(today(), -2), "valid_to": add_months(today(), 12),
					"scope": [{"equipment_type": "FLT"}, {"equipment_type": "EOT"}]})
	act(TM, auth, "Prepare")
	act(GM, auth, "Approve")
	after = hire in pick_list(start, ["FLT"])
	note(f"Phase 5: authorization {auth.name} approved by the GM; Karim in the FLT scheduling list now: {after}")

	# ---- scheduling: Karim does the jetty forklift
	req5 = new(SALES, {"doctype": "Inspection Request", "customer": cust_a,
					   "address": sites_a["Export Jetty — Yanbu port"], "request_source": "Phone",
					   "contact_email": PORTAL_A, "items": [{"client_equipment": eq_a["FL-12"], "equipment_type": "FLT",
															 "rate": 950}]}).name
	act(SALES, frappe.get_doc("Inspection Request", req5), "Send to Technical")
	doc = frappe.get_doc("Inspection Request", req5)
	doc.items[0].inspection_type, doc.items[0].inspection_method = "PER", "VFT"
	as_(TM, doc.save)
	act(TM, doc, "Approve Scope")
	quote = as_(SALES, hub.make_quotation, req5)
	as_(SALES, quote.insert)
	submit(SALES, quote)
	as_(SALES, hub.accept_quotation, req5, "NCC-PO-2026-1290", today())
	plan_rows = [{"client_equipment": eq_a["FL-12"], "lead_inspector": hire, "scheduled_start": str(start),
				  "scheduled_end": str(add_to_date(start, hours=4))}]
	jobs = as_(TM, hub.schedule_jobs, req5, plan_rows, [])
	note(f"Phase 5: {req5} (FL-12) scheduled to Karim as job {jobs[0]} on {getdate(start)}")

	# ---- leave blocks Yousef; expiry notice
	leave_day = getdate(add_days(today(), 10))
	leave = frappe.get_doc({"doctype": "Leave Application", "employee": employees["yousef.nabil"],
							"leave_type": frappe.db.get_value("Leave Type", {}, "name") or "Casual Leave",
							"from_date": leave_day, "to_date": add_days(leave_day, 2), "status": "Approved",
							"description": "Family occasion", "company": company, "posting_date": today()})
	leave.docstatus = 1
	leave.db_insert()  # approved leave without setting up allocations for the demo
	hidden = employees["yousef.nabil"] not in pick_list(add_to_date(leave_day, hours=8), ["EOT"])
	ahmed_auth = frappe.db.get_value("Inspector Authorization", {"employee": employees["ahmed.samir"], "docstatus": 1})
	frappe.db.set_value("Inspector Authorization", ahmed_auth, "valid_to", add_days(today(), 25))
	authorization_expiry_alerts()
	note(f"Phase 5: Yousef on approved leave {leave_day} to {add_days(leave_day, 2)} → hidden that day: {hidden}; "
		 f"Ahmed's authorization {ahmed_auth} now ends in 25 days → Khaled got the expiry notice")

	# ---- effectiveness, appraisal-ready lists, check-in
	te = new(TM, {"doctype": "Training Effectiveness", "employee": hire, "training_event": event.name,
				  "evaluator": employees["rania.fawzi"], "evaluation_date": today(), "level_before": "2 - Fair",
				  "level_after": "4 - Very Good", "applied_at_work": 1, "result": "Effective",
				  "remarks": "Uses the checklists correctly and takes the required photos."})
	submit(TM, te)
	checkin = frappe.get_doc({"doctype": "Employee Checkin", "employee": hire, "log_type": "IN",
							  "time": now_datetime(), "latitude": 24.0889, "longitude": 38.0618})
	as_(HIRE, checkin.insert)
	note(f"Phase 5: training effectiveness {te.name} (Effective); Karim checked in at Yanbu port "
		 f"({checkin.latitude}, {checkin.longitude}). See Reports › Qualified Inspectors and Competency Matrix")


def run_phase5(dry=False):
	"""Adds the phase 5 cycle to a site already seeded with run() (phases 0 to 4). Kept on the site."""
	if frappe.db.exists("Job Applicant", {"applicant_name": "Karim Adel"}):
		print("Phase 5 already seeded: Karim Adel exists. Nothing done.")
		return LOG
	started = now_datetime()
	frappe.set_user("Administrator")
	company = frappe.defaults.get_global_default("company")
	people(company)  # adds the HR login
	employees = {k: frappe.db.get_value("Employee", {"user_id": staff(k)}) for k, v in STAFF.items() if v[3]}
	cust = frappe.db.get_value("Customer", {"customer_name": CLIENT_A})
	sites = {t: frappe.db.get_value("Address", {"address_title": t}) for t in
			 ("Kiln Line 2 — Yanbu plant", "Export Jetty — Yanbu port")}
	eq = {no: frappe.db.get_value("Client Equipment", {"customer": cust, "equipment_no": no}) for no in ("FL-12",)}
	frappe.flags.mute_emails = True
	try:
		people_and_competence(company, employees, (cust, sites, eq))
		cancelled = cancel_demo_emails(started)
		if dry:
			frappe.db.rollback()
			note("Dry run: everything rolled back")
		else:
			frappe.db.commit()
	except Exception:
		frappe.db.rollback()
		frappe.set_user("Administrator")
		raise
	finally:
		frappe.flags.mute_emails = False
	note(f"Phase 5 {'rehearsed' if dry else 'kept on the site'}; {cancelled} e-mails to .example addresses cancelled")
	return LOG


# ====================================================================== phase 8
def plans_and_performance(company):
	"""The year's plan down to this week, two inspectors' days (one approved, one waiting) and the reason for a
	deviation. The sales target reads the invoices raised in phase 2."""
	from inspection.inspection.doctype.operational_plan.operational_plan import break_down, refresh_plan

	khaled, yousef, ahmed = (frappe.db.get_value("Employee", {"user_id": u}) for u in (TM, YOUSEF, AHMED))
	for inspector in (yousef, ahmed):  # the inspectors report to the Technical Manager, who approves their days
		doc = frappe.get_doc("Employee", inspector)
		doc.reports_to = khaled
		doc.save(ignore_permissions=True)
	day = getdate(today())

	def approve(name):
		doc = frappe.get_doc("Operational Plan", name)
		act(TM, doc, "Prepare")
		act(GM, doc, "Approve")
		return frappe.get_doc("Operational Plan", name)

	def current(names):
		return next(n for n in names if getdate(frappe.db.get_value("Operational Plan", n, "from_date")) <= day
					<= getdate(frappe.db.get_value("Operational Plan", n, "to_date")))

	annual = new(TM, {
		"doctype": "Operational Plan", "plan_type": "Annual", "year": day.year, "company": company,
		"objectives": "Grow periodic inspections of lifting equipment in Yanbu and Jubail; every key client visited "
					  "at least once a month; certificates out within 48 hours of the visit.",
		"activities": [
			{"activity_code": "V01", "activity": "Client site visits", "objective": "Keep every key client visited",
			 "responsible": yousef, "unit": "visits", "target": 240},
			{"activity_code": "S01", "activity": "Crane inspection sales", "objective": "Grow periodic inspections",
			 "measure": "Invoiced Amount", "service": "SVC-CRANE-INSP", "unit": "SAR", "target": 180000},
			{"activity_code": "S02", "activity": "All inspection sales", "measure": "Invoiced Amount", "unit": "SAR",
			 "target": 300000},
			{"activity_code": "C01", "activity": "Certificates issued", "measure": "Certificates Issued",
			 "unit": "certificates", "target": 400},
			{"activity_code": "T01", "activity": "Internal training sessions", "responsible": khaled,
			 "unit": "sessions", "target": 12}]})
	annual = approve(annual.name)
	quarter = approve(current(as_(TM, break_down, annual.name)))
	month = approve(current(as_(TM, break_down, quarter.name)))
	week = approve(current(as_(TM, break_down, month.name, "Weekly")))
	note(f"Phase 8: plan {annual.name} ({annual.title}) broken down to {quarter.title}, {month.title} and {week.title}; "
		 "the other quarters, months and weeks are left as drafts")

	day1 = new(YOUSEF, {"doctype": "Daily Activity", "activity_date": today(), "entries": [
		{"operational_plan": week.name, "activity_code": "V01", "quantity": 2, "hours": 6,
		 "notes": "Al Noor kiln line 2 and the export jetty"},
		{"activity": "Wrote up the jetty crane findings", "hours": 2}]})
	act(YOUSEF, day1, "Send for Approval")
	act(TM, day1, "Approve")
	day2 = new(AHMED, {"doctype": "Daily Activity", "activity_date": today(), "entries": [
		{"operational_plan": week.name, "activity_code": "V01", "quantity": 1, "hours": 5,
		 "notes": "Gulf Coast Steel, forklift fleet"},
		{"operational_plan": month.name, "activity_code": "T01", "quantity": 1, "hours": 2,
		 "notes": "Toolbox talk on rigging"}]})
	act(AHMED, day2, "Send for Approval")
	doc = frappe.get_doc("Operational Plan", week.name)
	next(r for r in doc.activities if r.activity_code == "V01").deviation_reason = (
		"Two client visits moved to next week at the clients' request (plant shutdown).")
	as_(TM, doc.save)
	refresh_plan(week.name)
	progress = frappe.db.get_value("Operational Plan", annual.name, "progress")
	note(f"Phase 8: Yousef's day {day1.name} approved by Khaled (2 visits counted up to {annual.name}, progress "
		 f"{progress}%); Ahmed's day {day2.name} waits for Khaled's approval. See Plans and Performance › Plan "
		 "Performance, Sales Target vs Actual and Inspection Sales Analysis")


def run_phase8(dry=False):
	"""Adds the phase 8 cycle to a site already seeded with run() and run_phase5(). Kept on the site."""
	year = getdate(today()).year
	if frappe.db.exists("Operational Plan", {"plan_type": "Annual", "year": year, "docstatus": ("<", 2),
											 "department": ("is", "not set")}):
		print(f"Phase 8 already seeded: an annual plan for {year} exists. Nothing done.")
		return LOG
	frappe.set_user("Administrator")
	company = frappe.defaults.get_global_default("company")
	frappe.flags.mute_emails = True
	try:
		plans_and_performance(company)
		if dry:
			frappe.db.rollback()
			note("Dry run: everything rolled back")
		else:
			frappe.db.commit()
	except Exception:
		frappe.db.rollback()
		frappe.set_user("Administrator")
		raise
	finally:
		frappe.flags.mute_emails = False
	note(f"Phase 8 {'rehearsed' if dry else 'kept on the site'}")
	return LOG


def inspection_costs():
	"""Phase 8 costing, set once: what an inspector's hour, a visit to each site and the equipment of each service
	cost the company. Then the invoices raised so far get their cost and profit."""
	from inspection.costing import backfill

	for category, rate in (("Junior", 55), ("Senior", 85), ("Manager", 120)):
		if frappe.db.exists("Inspector Category", category):
			frappe.db.set_value("Inspector Category", category, "hourly_cost", rate)
	for title, travel in (("Kiln Line 2 — Yanbu plant", 450), ("Export Jetty — Yanbu port", 450)):
		frappe.db.set_value("Address", {"address_title": title}, "travel_cost", travel)
	for address in frappe.get_all("Address", filters={"address_type": "Site", "travel_cost": 0}, pluck="name"):
		frappe.db.set_value("Address", address, "travel_cost", 250)  # the other client sites, nearer
	for item, cost in (("SVC-CRANE-INSP", 180), ("SVC-FLT-INSP", 60)):
		if frappe.db.exists("Item", item):
			frappe.db.set_value("Item", item, "equipment_cost", cost)
	done = backfill()
	note(f"Phase 8 costing: hourly cost Junior 55, Senior 85, Manager 120; Yanbu sites 450 a visit, others 250; "
		 f"equipment 180 a crane, 60 a forklift; {done} invoices given their cost and profit. See Inspection Sales "
		 "Analysis (Order By Profit)")


def run_costing(dry=False):
	"""Adds the costing rates to a site seeded with run_phase8(). Kept on the site; running it again only fills
	invoices that still have no cost."""
	frappe.set_user("Administrator")
	try:
		inspection_costs()
		if dry:
			frappe.db.rollback()
			note("Dry run: everything rolled back")
		else:
			frappe.db.commit()
	except Exception:
		frappe.db.rollback()
		raise
	return LOG


# ====================================================================== run
def run(dry=False):
	"""dry=True rehearses everything and rolls it back."""
	if frappe.db.exists("Customer", {"customer_name": CLIENT_A}):
		print(f"Already seeded: {CLIENT_A} exists. Nothing done.")
		return LOG
	started = now_datetime()
	frappe.set_user("Administrator")
	company = frappe.defaults.get_global_default("company")
	frappe.db.set_single_value("Inspection Settings", "min_scheduling_lead_days", 1)
	frappe.flags.mute_emails = True
	real_enqueue = frappe.enqueue

	def enqueue(method, *args, **kwargs):
		# certificate e-mails are made now (not by a worker later), so cancel_demo_emails catches them
		if isinstance(method, str) and method.endswith("email_certificate"):
			return frappe.get_attr(method)(name=kwargs["name"])
		return real_enqueue(method, *args, **kwargs)

	frappe.enqueue = enqueue
	try:
		employees = people(company)
		activities = master_data(company, employees)
		a, b = clients()
		sup = suppliers(activities)
		assets = test_equipment(company, sup, employees)
		capability(activities, sup)
		purchasing(company)
		certs = inspection_cycle(a, b, employees, assets)
		documents(a[0])
		people_and_competence(company, employees, a)
		from inspection import portal

		portal.send_expiry_reminders()
		cancelled = cancel_demo_emails(started)
		if dry:
			frappe.db.rollback()
			note("Dry run: everything rolled back")
		else:
			frappe.db.commit()
	except Exception:
		frappe.db.rollback()
		frappe.set_user("Administrator")
		raise
	finally:
		frappe.flags.mute_emails = False
		frappe.enqueue = real_enqueue
	note(f"Done: {len(certs)} certificates/reports {'rehearsed' if dry else 'kept on the site'}; "
		 f"{cancelled} e-mails to .example addresses cancelled")
	return LOG


def cancel_demo_emails(since):
	"""Nothing is sent to the fictional .example addresses."""
	names = frappe.db.sql(
		"""select distinct q.name from `tabEmail Queue` q join `tabEmail Queue Recipient` r on r.parent = q.name
		where q.creation >= %s and q.status = 'Not Sent' and r.recipient like %s""",
		(since, "%.example"),
		pluck=True,
	)
	for name in names:
		frappe.db.set_value("Email Queue", name, "status", "Cancelled")
	return len(names)
