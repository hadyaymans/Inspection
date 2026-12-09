"""Where each green-scenario step is done in the system: the menu path, then the page address.

One list per scenario code, in step order (same keys as stories.STORIES). Paths start from the
desk home page; "Inspection" is the app's workspace. Entries marked (planned) name screens that
are not built yet and may change when their phase is built.
"""

W = "Inspection workspace"

ROUTES = {
	"0": [
		f"{W} › Inspection Setup › Inspection Procedure › + Add — /app/inspection-procedure/new",
		"Open the procedure › Actions › Prepare — /app/inspection-procedure/<number>",
		f"{W} › My Approvals › open the procedure › Actions › Review — /app/inspection-procedure/<number>",
		f"{W} › My Approvals › open the procedure › Actions › Approve — /app/inspection-procedure/<number>",
		f"{W} › Approvals › Approval Delegation › + Add › Submit — /app/approval-delegation/new",
		f"{W} › My Approvals › open the second procedure › Actions › Review — /app/inspection-procedure/<number>",
		"Open the approved procedure › Print › format 'Inspection Procedure' › PDF — /app/inspection-procedure/<number>",
	],
	"1": [
		f"{W} › Inspection Setup › Equipment Category › + Add, then Equipment Type › + Add — /app/equipment-type/new",
		f"{W} › Inspection Setup › Reference Standard › + Add — /app/reference-standard/new",
		f"{W} › Inspection Setup › Inspection Method › + Add › Required Test Equipment table (Asset Category); Inspection Type list — /app/inspection-method/new",
		f"{W} › Inspection Setup › Inspection Checklist Template › + Add › Actions (Prepare / Review / Approve) — /app/inspection-checklist-template/new",
		f"{W} › Customers and Equipment › Site Addresses › + Add, then Client Equipment › + Add — /app/client-equipment/new",
		f"{W} › Customers and Equipment › Asset › + Add › calibration section — /app/asset/new",
		f"{W} › Inspectors › Inspector Competency › + Add, then Inspector Authorization › + Add › Actions — /app/inspector-authorization/new",
		f"{W} › Inspection Setup › Equipment Type › open the record › click its title (or ⋯ › Rename) — /app/equipment-type/<code>",
	],
	"2": [
		f"{W} › Operations › Inspection Request › + Add › Actions › Send to Technical — /app/inspection-request/new",
		f"{W} › My Approvals › open the request › Inspection Type per row › Actions › Approve Scope — /app/inspection-request/<number>",
		"Inspection Request › Create › Quotation › Submit — /app/quotation/new",
		"Quotation › Create › Sales Order › Customer's Purchase Order and date › Submit — /app/sales-order/new",
		"Inspection Request › Create › Job Order › Inspectors / Test and Measuring Equipment › Submit — /app/inspection-work-order/new",
		f"{W} › Operations › Job Order › Calendar, then Create › Job Order › Submit — /app/inspection-work-order/view/calendar",
		"Job Order › Start Job, then Checklist › the unit › fill › Actions › Send for Review — /app/inspection-record/<number>",
		"Job Order › Complete Site Visit › preliminary findings — /app/inspection-work-order/<number>",
		f"{W} › My Approvals › open the inspection record › Actions › Review — /app/inspection-record/<number>",
		f"{W} › My Approvals › open the inspection record › Actions › Approve; then Inspection Certificate › Print — /app/inspection-certificate/<number>",
		"Automatic on approval (needs an outgoing Email Account); see Inspection Certificate › Emailed To — /app/inspection-certificate/<number>",
		f"Automatic on approval; check {W} › Customers and Equipment › Client Equipment — /app/client-equipment/<number>",
		f"{W} › Operations › Job Order Register, then Sales Order › Create › Sales Invoice — /app/query-report/Job Order Register",
	],
	"M": [
		"Run the import command on the test site (planned) — bench execute inspection.migration.run",
		"Compare counts: each list view shows its total — /app/customer, /app/client-equipment, /app/inspection-certificate",
		"Open sampled records side by side with the current system",
		"Run the import command again (planned)",
		"Public verify page (planned) — /verify",
	],
	"3": [
		"Portal login — /login, then /my-certificates (planned)",
		"/my-certificates › filters › open a certificate › Download PDF (planned)",
		"/my-certificates › tick several › Download as one PDF / Export Excel (planned)",
		"/my-equipment › equipment row › Request re-inspection (planned)",
		"Automatic daily job; email arrives in the client's inbox",
		"Scan the QR code with a phone camera — /verify/<token> (planned)",
	],
	"4": [
		"Inspection workspace › Equipment › Calibration Program (planned)",
		"Buying workspace › Supplier › + Add › Actions › Approve — /app/supplier/new",
		"Buying workspace › Material Request › Request for Quotation › Supplier Quotation › Purchase Order — /app/material-request/new",
		"Inspection workspace › Equipment › Calibration Certificate Review › + Add (planned)",
		"Buying workspace › Supplier Scorecard — /app/supplier-scorecard",
		"Inspection workspace › Equipment › Resource Availability Verification (planned)",
	],
	"5": [
		"HR workspace › Staffing Plan, then Job Opening › + Add — /app/job-opening/new",
		"Public careers page — /jobs",
		"HR workspace › Interview › Interview Feedback — /app/interview-feedback/new",
		"HR workspace › Job Offer, then Employee Onboarding — /app/job-offer/new",
		"HR workspace › Training Event, then Training Feedback — /app/training-event/new",
		f"{W} › Inspectors › Inspector Qualification (planned), then Inspector Authorization — /app/inspector-authorization/new",
		f"{W} › Operations › Inspection Schedule › assign inspector (planned)",
	],
	"6": [
		"Quality workspace › Controlled Document › + Add › Actions › Approve, then Document Distribution (planned)",
		"Controlled Document › Actions › Revise (planned)",
		"Quality workspace › Complaint Appeal › + Add (planned)",
		"Complaint › Create › Nonconformity Report (planned)",
		"Nonconformity Report › Create › Corrective Preventive Action (planned)",
		"Corrective Preventive Action › Effectiveness › Close (planned)",
		"Quality workspace › Reports › Master List of Records (planned)",
	],
	"7": [
		"Quality workspace › Internal Audit Plan › + Add › Approve › Send notification (planned)",
		"Quality workspace › Audit Checklist › finding › Create NCR (planned)",
		"Quality workspace › Management Review Meeting › + Add (planned)",
		"Quality workspace › Risk Register › + Add (planned)",
		"Shown to the employee as a form after login (planned)",
		"Shown to the employee on first login after a new policy version (planned)",
	],
	"8": [
		"Inspection workspace › Plans › Operational Plan › + Add (planned)",
		"Inspection workspace › Plans › Daily Activity Log › + Add (planned)",
		"Inspection workspace › Reports › Performance Report (planned)",
		"Accounting workspace › Sales Invoice › + Add › Submit — /app/sales-invoice/new",
		"Sales Invoice › ZATCA section › send / check status — /app/sales-invoice/<number>",
		"Selling workspace › Reports › Sales Person Target Variance — /app/query-report/Sales Person Target Variance Based On Item Group",
	],
	"9": [
		"Mobile app › My Jobs (planned)",
		"Mobile app › job › Checklist (planned)",
		"Automatic when the device is online again (planned)",
	],
	"ALL": [
		"See GS-P5, steps 1-6",
		"See GS-P4, steps 1-4",
		"See GS-P2, steps 1-11",
		"See GS-P3, steps 2 and 6",
		"See GS-P6, steps 3-6",
		"See GS-P7, steps 1-3",
		"See GS-P8, steps 3 and 6",
	],
}
