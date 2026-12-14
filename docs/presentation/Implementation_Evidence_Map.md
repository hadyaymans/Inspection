# Implementation Evidence Map

Internal preparation document. Verified on 13 December 2026 against `apps/inspection` (branch main, HEAD a7e1192 plus uncommitted dashboard changes) and the site `inspection.erpnext.cloud`.

Code paths are relative to `apps/inspection/inspection/`; `inspection/doctype/x` means `inspection/inspection/doctype/x`. Tests are function names (without `test_`) in `inspection/tests/test_phase<n>.py`. **The tests were not re-run for this document**, so "test evidence" means a test exists for the rule.

**Status:** Code + screen = read in code and seen on the site · Code only = read in code, no screen evidence · Partial = part of the requirement is met · Gap = not met or defective.

## Source discrepancies

| Claim | Sources | What is true now |
|---|---|---|
| Automated test count | 138 / 140 / 151 | Older figures from before later tests were added. 13 December 2026, after the gap fixes: 157 run and passed (147 integration, 10 unit), not yet committed |
| "Equipment type brings method, standard and checklist" (BR-P1) | BR vs code | Checklist, service item and method are filled; the standard comes through the checklist items (fixed 13 Dec) |
| "Inspector sees only own jobs" (BR-P2b) | BR vs code | True on Inspector Today and, since 13 Dec, on job order and record lists |
| "Uncalibrated equipment refused" | Report vs code | Chosen instruments are checked; one is required when the method lists a category (since 13 Dec) |
| ZATCA excluded | Report vs site | `ksa_compliance` 0.63.1 is installed on the test site |
| Acceptance form (client test guide) | Guide | The decision table lists phases 0–4 only, though the guide tests 0–8 |

## Phase 0 — Foundations

| Business requirement | Implemented feature | Relevant code | System screen | Demo step (slide) | Expected result | Test evidence | Status |
|---|---|---|---|---|---|---|---|
| Roles define who sees and does what | 9 app roles + ERPNext/HR roles | install.py ROLES; DocType permissions | User / Role | 14 | Actions differ per role | wrong_order_and_wrong_role_are_refused | Code + screen |
| Draft → Preparation → Review → Approval, no skipping | Workflows + server guard | inspection/doctype/approval_signature/approval_signature.py; hooks.py "*" | INR-2026-00001 Approvals table | 14 | One signature per step | full_cycle_is_signed_by_the_server, direct_submit_and_direct_state_change_are_refused | Code + screen |
| Signed content cannot change | Lock after first signature | approval_signature.stamp → _content_changed | Record form read only | 14 | Refused until Send Back | signed_content_is_locked, send_back_voids_earlier_signatures | Code + screen |
| In-system signature with clean image | Name, designation, time, image | doctype_triggers/core/user/user.py | Certificate print | 14 | Signature table printed | typed_signatures_are_discarded | Partial: no signature images uploaded for demo users |
| Delegation for a period | Approval Delegation | inspection/doctype/approval_delegation/ | Approval Delegation list | 14 | "On behalf of" on signature | delegate_signs_on_behalf_and_loses_role_on_cancel, delegation_scope_and_expiry_are_enforced | Code + screen |
| Automatic numbering | autoname per DocType | DocType JSON / controllers | Any list | 14 | Number assigned, not typed | covered by cycle tests | Code + screen |
| Arabic/English print with form code and page | Print formats + control box | templates/print/control_box.html; inspection/print_format/ | CERT-2026-00001 print | 14 | Bilingual PDF | print_format_has_control_box_and_signatures | Code + screen |
| Audit trail | Frappe track changes | DocType setting | Activity timeline | 14 | History visible | — | Code + screen |

## Phase 1 — Master data

| Business requirement | Implemented feature | Relevant code | System screen | Demo step (slide) | Expected result | Test evidence | Status |
|---|---|---|---|---|---|---|---|
| Clients, project codes, sites, contacts | Custom tables on Customer and Address | inspection/custom/customer.json, address.json; doctype_triggers/selling/customer, contacts/address | Customer › Projects | 21 | Unique codes; only active projects | customer_projects_reach_their_sites, project_codes_are_checked | Code + screen |
| Equipment types with own attributes, no programmer | Equipment Type + attributes | inspection/doctype/equipment_type/ | Equipment Type EOT | 21 | Data-only new type | equipment_type_keys_are_checked | Code + screen |
| Standards with acceptance limits | Reference Standard criteria | inspection/doctype/reference_standard/, inspection_checklist_template/ | BS-7121 | 21 | Limits copied to template | limits_are_checked, measured_item_takes_the_most_specific_limits | Code + screen |
| Equipment type picks method, standard, checklist | Checklist picked automatically | inspection/doctype/inspection_checklist_template (get_current_template) | Request / job order | 21 | Current approved template linked | only_the_approved_current_version_is_used | Code + screen |
| Only approved, versioned checklists and procedures | Versioning + sign-off | versioning.py; template controller | CL-EOT-v1 | 21 | Draft version unusable | template_refuses_wrong_entries, template_needs_an_approved_procedure | Code + screen |
| Job order keeps its checklist version | Template stored on row and record | inspection/doctype/inspection_work_order (set_templates), inspection_record (load_template) | JO-2026-00001 | 21 | Old jobs unchanged by v2 | no dedicated test found | Code only |
| Client equipment register | Client Equipment | inspection/doctype/client_equipment/ | CEQ-00003 | 21 | Serial unique per client | client_equipment_checks | Code + screen |
| Inspector competency and authorization with expiry alerts | Two DocTypes + daily jobs | inspection/doctype/inspector_competency/, inspector_authorization/ | IAUTH-2026-00004 | 21 | Alert before expiry | authorization_rests_on_a_competency, authorization_cannot_outlast_the_competency | Code + screen |

## Phase 2 — Request to certificate

| Business requirement | Implemented feature | Relevant code | System screen | Demo step (slide) | Expected result | Test evidence | Status |
|---|---|---|---|---|---|---|---|
| Request then technical scope (service order) | Inspection Request workflow | inspection/doctype/inspection_request/ | IR-2026-00003 | 36 | Locked after Approve Scope | crane_from_request_to_certificate | Code + screen |
| Quotation: number, version, validity, VAT 15 % | make_quotation + hook | doctype_triggers/selling/quotation | Quotation | 36 | Amend gives new version | crane_from_request_to_certificate | Code + screen |
| No job order before LPO and Sales Order | accept_quotation + validate | doctype_triggers/selling/sales_order; inspection_work_order.validate_request | Client Accepted dialog | 36 | Sales Order submitted | job_needs_a_sales_order, client_accepted_creates_the_sales_order | Code + screen |
| Authorized, free, unconflicted inspector | Checks on submit | inspection/doctype/inspection_work_order (validate_inspectors) | Schedule dialog | 37 | Refusal message | unauthorized_inspector_is_refused, double_booking_is_refused, conflict_of_interest_is_refused | Code + screen |
| No out-of-service or uncalibrated instrument | validate_test_equipment | inspection_work_order.py | Schedule dialog | 37 | Not offered / refused | expired_or_out_of_service_test_equipment_is_refused | Partial: instruments are required only when the method lists a category |
| Results, measurements, photos | Inspection Record | inspection/doctype/inspection_record/; page/inspector_today | Inspector Today | 37 | Mandatory items enforced | mandatory_checks_and_photos | Code + screen |
| Unsafe unless Technical Manager overrides with reason | set_result | inspection_record.py | INR-2026-00002 | 37 | computed_result vs result | out_of_limits_is_unsafe_unless_tm_overrides | Code + screen |
| Three different people | check_signers | inspection_record.py | My Approvals | 39 | Second role refused | review_and_approve_from_my_approvals | Code + screen |
| Certificate (1/3/6/12 months) or report; not editable | issue() on approval | inspection/doctype/inspection_certificate/ | CERT / RPT | 39 | CERT-YYYY-##### or RPT- | unsafe_issues_a_report, correction_supersedes_the_old_certificate | Code + screen |
| QR verification | Random key + public page | www/verify_certificate.py | /verify-certificate | 40 | Status, dates, type, serial | verification_by_qr_or_number_and_serial | Code + screen |
| E-mail to client | email_certificate | inspection_certificate.py | Emailed On field | 39 | PDF attached | crane_from_request_to_certificate | Code only: delivery to verify in rehearsal |
| 48-working-hour report deadline | add_working_hours + hourly flag | working_hours.py; flag_late_reports | Job order Report Due By | 37 | Late flagged, TM alerted | late_report_is_flagged | Partial: weekends listed; public holidays still to add |
| Invoice after reports | make_sales_invoice + hook | doctype_triggers/accounting/sales_invoice | Request › Create Invoice | 39 | Refused before Certified | invoice_waits_for_the_certificate | Code + screen |
| Change request if the client changes the order | Inspection Change Request | inspection/doctype/inspection_change_request/ | Request › Create | 36 | Price change needs revised quotation | change_request_with_price_needs_revised_quotation | Code only |
| Job order register (no prices for TM), performance | Two reports | inspection/report/ | Reports | 39 | Lists jobs | register_hides_prices_from_technical_manager | Code + screen |
| Schedule visible per inspector | Job order calendar | inspection_work_order_calendar.js | Job Order calendar | 37 | Titled by lead inspector | — | Code + screen |

## Phase 2b — Fewer screens

| Business requirement | Implemented feature | Relevant code | System screen | Demo step (slide) | Expected result | Test evidence | Status |
|---|---|---|---|---|---|---|---|
| Request is the hub with one Next button | get_progress, add_next_step | inspection/doctype/inspection_request/inspection_request.js | IR-2026-00001 | 36 | Only the permitted step shows | hub_follows_the_job_to_the_invoice, sales_cannot_schedule | Code + screen |
| Sales Order automatic on acceptance | accept_quotation | inspection_request.py | Dialog | 36 | No manual Sales Order | acceptance_needs_a_submitted_quotation | Code + screen |
| One scheduling window | schedule_jobs | inspection_request.py | Dialog | 37 | One bad row cancels all | one_dialog_groups_rows_into_job_orders, a_refused_row_cancels_the_whole_dialog | Code + screen |
| Inspector Today, own jobs, no prices | Desk page | page/inspector_today/ | /desk/inspector-today | 37 | Actions only for jobs dated today or earlier | inspector_sees_only_own_jobs, checklist_from_today_page_to_review | Code + screen |
| Approve from My Approvals | Desk page | page/inspection_approvals/ | /desk/inspection-approvals | 39 | Card per record | review_and_approve_from_my_approvals | Code + screen |

## Phase 3 — Client portal

| Business requirement | Implemented feature | Relevant code | System screen | Demo step (slide) | Expected result | Test evidence | Status |
|---|---|---|---|---|---|---|---|
| Secure login, own data only | customer_of(session user) | portal.py; www/client.py | /client | 45 | Other client refused | client_sees_only_own_certificates, another_clients_certificate_cannot_be_reached | Code + screen |
| Search, filters, expiry colours, downloads | certificates(), downloads | portal.py | Certificates tab | 45 | PDF, merged PDF, Excel | expiry_flags_and_filters, bundle_pdf_and_excel | Code + screen |
| Reports and history | report(), project_followup() | portal.py | Reports tab | 45 | Per equipment status | project_follow_up | Code + screen |
| Request new or re-inspection | submit_request | portal.py | Request Inspection tab | 36 | Draft request for Sales | client_asks_for_inspection_and_follows_it, reinspection_of_an_unsafe_crane | Code + screen |
| Document library and notifications | Client Document; reminders 60/30 | inspection/doctype/client_document/; send_expiry_reminders | Documents tab | 45 | One reminder each | documents_library, expiry_reminders_go_once | Code + screen |
| Public verification with minimum data | verify page, 30/hour | www/verify_certificate.py | /verify-certificate | 40 | No client name | verification_is_rate_limited, old_certificates_verify_with_their_status | Code + screen |

## Phase 4 — Equipment, suppliers, purchasing

| Business requirement | Implemented feature | Relevant code | System screen | Demo step (slide) | Expected result | Test evidence | Status |
|---|---|---|---|---|---|---|---|
| Instrument file, calibration, 3-month alert | Asset + Calibration Record | doctype_triggers/assets/asset; inspection/doctype/calibration_record/ | CAL-2026-00001 | 53 | Valid / Due / Expired | calibration_certificate_is_reviewed_before_it_counts, calibration_due_alert_three_months_ahead | Code + screen |
| Maintenance, faults, out / return | Equipment Service Log | inspection/doctype/equipment_service_log/ | Service log list | 53 | Return by TM after OK | return_to_service_only_by_the_technical_manager_after_a_passed_check | Code + screen |
| Access, software validation, backups, storage | Four DocTypes | inspection/doctype/access_authorization/, lab_software/, backup_log/, storage_condition_log/ | Test Equipment section | 53 | Restricted asset refused | restricted_equipment_needs_an_authorized_inspector, software_validation_and_password, storage_reading_outside_limits_needs_action | Code only |
| Supplier evaluation 80 / 65 | Supplier Evaluation | inspection/doctype/supplier_evaluation/ | SEV list | 53 | Status written on supplier | evaluation_grades | Code + screen |
| Request → technical → GM → order → receipt | Workflow + hooks | install.py; doctype_triggers/buying/ | MAT-MR-2026-00001 | 53 | Order refused for unapproved | purchase_request_needs_the_general_managers_approval, no_purchase_order_to_an_unapproved_supplier, receipt_is_evaluated_before_submit | Code + screen |
| Quarterly capability; unavailable work blocked | Capability Review / Exception | inspection/doctype/capability_review/ | CAP-2026-00001 | 53 | Refused at Approve Scope | unavailable_activity_is_refused, approved_subcontractor_or_exception_lets_it_through | Code + screen |
| Type C independence | Who Worked On It | inspection_work_order.worked_on | CEQ form | 21 | Inspector refused | inspector_who_repaired_the_equipment_may_not_inspect_it | Code + screen |

## Phase 5 — People and competence

| Business requirement | Implemented feature | Relevant code | System screen | Demo step (slide) | Expected result | Test evidence | Status |
|---|---|---|---|---|---|---|---|
| HR cycle: hire, train, appraise, leave, separation | Standard HRMS + custom fields | inspection/custom/designation.json; install.make_phase5_records | People section | 59 | Standard screens | setup | Code only |
| Training plan, requests, effectiveness | Three DocTypes | inspection/doctype/training_plan/, training_request/, training_effectiveness/; doctype_triggers/hr/training_event | TRQ-2026-00001 | 59 | Request becomes Attended | training_request_is_approved_then_attended, training_plan_follows_the_events, training_effectiveness | Code + screen |
| Qualification before authorization | Inspector Qualification | inspection/doctype/inspector_qualification/ | IQ-2026-00002 | 59 | 76 % pass score | authorization_needs_a_qualified_record, qualify_needs_the_pass_score_and_satisfactory_orientation | Code + screen |
| Expired authorization or leave blocks | inspector_query, validate_inspectors | inspection/doctype/inspector_authorization/ | Schedule dialog | 59 | Hidden and refused | expired_authorization_hides_and_blocks, approved_leave_hides_and_blocks | Code + screen |
| Qualified list and competency matrix | Two reports | inspection/report/ | Reports | 59 | Who and until when | reports | Code + screen |
| Mobile check-in with location | HRMS geolocation setting | install.make_phase5_records | Frappe HR app | — | Location stored on check-in | — | Code only: needs a phone over HTTPS |

## Phase 6 — Quality management I

| Business requirement | Implemented feature | Relevant code | System screen | Demo step (slide) | Expected result | Test evidence | Status |
|---|---|---|---|---|---|---|---|
| Controlled documents: code, issue, revision, three signers | Quality Document | inspection/doctype/quality_document/ | Quality Document | 65 | Effective after approval | code_issue_revision_and_three_signers | Code only |
| Distribution and acknowledgement of the current version only | Quality Document (copies table) | inspection/doctype/quality_document_distribution/ | Quality Document | 65 | Old version not distributable | distribution_only_of_the_current_version | Code only |
| Revision by change request; withdraw; periodic review | Document Change Request + daily job | inspection/doctype/document_change_request/ | Document Change Request | 65 | Old version superseded | revision_through_a_change_request_supersedes_and_withdraws_copies, withdrawn_document_is_archived_and_not_distributed, periodic_review_and_reminder | Code only |
| Records register with retention periods | Record Type | inspection/doctype/record_type/ | Records register | 65 | Editable defaults | records_register_defaults_are_editable | Code only |
| Complaint / appeal to nonconformity to corrective action | Complaint, Nonconformity Report, Corrective Action | inspection/doctype/complaint/, nonconformity_report/, corrective_action/ | Quality section | 66 | Effectiveness verified by another person | complaint_to_effective_corrective_action, ineffective_action_opens_a_follow_on | Code only |
| Satisfaction survey; poor result alerts | Customer Satisfaction Survey | inspection/doctype/customer_satisfaction_survey/ | Survey list | 66 | Complaint opened | dissatisfied_survey_alerts_and_becomes_a_complaint | Code only |

## Phase 7 — Quality management II

| Business requirement | Implemented feature | Relevant code | System screen | Demo step (slide) | Expected result | Test evidence | Status |
|---|---|---|---|---|---|---|---|
| Audit plan, checklist, findings | Internal Audit Plan, Internal Audit | inspection/doctype/internal_audit_plan/, internal_audit/ | Audit plan | 73 | Finding becomes NCR | audit_plan_keeps_auditors_off_their_own_work_and_notifies, audit_finding_becomes_a_nonconformity | Code only |
| Management review with 15 inputs and follow-up | Management Review | inspection/doctype/management_review/ | Management Review | 73 | Inputs gathered | management_review_gathers_data_and_follows_up | Code only |
| Risk matrix, treatment, quarterly indicator | Risk | inspection/doctype/risk/ | Risk list | 73 | Score and owner | risk_matrix_treatment_and_quarterly_indicator | Code only |
| Declared relationship keeps inspector off; visits; committee | Inspector Conflict of Interest, Surprise Visit, Impartiality Committee Meeting | inspection/doctype/inspector_conflict_of_interest/ | Relationships register | 72 | Inspector not offered / refused | declared_relationship_keeps_the_inspector_off_and_suggests_another, surprise_visit_and_impartiality_committee | Code only |
| Policy acknowledged again after a new version | Policy acknowledgement | inspection/doctype/policy_acknowledgement/ | Setup / Quality | 72 | New acknowledgement asked | policy_is_acknowledged_again_after_a_new_version | Code only |
| Company registration expiry alert | Daily job | hooks.py scheduler_events | Company registration list | — | Alert before expiry | company_registration_expiry_alert | Code only |

## Phase 8 — Plans, performance, sales

| Business requirement | Implemented feature | Relevant code | System screen | Demo step (slide) | Expected result | Test evidence | Status |
|---|---|---|---|---|---|---|---|
| Annual → quarterly → monthly → daily plans | Operational Plan | inspection/doctype/operational_plan/ | Operational Plan | 80 | Levels kept consistent | annual_plan_breaks_down_and_keeps_its_levels | Code + screen |
| Daily activity updates every level | Daily Activity | inspection/doctype/daily_activity/ | Daily Activity | 80 | Actuals roll up after approval | approved_day_updates_every_plan_up_to_the_annual_one, daily_activity_rules | Code + screen |
| Sales reports equal the invoices | Sales Analysis, Target vs Actual | inspection/report/ | Inspection Sales Analysis | 80 | Matches = Yes | sales_reports_match_the_invoices | Code + screen |
| Cost and profit per job and invoice | costing.py | costing.py | Invoice and analysis columns | 80 | Profit and margin | job_cost_and_invoice_profit, working_hours_between | Partial: added 13 Dec; margin figures need business validation of the cost rates |

## Dashboard

| Business requirement | Implemented feature | Relevant code | System screen | Demo step (slide) | Expected result | Test evidence | Status |
|---|---|---|---|---|---|---|---|
| Role-based dashboard | Page inspection-dashboard | dashboard/, inspection/page/inspection_dashboard/ | /desk/inspection-dashboard | 14 | Sections by role | tests/test_dashboard.py (8 in working tree) | Partial: uncommitted work from another session |
## Gaps found and closed (13 December 2026, not yet committed)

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

E-mail delivery from the configured mailbox, QR scan from a phone, mobile check-in, Phases 6 and 7 screens with real records, printed PDF layout with signature images.