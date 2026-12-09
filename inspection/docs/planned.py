"""Test scripts for the phases that are not built yet (source: the approved plan, section 6).

    bench --site <site> execute inspection.docs.planned.build

They carry no results. When a phase is built, replace its entry with a phase_<n>.py module that
really runs the steps (see phase_0.py); it then overwrites the PDF of the same name.
"""

import os

import frappe
from frappe.utils import formatdate, today

from inspection.docs import _pdf
from inspection.docs.routes import ROUTES
from inspection.docs.stories import STORIES, STORIES_AR

# Each step is (role, action, expected result).
SCENARIOS = [
	{
		"code": "1", "file": "GS-P1-Master-Data.pdf",
		"title": "Phase 1: Inspection master data", "title_ar": "المرحلة 1: البيانات الأساسية للفحص",
		"scope": "BR4 (equipment types, checklists), BR5, BR14 (list of activities). Open decisions: D2, D3.",
		"preconditions": "Phase 0 accepted. One test customer exists.",
		"steps": [
			("Admin", "Create equipment category and type 'Overhead Crane' with attributes (capacity, span)", "Saved; the attributes are offered on equipment of this type"),
			("Technical Manager", "Create a reference standard with a measurable limit (min, max, unit, mandatory)", "Standard saved with its acceptance criterion"),
			("Technical Manager", "Create the inspection method and inspection type", "Both selectable; method linked to the standard"),
			("Technical Manager", "Create checklist template v1 with sections and result types, then approve it", "Version 1 Approved; only approved versions can be used"),
			("Admin", "Add a customer site and a client crane with serial number", "Equipment linked to customer, site and type"),
			("Admin", "Register a company test instrument with a valid calibration", "Asset shows calibration number and expiry date"),
			("Technical Manager", "Record an inspector's competency and authorization for cranes", "Authorization active with its validity dates"),
		],
	},
	{
		"code": "2", "file": "GS-P2-Request-to-Certificate.pdf",
		"title": "Phase 2: Request to certificate", "title_ar": "المرحلة 2: من الطلب إلى الشهادة",
		"scope": "BR4, part of BR12. Open decisions: D1, D3, D4, D5, D6, D12.",
		"preconditions": "Phase 1 accepted: crane type, approved checklist, calibrated instrument, authorized inspector.",
		"steps": [
			("Sales", "Record a client's phone call as an Inspection Request", "Numbered, status New"),
			("Sales", "Convert the request to a Service Order", "Customer, site and items carried over"),
			("Sales", "Prepare quotation v1 with 15% VAT; get internal approval", "Quotation Approved with validity date"),
			("Sales", "Record client acceptance and LPO; create the Sales Order", "Sales Order submitted with LPO number"),
			("Technical Manager", "Schedule the job and assign an authorized inspector", "Appears on the calendar; no conflict"),
			("Technical Manager", "Issue the Job Order with site contact and time window", "Job Order numbered, planned quantity set"),
			("Inspector", "Complete the on-site Engineer Inspection Report", "Final report PDF; 48-hour clock starts"),
			("Inspector", "Fill the checklist: all Pass, values within limits, photos", "Checklist accepted by server checks"),
			("Technical Manager", "Review the checklist", "State Reviewed, signature stamped"),
			("Authorized approver", "Issue a Safe certificate for 12 months", "Authorized, expiry date calculated, QR code"),
			("Sales", "Email the certificate to the client", "PDF sent and logged"),
			("System", "Update the client equipment", "Next inspection date and current certificate updated"),
			("Accounts", "Open the Work Order Register and create the Sales Invoice", "Register row linked to the invoice"),
		],
	},
	{
		"code": "M", "file": "GS-M-Migration.pdf",
		"title": "Workstream M: Data migration", "title_ar": "ترحيل البيانات من النظام الحالي",
		"scope": "Move masters, client equipment and issued certificates. Open decisions: D14, D15, D16.",
		"preconditions": "An export or authorized read-only access to the current system.",
		"steps": [
			("Admin", "Run a dry-run import on the test site", "Completes with an error list"),
			("Admin", "Compare record counts per entity with the source", "Counts match"),
			("Technical Manager", "Compare a sample of customers, equipment and certificates", "Fields match"),
			("Admin", "Run the import a second time", "No duplicates"),
			("Anyone", "Verify a legacy certificate by number and serial", "Found, with correct status"),
		],
	},
	{
		"code": "3", "file": "GS-P3-Client-Portal.pdf",
		"title": "Phase 3: Client portal", "title_ar": "المرحلة 3: بوابة العملاء",
		"scope": "BR4 (portal), BR15 (client account). Open decisions: D7, D8.",
		"preconditions": "Phase 2 accepted; a client user linked to a customer with certificates.",
		"steps": [
			("Client", "Log in to the portal", "Sees only their own company's certificates"),
			("Client", "Filter certificates and open one", "Correct list; PDF downloads"),
			("Client", "Download several as one PDF and export to Excel", "Merged PDF and Excel file"),
			("Client", "Request re-inspection from an equipment row", "Pre-filled Inspection Request (source: Portal)"),
			("System", "Run the expiry reminder", "Client receives the reminder email"),
			("Anyone", "Scan the certificate QR code", "Verify page shows Valid with minimal data"),
		],
	},
	{
		"code": "4", "file": "GS-P4-Equipment-Suppliers.pdf",
		"title": "Phase 4: Equipment and suppliers", "title_ar": "المرحلة 4: المعدات والموردون",
		"scope": "BR2, BR3, BR4 (resource availability). Open decision: D9.",
		"preconditions": "Test instruments registered; a calibration laboratory to register.",
		"steps": [
			("Technical Manager", "Generate the calibration program", "Instruments expiring within 3 months listed"),
			("Procurement", "Register the laboratory; GM approves it", "On the approved supplier list"),
			("Procurement", "Purchase request, RFQ, comparison, purchase order", "Each step approved; PO to the approved lab"),
			("Technical Manager", "Review the returned calibration certificate and approve", "Asset calibration expiry updated"),
			("Procurement", "Evaluate the received service", "Supplier scorecard updated"),
			("Technical Manager", "Approve the quarterly Resource Availability Verification", "Record locked; activities marked available"),
		],
	},
	{
		"code": "5", "file": "GS-P5-People-Competence.pdf",
		"title": "Phase 5: People and competence", "title_ar": "المرحلة 5: الموارد البشرية والكفاءة",
		"scope": "BR1.",
		"preconditions": "Job competence profile for an inspection engineer.",
		"steps": [
			("HR", "Approve the staffing plan and publish a job opening", "Opening visible on the website"),
			("Applicant", "Apply", "Application recorded"),
			("Technical Manager", "Record the interview evaluation", "Score band: Qualified"),
			("HR", "Send the offer; record acceptance and onboarding", "Employee created"),
			("HR", "Record training attendance and satisfaction", "Training record on the employee"),
			("Technical Manager", "Review qualification and issue authorization", "Inspector authorization active"),
			("Technical Manager", "Assign the new inspector to a job", "Selectable in the schedule"),
		],
	},
	{
		"code": "6", "file": "GS-P6-Quality-I.pdf",
		"title": "Phase 6: Documents and complaints", "title_ar": "المرحلة 6: ضبط الوثائق والشكاوى",
		"scope": "BR6, BR7, BR8, BR11. Open decision: D10.",
		"preconditions": "Record types and retention periods agreed.",
		"steps": [
			("Quality Manager", "Create a controlled document, approve and distribute it", "Issue 01/00 approved; receipt recorded"),
			("Quality Manager", "Revise the document", "01/01 current; 01/00 superseded"),
			("Quality Manager", "Register a client complaint and validate it", "Numbered C/xxx/YYYY; client notified"),
			("Investigator", "Investigate and raise a nonconformity report", "NCR with root cause, linked to the complaint"),
			("Quality Manager", "Open corrective action with three follow-ups", "Actions tracked to completion"),
			("Quality Manager", "Confirm effectiveness and close with client confirmation", "Complaint and CAPA closed"),
			("Quality Manager", "Open the Master List of Records", "The new records are indexed"),
		],
	},
	{
		"code": "7", "file": "GS-P7-Quality-II.pdf",
		"title": "Phase 7: Audit, review and risk", "title_ar": "المرحلة 7: التدقيق والمراجعة والمخاطر",
		"scope": "BR9, BR10, BR12, BR13, BR14 (policy and manual).",
		"preconditions": "Phase 6 accepted; an auditor independent of the audited area.",
		"steps": [
			("Quality Manager", "Approve the annual audit plan and send the notification", "Plan approved; auditee notified"),
			("Internal Auditor", "Complete the audit checklist with one finding", "NCR created from the finding"),
			("General Manager", "Hold the management review", "Inputs filled automatically; minutes and actions saved"),
			("Quality Manager", "Register, score and treat a risk; measure its KPI", "Risk on the matrix with follow-up"),
			("Employee", "Sign the impartiality declaration", "Signed and dated"),
			("Employee", "Acknowledge the quality policy at login", "Acknowledgement recorded"),
		],
	},
	{
		"code": "8", "file": "GS-P8-Plans-Finance.pdf",
		"title": "Phase 8: Plans and finance", "title_ar": "المرحلة 8: الخطط والمالية",
		"scope": "BR14 (plans and reports), BR15 (sales and accounts). Open decision: D11.",
		"preconditions": "Company VAT and CR numbers entered; ZATCA sandbox onboarded.",
		"steps": [
			("General Manager", "Create annual, quarterly, monthly and weekly plans", "Child plans linked to parents"),
			("Inspector", "Log daily activities; manager approves", "Percentage rolls up to the annual plan"),
			("General Manager", "Open the performance report", "Planned and achieved shown with deviations"),
			("Accounts", "Submit a sales invoice with 15% VAT", "Posted to the Saudi chart of accounts"),
			("Accounts", "Send the invoice to the ZATCA sandbox", "Cleared or reported, with QR code"),
			("Sales", "Compare sales plan with actual", "Matches the invoices"),
		],
	},
	{
		"code": "9", "file": "GS-P9-Advanced.pdf",
		"title": "Phase 9: Advanced objectives", "title_ar": "المرحلة 9: الأهداف المتقدمة",
		"scope": "Business objectives. Each item needs its own specification; only the offline example is scripted.",
		"preconditions": "Offline app specification approved.",
		"steps": [
			("Inspector", "Open an assigned job, then go offline", "Job and checklist remain available"),
			("Inspector", "Complete the checklist with photos while offline", "Saved on the device"),
			("Inspector", "Reconnect", "Synchronised once, without duplicates"),
		],
	},
	{
		"code": "ALL", "file": "GS-Overall-Inspection-System.pdf",
		"title": "Overall: whole system", "title_ar": "السيناريو الشامل للنظام",
		"scope": "One continuous story across all phases with the same company and sample data.",
		"preconditions": "All phases accepted.",
		"steps": [
			("HR / Technical Manager", "Hire and authorize an inspector (Phase 5)", "Inspector assignable"),
			("Technical Manager", "Calibrate the test equipment (Phase 4)", "Valid calibration"),
			("Sales to approver", "Take a client request through to a certificate (Phase 2)", "Certificate issued and emailed"),
			("Client", "View and verify the certificate (Phase 3)", "Shown as Valid"),
			("Client / Quality Manager", "Raise a complaint through to corrective action (Phase 6)", "NCR and CAPA closed"),
			("Quality Manager", "Audit and management review (Phase 7)", "The complaint appears in the review inputs"),
			("General Manager", "Open plan and sales reports (Phase 8)", "The work is reflected"),
		],
		# BRD section -> phases that demonstrate it
		"coverage": [
			("BR1", "5"), ("BR2", "4"), ("BR3", "4"), ("BR4", "1, 2, 3, 4"), ("BR5", "1"), ("BR6", "6"),
			("BR7", "0, 6"), ("BR8", "6"), ("BR9", "7"), ("BR10", "7"), ("BR11", "6"), ("BR12", "0, 2, 7"),
			("BR13", "7"), ("BR14", "1, 7, 8"), ("BR15", "3, 8"),
		],
	},
]


def build():
	folder = os.path.join(os.path.dirname(frappe.get_app_path("inspection")), "docs", "green_scenarios", "pdf")
	os.makedirs(folder, exist_ok=True)
	paths = []
	from inspection.docs import SCENARIOS as EXECUTED

	for scenario in SCENARIOS:
		if scenario["code"] in EXECUTED:
			continue  # built and really run: see phase_<n>.py
		code = scenario["code"]
		steps = list(zip(scenario["steps"], STORIES[code], STORIES_AR[code], ROUTES[code], strict=True))
		html = frappe.render_template(
			"inspection/templates/print/green_scenario_plan.html",
			{"scenario": scenario, "steps": steps, "issued": formatdate(today(), "dd-MM-yyyy")},
		)
		path = os.path.join(folder, scenario["file"])
		with open(path, "wb") as handle:
			handle.write(_pdf(html))
		paths.append(path)
	return paths
