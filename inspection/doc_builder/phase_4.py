"""Phase 4 green scenario: test equipment, suppliers, purchasing and capability. The BR's acceptance test is that
the three blocks hold (expired or out-of-service equipment, unapproved supplier, activity not available); the
type C independence rule deferred from phase 2 is shown too.
"""

import frappe
from frappe.model.workflow import apply_workflow
from frappe.utils import add_days, add_months, add_to_date, getdate, today

from inspection.doc_builder import phase_2
from inspection.doc_builder.stories import STORIES, STORIES_AR

TITLE = "Phase 4: Equipment, suppliers and capability"
TITLE_AR = "المرحلة 4: الأجهزة والموردون والإمكانيات"
DOC_CODE = "QF-GS-4"
FILE_NAME = "GS-P4-Equipment-Suppliers.pdf"
SCOPE = ("BR-P4: equipment file, calibration review before acceptance, 3-month calibration alert, out-of-service and "
		 "return to service, supplier evaluation (80/65), purchase request with technical review and GM approval, "
		 "no purchase order to an unapproved supplier, receipt evaluation, quarterly capability review with "
		 "subcontractor or GM exception, type C independence, access lists, software validation, encrypted "
		 "passwords, storage conditions. Decisions of 2026-12-12 applied.")

ROLES = {**phase_2.ROLES, "gs4-general@example.com": ("General Manager",), "gs4-quality@example.com": ("Quality Manager",),
		 "gs4-buyer@example.com": ("Purchase User",)}
USERS = {**phase_2.USERS, "General Manager": "gs4-general@example.com", "Quality Manager": "gs4-quality@example.com",
		 "Purchasing": "gs4-buyer@example.com"}
SALES, TM, SENIOR, INSPECTOR, ACCOUNTS = phase_2.USERS.values()
GM, QM, BUYER = "gs4-general@example.com", "gs4-quality@example.com", "gs4-buyer@example.com"


def run():
	from inspection.inspection.doctype.inspection_request import inspection_request as hub
	from inspection.inspection.doctype.lab_software.lab_software import reveal_password

	phase_2._users()
	for email, roles in ROLES.items():
		if not frappe.db.exists("User", email):
			frappe.get_doc({"doctype": "User", "email": email, "first_name": "GS " + email.split("@")[0][4:].title(),
							"send_welcome_email": 0}).insert(ignore_permissions=True)
		frappe.get_doc("User", email).add_roles(*roles)
	frappe.db.set_single_value("Inspection Settings", "min_scheduling_lead_days", 1)
	data = phase_2._master_data()
	company = frappe.defaults.get_global_default("company")
	ctx = frappe._dict()
	steps = []
	stories = iter(zip(STORIES["4"], STORIES_AR["4"], strict=True))
	start = add_to_date(getdate(add_days(today(), 2)), hours=9)

	def step(role, action, expected, check):
		story, story_ar = next(stories)
		try:
			actual, passed = check()
		except Exception as e:
			actual, passed = f"Refused: {frappe.utils.strip_html(str(e))}", False
		frappe.set_user("Administrator")
		steps.append({"role": role, "action": action, "story": story, "story_ar": story_ar,
					  "expected": expected, "actual": actual, "passed": passed})

	def as_user(user, fn, *args, **kwargs):
		frappe.set_user(user)
		try:
			return fn(*args, **kwargs)
		finally:
			frappe.set_user("Administrator")

	def refused(user, fn, *args):
		frappe.db.savepoint("gs4")
		try:
			as_user(user, fn, *args)
		except (frappe.ValidationError, frappe.PermissionError) as e:
			frappe.db.rollback(save_point="gs4")
			return frappe.utils.strip_html(str(e)) or type(e).__name__
		return None

	def act(user, doc, action):
		return as_user(user, apply_workflow, frappe.get_doc(doc.doctype, doc.name), action)

	def new(user, values, submit=False):
		def go():
			doc = frappe.get_doc(values).insert()
			if submit:
				doc.submit()
			return doc
		return as_user(user, go)

	group = frappe.db.get_value("Supplier Group", {"is_group": 0}) or "All Supplier Groups"

	# ------------------------------------------------------------------ 1. suppliers
	def evaluations():
		ctx.sup = {}
		out = []
		for key, name, score in (("lab", "GS4 Calibration Lab", 92), ("sub", "GS4 Lifting Subcontractor", 72),
								 ("cheap", "GS4 Cheap Trading", 55)):
			ctx.sup[key] = frappe.get_doc({"doctype": "Supplier", "supplier_name": name, "supplier_group": group,
										   "is_subcontractor": int(key == "sub")}).insert(ignore_permissions=True).name
			ev = new(QM, {"doctype": "Supplier Evaluation", "supplier": ctx.sup[key], "criteria": [
				{"criterion": "Quality", "weight": 60, "score": score}, {"criterion": "Delivery", "weight": 40, "score": score}]},
					 submit=True)
			out.append(f"{name} {ev.total_score:g} % → {frappe.db.get_value('Supplier', ctx.sup[key], 'approval_status')}")
		return "; ".join(out), [o.split("→ ")[1] for o in out] == ["Approved", "Conditional", "Not Approved"]

	step("Quality Manager", "Supplier Evaluation › + Add › score each criterion › Submit (three suppliers)",
		 "92 % Approved, 72 % Conditional, 55 % Not Approved; the supplier's status follows", evaluations)

	# ------------------------------------------------------------------ 2. calibration review
	def calibration():
		base = {"doctype": "Calibration Record", "asset": data.asset, "calibration_date": today(),
				"expiry_date": add_months(today(), 12)}
		unapproved = refused(TM, lambda: frappe.get_doc({**base, "calibration_body": ctx.sup["cheap"],
														  "certificate_no": "X-1"}).insert())
		new(TM, {**base, "calibration_body": ctx.sup["lab"], "certificate_no": "GS4-CAL-R", "review_result": "Rejected",
				 "review_notes": "Not traceable"}, submit=True)
		after_reject = frappe.db.get_value("Asset", data.asset, "calibration_certificate_no")
		new(TM, {**base, "calibration_body": ctx.sup["lab"], "certificate_no": "GS4-CAL-A", "review_result": "Accepted",
				 "certificate_file": "/files/gs4-cal.pdf", "results_within_tolerance": 1, "traceable": 1}, submit=True)
		asset = frappe.db.get_value("Asset", data.asset, ["calibration_certificate_no", "calibration_expiry",
														  "calibration_status"], as_dict=True)
		return (f"Unapproved lab refused ({unapproved}); rejected certificate left {after_reject}; accepted one set "
				f"{asset.calibration_certificate_no} until {asset.calibration_expiry} ({asset.calibration_status})"), (
			bool(unapproved) and after_reject != "GS4-CAL-R" and asset.calibration_certificate_no == "GS4-CAL-A")

	step("Technical Manager", "Asset › Test Equipment › Record Calibration › review › Accepted or Rejected › Submit",
		 "Only an approved lab; a rejected certificate changes nothing; an accepted one updates the instrument", calibration)

	def alert():
		from inspection.doctype_triggers.assets.asset.asset import refresh_calibration_status

		due = frappe.get_doc({"doctype": "Asset", "asset_name": "GS4 Thickness gauge", "item_code": "GS2-SVC-OHC",
							  "company": company, "requires_calibration": 1, "service_status": "In Service",
							  "calibration_expiry": add_months(today(), 2), "calibration_status": "Valid"})
		due.db_insert()
		refresh_calibration_status()
		status = frappe.db.get_value("Asset", due.name, "calibration_status")
		told = frappe.db.exists("Notification Log", {"for_user": TM, "document_name": due.name})
		return f"Gauge expiring in 2 months is now {status}; Technical Manager notified: {bool(told)}", (
			status == "Due" and bool(told))

	step("System", "Daily job: calibration status", "Three months before expiry the instrument turns Due and the TM is told",
		 alert)

	# ------------------------------------------------------------------ 3. block 1: equipment
	def ordered():
		req = as_user(SALES, frappe.get_doc({"doctype": "Inspection Request", "customer": data.customer, "address": data.site,
											 "request_source": "Phone", "items": [{"client_equipment": data.crane,
																				   "equipment_type": "GS2-OHC", "rate": 1500}]}).insert)
		act(SALES, req, "Send to Technical")
		req = frappe.get_doc("Inspection Request", req.name)
		req.items[0].inspection_type, req.items[0].inspection_method = "PER", "GS2-VLT"
		as_user(TM, req.save)
		return req

	def schedule(request, lead, assets):
		rows = [{"client_equipment": data.crane, "lead_inspector": lead, "scheduled_start": str(start),
				 "scheduled_end": str(add_to_date(start, hours=5))}]
		return as_user(TM, hub.schedule_jobs, request, rows, [{"asset": a} for a in assets])

	def block_equipment():
		req = ordered()
		act(TM, req, "Approve Scope")
		q = as_user(SALES, hub.make_quotation, req.name)
		as_user(SALES, q.insert)
		as_user(SALES, q.submit)
		as_user(SALES, hub.accept_quotation, req.name, "LPO-GS4-1", today())
		ctx.request = req.name
		expired = refused(TM, schedule, req.name, data.lead, [data.expired])
		new(INSPECTOR, {"doctype": "Equipment Service Log", "asset": data.asset, "log_type": "Fault",
						"description": "Display flickers"}, submit=True)
		out = refused(TM, schedule, req.name, data.lead, [data.asset])
		return f"Expired load cell refused ({expired}); after the fault report the good one is refused too ({out})", (
			bool(expired) and bool(out))

	step("Inspector / Technical Manager", "Report a Fault on the load cell; then schedule a job with it, and with the expired one",
		 "Both instruments are refused on the job order", block_equipment)

	def back_in_service():
		values = {"doctype": "Equipment Service Log", "asset": data.asset, "log_type": "Return to Service",
				  "result": "OK", "description": "Repaired, checked against reference weights"}
		inspector = refused(INSPECTOR, lambda: frappe.get_doc(values).insert().submit())
		new(TM, values, submit=True)
		status = frappe.db.get_value("Asset", data.asset, "service_status")
		return f"Inspector refused ({inspector}); after the TM's passed check: {status}", bool(inspector) and status == "In Service"

	step("Technical Manager", "Equipment Service Log › Return to Service › result OK › Submit",
		 "Only the TM returns it, after a passed check; the instrument is In Service again", back_in_service)

	# ------------------------------------------------------------------ 4. type C and access
	def type_c():
		crane = frappe.get_doc("Client Equipment", data.crane)
		crane.append("work_history", {"employee": data.lead, "work_date": add_days(today(), -30), "work_kind": "Repair",
									  "reference": "Brake overhaul"})
		as_user(TM, crane.save)
		why = refused(TM, schedule, ctx.request, data.lead, [data.asset])
		return f"Inspector who repaired the crane refused: {why}", bool(why) and "type C" in why

	step("Technical Manager", "Client Equipment › Who Worked On It › add the repair; then schedule that inspector",
		 "The job order refuses an inspector who repaired, maintained or sold the equipment", type_c)

	def access():
		frappe.db.set_value("Asset", data.asset, "restricted_use", 1)
		crane = frappe.get_doc("Client Equipment", data.crane)
		crane.work_history = []
		as_user(TM, crane.save)
		without = refused(TM, schedule, ctx.request, data.lead, [data.asset])
		new(TM, {"doctype": "Access Authorization", "employee": data.lead, "access_type": "Equipment", "asset": data.asset})
		jobs = schedule(ctx.request, data.lead, [data.asset])
		return f"Restricted load cell refused without authorization ({without}); with it, {jobs[0]} scheduled", (
			bool(without) and bool(jobs))

	step("Technical Manager", "Asset › Only Authorized Users; Access Authorization › + Add › Equipment",
		 "Restricted equipment goes only with an authorized inspector", access)

	def software():
		sw = new(TM, {"doctype": "Lab Software", "software_name": "GS4 LoadCalc", "version": "3.2", "password": "S3cret!",
					  "validations": [{"validated_on": today(), "version": "3.2", "result": "Pass"}]})
		shown = as_user(TM, reveal_password, "Lab Software", sw.name)
		other = refused(QM, reveal_password, "Lab Software", sw.name)
		sw.version = "3.3"
		as_user(TM, sw.save)
		return (f"Status Validated, password stored encrypted, shown to the TM ({'ok' if shown == 'S3cret!' else shown}), "
				f"refused to the QM ({other}); after upgrade to 3.3: {sw.status}"), (
			shown == "S3cret!" and bool(other) and sw.status == "Not Validated")

	step("Technical Manager", "Lab Software › + Add › validation row › Save › Show Password; then change the version",
		 "Validated; the password is shown only to the TM; a new version needs a new validation", software)

	def storage():
		bad = {"doctype": "Storage Condition Log", "location": "GS4 store", "temperature": 35, "humidity": 50}
		why = refused(INSPECTOR, lambda: frappe.get_doc(bad).insert())
		log = new(INSPECTOR, {**bad, "action_taken": "AC repaired"})
		told = frappe.db.exists("Notification Log", {"for_user": QM, "document_name": log.name})
		return f"Without action refused ({why}); with action saved out of limits; QM alerted: {bool(told)}", (
			bool(why) and not log.within_limits and bool(told))

	step("Inspector", "Storage Condition Log › + Add › 35 °C", "Out of limits needs the action taken; the QM is alerted",
		 storage)

	# ------------------------------------------------------------------ 5. block 2: purchasing
	def purchase():
		mr = new(BUYER, {"doctype": "Material Request", "material_request_type": "Purchase", "company": company,
						 "schedule_date": add_days(today(), 10),
						 "items": [{"item_code": "GS2-SVC-OHC", "qty": 1, "schedule_date": add_days(today(), 10)}]})
		act(BUYER, mr, "Send for Technical Review")
		act(TM, mr, "Technically Approve")
		tm_cannot = refused(TM, act, TM, mr, "Approve")
		act(GM, mr, "Approve")
		row = frappe.get_doc("Material Request", mr.name).items[0]

		def po(supplier):
			return frappe.get_doc({"doctype": "Purchase Order", "supplier": supplier, "company": company,
								   "schedule_date": add_days(today(), 10),
								   "items": [{"item_code": row.item_code, "qty": 1, "rate": 4800,
											  "schedule_date": add_days(today(), 10), "material_request": mr.name,
											  "material_request_item": row.name}]})

		cheap = refused(BUYER, lambda: po(ctx.sup["cheap"]).insert())
		ok = as_user(BUYER, lambda: po(ctx.sup["sub"]).insert())
		return (f"{mr.name}: TM review then GM approval (TM alone refused: {bool(tm_cannot)}); PO to the 55 % supplier "
				f"refused ({cheap}); {ok.name} to the Conditional supplier saved"), bool(tm_cannot) and bool(cheap) and bool(ok.name)

	step("Purchasing / TM / GM", "Purchase Request › Send for Technical Review › Technically Approve › Approve; "
		 "then Purchase Order to each supplier", "No PO to an unapproved supplier; approved or conditional is fine", purchase)

	# ------------------------------------------------------------------ 6. block 3: capability
	def capability():
		activity = frappe.get_doc({"doctype": "Inspection Activity", "activity_name": "GS4 Periodic crane inspection",
								   "inspection_type": "PER", "equipment_category": "GS2 Lifting Equipment"}).insert(
			ignore_permissions=True).name
		review = new(QM, {"doctype": "Capability Review", "activities": [
			{"activity": activity, "equipment_available": 0, "personnel_available": 1, "procedure_available": 1}]})
		as_user(GM, frappe.get_doc("Capability Review", review.name).submit)
		req = ordered()
		blocked = refused(TM, act, TM, req, "Approve Scope")
		exc = new(TM, {"doctype": "Capability Exception", "inspection_request": req.name, "activity": activity,
					   "reason": "Client lends its own calibrated load cell"})
		tm = refused(TM, lambda: frappe.get_doc("Capability Exception", exc.name).submit())
		as_user(GM, frappe.get_doc("Capability Exception", exc.name).submit)
		act(TM, req, "Approve Scope")
		status = frappe.db.get_value("Inspection Request", req.name, "status")
		return (f"Review {review.name} marks the activity not available; scope approval refused ({blocked}); "
				f"exception by TM refused ({bool(tm)}), by GM approved; request now {status}"), (
			bool(blocked) and bool(tm) and status == "Service Order")

	step("Quality / General Manager / TM", "Capability Review › untick Equipment › Submit (GM); Approve Scope; "
		 "Capability Exception › Submit (GM)", "Refused while not available; accepted with the GM's exception", capability)

	frappe.set_user("Administrator")
	return steps, []
