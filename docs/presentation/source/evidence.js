// [requirement, feature, code, screen, demo slide id, expected, test evidence, status]
const V = 'Code + screen';      // read in code and seen on the test site
const CO = 'Code only';         // read in code; screen not exercised or no data
const PA = 'Partial';
const GAP = 'Gap';
const D = 'inspection/doctype/';
const T = 'doctype_triggers/';
exports.front = `# Implementation Evidence Map

Internal preparation document. Verified on 13 December 2026 against \`apps/inspection\` (branch main, HEAD a7e1192 plus uncommitted dashboard changes) and the site \`inspection.erpnext.cloud\`.

Code paths are relative to \`apps/inspection/inspection/\`; \`inspection/doctype/x\` means \`inspection/inspection/doctype/x\`. Tests are function names (without \`test_\`) in \`inspection/tests/test_phase<n>.py\`. **The tests were not re-run for this document**, so "test evidence" means a test exists for the rule.

**Status:** ${V} = read in code and seen on the site · ${CO} = read in code, no screen evidence · ${PA} = part of the requirement is met · ${GAP} = not met or defective.

## Source discrepancies

| Claim | Sources | What is true now |
|---|---|---|
| Automated test count | 138 / 140 / 151 | Older figures from before later tests were added. 13 December 2026, after the gap fixes: 157 run and passed (147 integration, 10 unit), not yet committed |
| "Equipment type brings method, standard and checklist" (BR-P1) | BR vs code | Checklist, service item and method are filled; the standard comes through the checklist items (fixed 13 Dec) |
| "Inspector sees only own jobs" (BR-P2b) | BR vs code | True on Inspector Today and, since 13 Dec, on job order and record lists |
| "Uncalibrated equipment refused" | Report vs code | Chosen instruments are checked; one is required when the method lists a category (since 13 Dec) |
| ZATCA excluded | Report vs site | \`ksa_compliance\` 0.63.1 is installed on the test site |
| Acceptance form (client test guide) | Guide | The decision table lists phases 0–4 only, though the guide tests 0–8 |`;

exports.phases = [
['Phase 0 — Foundations', [
['Roles define who sees and does what', '9 app roles + ERPNext/HR roles', 'install.py ROLES; DocType permissions', 'User / Role', 'p0demo', 'Actions differ per role', 'wrong_order_and_wrong_role_are_refused', V],
['Draft → Preparation → Review → Approval, no skipping', 'Workflows + server guard', D + 'approval_signature/approval_signature.py; hooks.py "*"', 'INR-2026-00001 Approvals table', 'p0demo', 'One signature per step', 'full_cycle_is_signed_by_the_server, direct_submit_and_direct_state_change_are_refused', V],
['Signed content cannot change', 'Lock after first signature', 'approval_signature.stamp → _content_changed', 'Record form read only', 'p0demo', 'Refused until Send Back', 'signed_content_is_locked, send_back_voids_earlier_signatures', V],
['In-system signature with clean image', 'Name, designation, time, image', T + 'core/user/user.py', 'Certificate print', 'p0demo', 'Signature table printed', 'typed_signatures_are_discarded', PA + ': no signature images uploaded for demo users'],
['Delegation for a period', 'Approval Delegation', D + 'approval_delegation/', 'Approval Delegation list', 'p0demo', '"On behalf of" on signature', 'delegate_signs_on_behalf_and_loses_role_on_cancel, delegation_scope_and_expiry_are_enforced', V],
['Automatic numbering', 'autoname per DocType', 'DocType JSON / controllers', 'Any list', 'p0demo', 'Number assigned, not typed', 'covered by cycle tests', V],
['Arabic/English print with form code and page', 'Print formats + control box', 'templates/print/control_box.html; inspection/print_format/', 'CERT-2026-00001 print', 'p0demo', 'Bilingual PDF', 'print_format_has_control_box_and_signatures', V],
['Audit trail', 'Frappe track changes', 'DocType setting', 'Activity timeline', 'p0demo', 'History visible', '—', V],
]],
['Phase 1 — Master data', [
['Clients, project codes, sites, contacts', 'Custom tables on Customer and Address', 'inspection/custom/customer.json, address.json; ' + T + 'selling/customer, contacts/address', 'Customer › Projects', 'p1demo', 'Unique codes; only active projects', 'customer_projects_reach_their_sites, project_codes_are_checked', V],
['Equipment types with own attributes, no programmer', 'Equipment Type + attributes', D + 'equipment_type/', 'Equipment Type EOT', 'p1demo', 'Data-only new type', 'equipment_type_keys_are_checked', V],
['Standards with acceptance limits', 'Reference Standard criteria', D + 'reference_standard/, inspection_checklist_template/', 'BS-7121', 'p1demo', 'Limits copied to template', 'limits_are_checked, measured_item_takes_the_most_specific_limits', V],
['Equipment type picks method, standard, checklist', 'Checklist picked automatically', D + 'inspection_checklist_template (get_current_template)', 'Request / job order', 'p1demo', 'Current approved template linked', 'only_the_approved_current_version_is_used', V],
['Only approved, versioned checklists and procedures', 'Versioning + sign-off', 'versioning.py; template controller', 'CL-EOT-v1', 'p1demo', 'Draft version unusable', 'template_refuses_wrong_entries, template_needs_an_approved_procedure', V],
['Job order keeps its checklist version', 'Template stored on row and record', D + 'inspection_work_order (set_templates), inspection_record (load_template)', 'JO-2026-00001', 'p1demo', 'Old jobs unchanged by v2', 'no dedicated test found', CO],
['Client equipment register', 'Client Equipment', D + 'client_equipment/', 'CEQ-00003', 'p1demo', 'Serial unique per client', 'client_equipment_checks', V],
['Inspector competency and authorization with expiry alerts', 'Two DocTypes + daily jobs', D + 'inspector_competency/, inspector_authorization/', 'IAUTH-2026-00004', 'p1demo', 'Alert before expiry', 'authorization_rests_on_a_competency, authorization_cannot_outlast_the_competency', V],
]],
['Phase 2 — Request to certificate', [
['Request then technical scope (service order)', 'Inspection Request workflow', D + 'inspection_request/', 'IR-2026-00003', 'demoA', 'Locked after Approve Scope', 'crane_from_request_to_certificate', V],
['Quotation: number, version, validity, VAT 15 %', 'make_quotation + hook', T + 'selling/quotation', 'Quotation', 'demoA', 'Amend gives new version', 'crane_from_request_to_certificate', V],
['No job order before LPO and Sales Order', 'accept_quotation + validate', T + 'selling/sales_order; inspection_work_order.validate_request', 'Client Accepted dialog', 'demoA', 'Sales Order submitted', 'job_needs_a_sales_order, client_accepted_creates_the_sales_order', V],
['Authorized, free, unconflicted inspector', 'Checks on submit', D + 'inspection_work_order (validate_inspectors)', 'Schedule dialog', 'demoB', 'Refusal message', 'unauthorized_inspector_is_refused, double_booking_is_refused, conflict_of_interest_is_refused', V],
['No out-of-service or uncalibrated instrument', 'validate_test_equipment', 'inspection_work_order.py', 'Schedule dialog', 'demoB', 'Not offered / refused', 'expired_or_out_of_service_test_equipment_is_refused', PA + ': instruments are required only when the method lists a category'],
['Results, measurements, photos', 'Inspection Record', D + 'inspection_record/; page/inspector_today', 'Inspector Today', 'demoB', 'Mandatory items enforced', 'mandatory_checks_and_photos', V],
['Unsafe unless Technical Manager overrides with reason', 'set_result', 'inspection_record.py', 'INR-2026-00002', 'demoB', 'computed_result vs result', 'out_of_limits_is_unsafe_unless_tm_overrides', V],
['Three different people', 'check_signers', 'inspection_record.py', 'My Approvals', 'demoC', 'Second role refused', 'review_and_approve_from_my_approvals', V],
['Certificate (1/3/6/12 months) or report; not editable', 'issue() on approval', D + 'inspection_certificate/', 'CERT / RPT', 'demoC', 'CERT-YYYY-##### or RPT-', 'unsafe_issues_a_report, correction_supersedes_the_old_certificate', V],
['QR verification', 'Random key + public page', 'www/verify_certificate.py', '/verify-certificate', 'demoD', 'Status, dates, type, serial', 'verification_by_qr_or_number_and_serial', V],
['E-mail to client', 'email_certificate', 'inspection_certificate.py', 'Emailed On field', 'demoC', 'PDF attached', 'crane_from_request_to_certificate', CO + ': delivery to verify in rehearsal'],
['48-working-hour report deadline', 'add_working_hours + hourly flag', 'working_hours.py; flag_late_reports', 'Job order Report Due By', 'demoB', 'Late flagged, TM alerted', 'late_report_is_flagged', PA + ': weekends listed; public holidays still to add'],
['Invoice after reports', 'make_sales_invoice + hook', T + 'accounting/sales_invoice', 'Request › Create Invoice', 'demoC', 'Refused before Certified', 'invoice_waits_for_the_certificate', V],
['Change request if the client changes the order', 'Inspection Change Request', D + 'inspection_change_request/', 'Request › Create', 'demoA', 'Price change needs revised quotation', 'change_request_with_price_needs_revised_quotation', CO],
['Job order register (no prices for TM), performance', 'Two reports', 'inspection/report/', 'Reports', 'demoC', 'Lists jobs', 'register_hides_prices_from_technical_manager', V],
['Schedule visible per inspector', 'Job order calendar', 'inspection_work_order_calendar.js', 'Job Order calendar', 'demoB', 'Titled by lead inspector', '—', V],
]],
['Phase 2b — Fewer screens', [
['Request is the hub with one Next button', 'get_progress, add_next_step', D + 'inspection_request/inspection_request.js', 'IR-2026-00001', 'demoA', 'Only the permitted step shows', 'hub_follows_the_job_to_the_invoice, sales_cannot_schedule', V],
['Sales Order automatic on acceptance', 'accept_quotation', 'inspection_request.py', 'Dialog', 'demoA', 'No manual Sales Order', 'acceptance_needs_a_submitted_quotation', V],
['One scheduling window', 'schedule_jobs', 'inspection_request.py', 'Dialog', 'demoB', 'One bad row cancels all', 'one_dialog_groups_rows_into_job_orders, a_refused_row_cancels_the_whole_dialog', V],
['Inspector Today, own jobs, no prices', 'Desk page', 'page/inspector_today/', '/desk/inspector-today', 'demoB', 'Actions only for jobs dated today or earlier', 'inspector_sees_only_own_jobs, checklist_from_today_page_to_review', V],
['Approve from My Approvals', 'Desk page', 'page/inspection_approvals/', '/desk/inspection-approvals', 'demoC', 'Card per record', 'review_and_approve_from_my_approvals', V],
]],
['Phase 3 — Client portal', [
['Secure login, own data only', 'customer_of(session user)', 'portal.py; www/client.py', '/client', 'p3demo', 'Other client refused', 'client_sees_only_own_certificates, another_clients_certificate_cannot_be_reached', V],
['Search, filters, expiry colours, downloads', 'certificates(), downloads', 'portal.py', 'Certificates tab', 'p3demo', 'PDF, merged PDF, Excel', 'expiry_flags_and_filters, bundle_pdf_and_excel', V],
['Reports and history', 'report(), project_followup()', 'portal.py', 'Reports tab', 'p3demo', 'Per equipment status', 'project_follow_up', V],
['Request new or re-inspection', 'submit_request', 'portal.py', 'Request Inspection tab', 'demoA', 'Draft request for Sales', 'client_asks_for_inspection_and_follows_it, reinspection_of_an_unsafe_crane', V],
['Document library and notifications', 'Client Document; reminders 60/30', D + 'client_document/; send_expiry_reminders', 'Documents tab', 'p3demo', 'One reminder each', 'documents_library, expiry_reminders_go_once', V],
['Public verification with minimum data', 'verify page, 30/hour', 'www/verify_certificate.py', '/verify-certificate', 'demoD', 'No client name', 'verification_is_rate_limited, old_certificates_verify_with_their_status', V],
]],
['Phase 4 — Equipment, suppliers, purchasing', [
['Instrument file, calibration, 3-month alert', 'Asset + Calibration Record', T + 'assets/asset; ' + D + 'calibration_record/', 'CAL-2026-00001', 'p4demo', 'Valid / Due / Expired', 'calibration_certificate_is_reviewed_before_it_counts, calibration_due_alert_three_months_ahead', V],
['Maintenance, faults, out / return', 'Equipment Service Log', D + 'equipment_service_log/', 'Service log list', 'p4demo', 'Return by TM after OK', 'return_to_service_only_by_the_technical_manager_after_a_passed_check', V],
['Access, software validation, backups, storage', 'Four DocTypes', D + 'access_authorization/, lab_software/, backup_log/, storage_condition_log/', 'Test Equipment section', 'p4demo', 'Restricted asset refused', 'restricted_equipment_needs_an_authorized_inspector, software_validation_and_password, storage_reading_outside_limits_needs_action', CO],
['Supplier evaluation 80 / 65', 'Supplier Evaluation', D + 'supplier_evaluation/', 'SEV list', 'p4demo', 'Status written on supplier', 'evaluation_grades', V],
['Request → technical → GM → order → receipt', 'Workflow + hooks', 'install.py; ' + T + 'buying/', 'MAT-MR-2026-00001', 'p4demo', 'Order refused for unapproved', 'purchase_request_needs_the_general_managers_approval, no_purchase_order_to_an_unapproved_supplier, receipt_is_evaluated_before_submit', V],
['Quarterly capability; unavailable work blocked', 'Capability Review / Exception', D + 'capability_review/', 'CAP-2026-00001', 'p4demo', 'Refused at Approve Scope', 'unavailable_activity_is_refused, approved_subcontractor_or_exception_lets_it_through', V],
['Type C independence', 'Who Worked On It', 'inspection_work_order.worked_on', 'CEQ form', 'p1demo', 'Inspector refused', 'inspector_who_repaired_the_equipment_may_not_inspect_it', V],
]],
['Phase 5 — People and competence', [
['HR cycle: hire, train, appraise, leave, separation', 'Standard HRMS + custom fields', 'inspection/custom/designation.json; install.make_phase5_records', 'People section', 'p5demo', 'Standard screens', 'setup', CO],
['Training plan, requests, effectiveness', 'Three DocTypes', D + 'training_plan/, training_request/, training_effectiveness/; ' + T + 'hr/training_event', 'TRQ-2026-00001', 'p5demo', 'Request becomes Attended', 'training_request_is_approved_then_attended, training_plan_follows_the_events, training_effectiveness', V],
['Qualification before authorization', 'Inspector Qualification', D + 'inspector_qualification/', 'IQ-2026-00002', 'p5demo', '76 % pass score', 'authorization_needs_a_qualified_record, qualify_needs_the_pass_score_and_satisfactory_orientation', V],
['Expired authorization or leave blocks', 'inspector_query, validate_inspectors', D + 'inspector_authorization/', 'Schedule dialog', 'p5demo', 'Hidden and refused', 'expired_authorization_hides_and_blocks, approved_leave_hides_and_blocks', V],
['Qualified list and competency matrix', 'Two reports', 'inspection/report/', 'Reports', 'p5demo', 'Who and until when', 'reports', V],
['Mobile check-in with location', 'HRMS geolocation setting', 'install.make_phase5_records', 'Frappe HR app', null, 'Location stored on check-in', '—', CO + ': needs a phone over HTTPS'],
]],
['Phase 6 — Quality management I', [
['Controlled documents: code, issue, revision, three signers', 'Quality Document', D + 'quality_document/', 'Quality Document', 'p6demo1', 'Effective after approval', 'code_issue_revision_and_three_signers', CO],
['Distribution and acknowledgement of the current version only', 'Quality Document (copies table)', D + 'quality_document_distribution/', 'Quality Document', 'p6demo1', 'Old version not distributable', 'distribution_only_of_the_current_version', CO],
['Revision by change request; withdraw; periodic review', 'Document Change Request + daily job', D + 'document_change_request/', 'Document Change Request', 'p6demo1', 'Old version superseded', 'revision_through_a_change_request_supersedes_and_withdraws_copies, withdrawn_document_is_archived_and_not_distributed, periodic_review_and_reminder', CO],
['Records register with retention periods', 'Record Type', D + 'record_type/', 'Records register', 'p6demo1', 'Editable defaults', 'records_register_defaults_are_editable', CO],
['Complaint / appeal to nonconformity to corrective action', 'Complaint, Nonconformity Report, Corrective Action', D + 'complaint/, nonconformity_report/, corrective_action/', 'Quality section', 'p6demo2', 'Effectiveness verified by another person', 'complaint_to_effective_corrective_action, ineffective_action_opens_a_follow_on', CO],
['Satisfaction survey; poor result alerts', 'Customer Satisfaction Survey', D + 'customer_satisfaction_survey/', 'Survey list', 'p6demo2', 'Complaint opened', 'dissatisfied_survey_alerts_and_becomes_a_complaint', CO],
]],
['Phase 7 — Quality management II', [
['Audit plan, checklist, findings', 'Internal Audit Plan, Internal Audit', D + 'internal_audit_plan/, internal_audit/', 'Audit plan', 'p7demo2', 'Finding becomes NCR', 'audit_plan_keeps_auditors_off_their_own_work_and_notifies, audit_finding_becomes_a_nonconformity', CO],
['Management review with 15 inputs and follow-up', 'Management Review', D + 'management_review/', 'Management Review', 'p7demo2', 'Inputs gathered', 'management_review_gathers_data_and_follows_up', CO],
['Risk matrix, treatment, quarterly indicator', 'Risk', D + 'risk/', 'Risk list', 'p7demo2', 'Score and owner', 'risk_matrix_treatment_and_quarterly_indicator', CO],
['Declared relationship keeps inspector off; visits; committee', 'Inspector Conflict of Interest, Surprise Visit, Impartiality Committee Meeting', D + 'inspector_conflict_of_interest/', 'Relationships register', 'p7demo1', 'Inspector not offered / refused', 'declared_relationship_keeps_the_inspector_off_and_suggests_another, surprise_visit_and_impartiality_committee', CO],
['Policy acknowledged again after a new version', 'Policy acknowledgement', D + 'policy_acknowledgement/', 'Setup / Quality', 'p7demo1', 'New acknowledgement asked', 'policy_is_acknowledged_again_after_a_new_version', CO],
['Company registration expiry alert', 'Daily job', 'hooks.py scheduler_events', 'Company registration list', null, 'Alert before expiry', 'company_registration_expiry_alert', CO],
]],
['Phase 8 — Plans, performance, sales', [
['Annual → quarterly → monthly → daily plans', 'Operational Plan', D + 'operational_plan/', 'Operational Plan', 'p8demo', 'Levels kept consistent', 'annual_plan_breaks_down_and_keeps_its_levels', V],
['Daily activity updates every level', 'Daily Activity', D + 'daily_activity/', 'Daily Activity', 'p8demo', 'Actuals roll up after approval', 'approved_day_updates_every_plan_up_to_the_annual_one, daily_activity_rules', V],
['Sales reports equal the invoices', 'Sales Analysis, Target vs Actual', 'inspection/report/', 'Inspection Sales Analysis', 'p8demo', 'Matches = Yes', 'sales_reports_match_the_invoices', V],
['Cost and profit per job and invoice', 'costing.py', 'costing.py', 'Invoice and analysis columns', 'p8demo', 'Profit and margin', 'job_cost_and_invoice_profit, working_hours_between', PA + ': added 13 Dec; margin figures need business validation of the cost rates'],
]],
['Dashboard', [
['Role-based dashboard', 'Page inspection-dashboard', 'dashboard/, inspection/page/inspection_dashboard/', '/desk/inspection-dashboard', 'p0demo', 'Sections by role', 'tests/test_dashboard.py (8 in working tree)', PA + ': uncommitted work from another session'],
]],
];

exports.back = `## Gaps found and closed (13 December 2026, not yet committed)

| # | Was | Fix | Test |
|---|---|---|---|
| 1 | Lead inspector name empty on job orders | set with the inspector; patch for old records | test_lead_inspector_is_named |
| 2 | General Manager refused on Inspection Sales Analysis | read/report on Sales Invoice | test_sales_reports_match_the_invoices |
| 3 | Inspection method not auto-filled | taken from the checklist template | test_equipment_brings_the_method_of_its_checklist |
| 4 | Required instrument category not enforced | validate_required_equipment | test_method_needs_its_test_equipment |
| 5 | No Holiday List | Fri/Sat list set on the test site (data, redo on production) | — |
| 6 | Inspector could list all job orders and records | permission_query_conditions, has_permission | test_inspector_sees_only_the_jobs_they_are_on |
| 7 | Inspector Performance dropped the To day | before the next day | test_inspector_performance_includes_the_to_day |
| 8 | Managers saw partial or refused inspector reports | Data column, read access | test_reports_show_every_inspector_to_the_managers |
| 9 | Supervisor link showed another name | public/js/employee_link.js | checked by hand |

## Still to verify by hand

E-mail delivery from the configured mailbox, QR scan from a phone, mobile check-in, Phases 6 and 7 screens with real records, printed PDF layout with signature images.`;
