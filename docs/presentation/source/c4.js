// Phases 6, 7, 8, end-to-end, closing
module.exports = (S, N) => {
const P6 = 'Phase 6 · Quality I';
S('p6', P6, 'section', 'Phase 6 — Quality Management I', {
  purpose: 'Controlled documents, records, complaints, satisfaction, nonconformities and corrective actions.',
  problem: 'People worked from old copies, complaints had no follow-up, and problems repeated.',
  next: 'Audits and management review in Phase 7 read these records.',
}, N(
`دي أول مرحلة جودة: الورق المضبوط، والشكاوى، والإجراءات التصحيحية.`,
`مهم: سيرفر الاختبار مفيهوش ولا سجل في المرحلتين 6 و7. يعني الديمو هنا بيتعمل live، أو تعرض PDF السيناريوهات GS-All-Phases.pdf كدليل.`,
`مفيش.`, `-`, []));

S('p6docs', P6, 'flow', 'Controlled documents', {
  steps: [['Draft', 'Code given: e.g. QP-QA-001, 01/00'], ['Prepare → Review → Approve', 'Three different people'], ['Current', 'Copies issued; holders confirm receipt'], ['Change Request', 'QM or GM approves; new version 01/01 or 02/00'], ['Superseded / Obsolete', 'Copies withdrawn; archived 5 years']],
  points: ['Periodic review every 12 months by default, reminder 30 days ahead', 'Document Master List report shows versions, copies out and copies not yet received', 'Record Type register: 15 record kinds with custodian, retention and disposal'],
}, N(
`الوثيقة بتاخد كودها لوحدها، وبتتعتمد من تلاتة، وبتتوزع، ولما تتغير القديمة بتتسحب.`,
`quality_document.py: autoname = prefix + short code القسم + مسلسل. check_distinct_signers. ما ينفعش إصدار جديد من غير Document Change Request معتمد (make_new_version). retire بيسحب النسخ. review_reminders يومياً.`,
`في الديمو.`, `-`,
[['لو حد معاه نسخة ورق قديمة؟', 'النظام بيعلّمها مسحوبة وبيقول مين ماسكها، لكن سحب الورق نفسه مسؤولية إنسان.']]));

S('p6complaint', P6, 'flow', 'From complaint to verified corrective action', {
  steps: [['Complaint', 'Recorded; acknowledgement e-mailed'], ['Investigation', 'Someone not involved'], ['Nonconformity Report', 'If justified'], ['Corrective Action', 'Root cause, plan, follow-ups'], ['Verification', 'Not by the person responsible'], ['Response and close', 'Client satisfied, NCR closed']],
  points: ['The job’s inspectors are added as concerned parties and cannot investigate', 'An ineffective action opens a follow-on action; overdue actions are flagged daily', 'A satisfaction survey below 60 % alerts the Quality Manager and can become a complaint'],
}, N(
`ده المثال الكامل: شكوى، تحقيق من حد محايد، عدم مطابقة، إجراء، تحقق، وبعدين قفل.`,
`complaint.py: add_job_inspectors وcheck_investigator وclose (بيرفض لو NCR مفتوح). corrective_action.py check_verification: verified_by != responsible، ولازم follow up حالته Completed. لما الإجراء يبقى Effective، الـ NCR بيتقفل لوحده (on_update).`,
`في الديمو.`, `-`,
[['ليه المسؤول ما يتحققش من شغله؟', 'لأن التحقق من الفاعلية لازم يكون حكم محايد، وده متطلب جودة أساسي. لو هو اللي يحكم، أي إجراء هيبقى ناجح.'], ['الفرق بين NCR وCAPA؟', 'NCR بيوصف المشكلة وتصحيحها الفوري؛ CAPA بيعالج السبب الجذري عشان ما تتكررش.']]));

S('p6shot', P6, 'shot', 'Quality screens on the test site', {
  img: 'record_types', img2: 'complaint_new', crop: [224, 0, 1440, 500], crop2: [224, 0, 1440, 800], side: ['Record Type register: 15 kinds with retention periods (10 or 5 years)', 'New complaint form: customer, e-mail, certificate or job order', 'No documents or complaints exist yet on the test site'],
}, N(
`سجل السجلات متعبي جاهز. أما الوثائق والشكاوى فالسيرفر لسه فاضي وهنعملها live.`,
`RECORD_TYPES في install.py. مدير الجودة يعدلها، والـ migrate بيضيف الناقص بس وما يدوسش على التعديل.`,
`Quality › Record Type.`, `-`, []));

S('p6demo1', P6, 'demo', 'LIVE DEMO: a document through its life', {
  role: 'Technical Manager → Quality Manager (dina) → General Manager (mahmoud)', nav: 'Quality › Quality Document', pre: 'A department with a Short Code; choose two staff as copy holders', safety: 'CREATES test records',
  steps: [['Khaled: new Procedure “Demo – handling complaints” › Save › Prepare', 'Code QP-…-001, issue 01/00'], ['Dina: Review', 'Second signature'], ['Mahmoud: Approve', 'Current; next review date set'], ['Dina: Copies Issued, add two holders', 'Controlled copies listed'], ['Holder: Confirm Receipt', 'Date beside the name'], ['Dina: Document Master List', 'Version, copies out, not received']],
  result: 'An approved, distributed procedure with proof of receipt.', watch: 'Try Review and Approve with the same user: refused.',
}, N(
`هنعمل وثيقة تجريبية من الصفر ونمشيها لحد التوزيع.`,
`بعد الاعتماد تقدر تعمل Request a Change ثم Create New Version عشان توري 01/01 والقديمة Superseded. ما تختارش Document Type = Policy، لأن السياسة المعتمدة بتظهر popup لكل الموظفين.`,
`الجدول.`, `وثيقة Current في الماستر ليست.`,
[['الموظفين بيشوفوا المحتوى منين؟', 'من الوثيقة نفسها: حقل Content أو الملف المرفق.']]));

S('p6demo2', P6, 'demo', 'LIVE DEMO: complaint → NCR → corrective action', {
  role: 'Quality Manager (dina); Technical Manager (khaled) investigates and verifies', nav: 'Quality › Complaint', pre: 'Customer Al Noor, certificate CERT-2026-00001, a mailbox you control', safety: 'CREATES test records and sends e-mails',
  steps: [['Dina: new complaint on the certificate › Save › Acknowledge', 'CMP number; client e-mailed'], ['Investigator = Khaled; Justified; findings, response › Raise Nonconformity', 'NCR linked'], ['NCR › Create › Corrective Action; responsible = Rania', 'NCR “Action Raised”'], ['Root cause, plan, follow-up “Completed”', 'Pending Verification'], ['Verified By = Rania › Save', 'Refused'], ['Verified By = Khaled, Effective, evidence; then Send Response, Satisfied, Close', 'CAPA, NCR and complaint closed']],
  result: 'A complaint closed with evidence at every step.', watch: 'The refusal when the responsible person verifies.',
}, N(
`أهم ديمو في الجودة: نوري الرفض لما المسؤول يحاول يتحقق من إجرائه، وبعدين نكمله صح.`,
`مفتشين أمر الشغل (Yousef وAhmed) بيتضافوا أطراف، فما ينفعش حد منهم يحقق. الزراير: acknowledge وraise_nonconformity وsend_response وclose كلها whitelisted methods في complaint.py.`,
`الجدول. جربه مرة في البروفة قبل التسجيل، وافتكر إن السجلات هتفضل (قرارك إن بيانات الاختبار تتحفظ).`, `تلات مستندات مقفولة.`,
[['لو العميل مش راضي؟', 'الشكوى تفضل مفتوحة.']]));

S('p6rules', P6, 'rules', 'What Phase 6 refuses', {
  allow: ['Any employee may ask for a document change', 'The Quality Manager edits retention periods', 'Turn a poor survey into a complaint'],
  refuse: ['Same person preparing, reviewing and approving', 'Distributing a superseded or obsolete version', 'A concerned person investigating a complaint', 'Closing before the client is satisfied and the NCR is closed', 'The responsible person verifying their own action'],
  next: 'Next: auditing ourselves and protecting impartiality.',
}, N(`القواعد دي هي اللي المراجع بيدور عليها.`, `test_phase6.py: 9 اختبارات.`, `مفيش.`, `-`, []));

const P7 = 'Phase 7 · Quality II';
S('p7', P7, 'section', 'Phase 7 — Quality Management II', {
  purpose: 'Audit ourselves, review performance, manage risk and protect impartiality and confidentiality.',
  problem: 'Audits and reviews were assembled by hand, and relationships with clients were not controlled.',
  next: 'Declared relationships act directly on the scheduling of Phase 2.',
}, N(
`هنا الشركة بتراجع نفسها وبتحمي حيادها.`,
`DocTypes: Internal Audit Plan, Internal Audit, ISO Standard/Clause, Management Review, Risk, Impartiality Declaration, Inspector Conflict of Interest, Surprise Visit, Impartiality Committee Meeting, Policy Acknowledgement, Company Registration.`,
`مفيش.`, `-`, []));

S('p7audit', P7, 'two', 'Internal audit and management review', {
  left: ['Internal audit', ['Yearly plan by the Quality Manager, approved by the GM', 'Auditor and auditee are notified', '“Start Audit” builds the checklist from the chosen ISO/IEC 17020 clauses', 'Each nonconformity raises an NCR on submit', 'Nobody audits their own department or themselves']],
  right: ['Management review', ['Period starts after the previous review', '15 agenda inputs of clause 8.5.2 filled from system data', 'Decisions with owner and due date, followed after approval', 'Alert 30 days before 12 months run out']],
}, N(
`التدقيق بيطلع من الخطة، والملاحظة بتتحول لعدم مطابقة لوحدها. ومراجعة الإدارة أرقامها بتتجمع من النظام بدل ما حد يلمها يدوي.`,
`internal_audit.on_submit بيعمل NCR لكل Nonconformity. management_review.collect_data / gather: قرارات سابقة، تدقيق، إجراءات، شكاوى، استبيانات، حجم شغل، موارد، مخاطر، زيارات مفاجئة، حياد... (15 بند). البنود الوصفية بيكتبها المدير.`,
`في الديمو.`, `-`,
[['الـ 15 بند كلهم بأرقام؟', 'اللي ليه بيانات في النظام بيتملى، والمناقشة والقرارات بتتكتب بإيد.']]));

S('p7risk', P7, 'two', 'Risk register and impartiality', {
  left: ['Risk and opportunity', ['Likelihood × impact, 1–3: score 1–9', '1–2 Low · 3–4 Medium · 6–9 High', 'High needs owner, date and plan; cannot just be accepted', 'Quarterly indicator readings; Risk Matrix report']],
  right: ['Impartiality', ['Yearly declaration by each employee, prompted at login', 'Declared ties enter the Relationships Register', 'That inspector is hidden and refused for that client; alternatives suggested', 'Surprise visits, committee minutes, quality-policy acknowledgement, company registration expiry']],
}, N(
`لو مفتش قريب لحد عند العميل، النظام بيبعده عن شغله تلقائياً وبيقترح بديل.`,
`impartiality_declaration.on_submit بيعمل صفوف Inspector Conflict of Interest. has_conflict بيتنادى في inspector_query وفي validate_inspectors، وsuggest_replacements بيقترح لحد 3. login_prompts.js + extend_bootinfo بيظهروا السياسة والإقرار بعد الدخول.`,
`في الديمو.`, `-`,
[['لو المفتش ما أقرش بالعلاقة؟', 'النظام ما يعرفهاش. ممكن المدير يسجلها بنفسه في Relationships Register.']]));

S('p7shot', P7, 'shot', 'Audit plan and relationships register', {
  img: 'audit_new', img2: 'coi_new', crop: [224, 0, 1440, 500], crop2: [224, 0, 1440, 500], side: ['Audit plan rows: department, process, date, auditor, auditee', 'Relationship: employee, client or subcontractor, reason, valid to', 'No audits, risks or declarations exist yet on the test site'],
}, N(`الشاشتين فاضيين دلوقتي وهنملاهم في الديمو.`, `ISO 17020 clauses متسجلة جاهزة من install.py (ISO_17020_CLAUSES).`, `مفيش.`, `-`, []));

S('p7demo1', P7, 'demo', 'LIVE DEMO: impartiality keeps an inspector off a client', {
  role: 'Quality Manager (dina), then Technical Manager', nav: 'Audit, Risk and Impartiality › Relationships Register', pre: 'Do this after demos A–C; use Gulf Coast Steel Works and Yousef', safety: 'CREATES a test record',
  steps: [['Dina: Relationships Register › New: Yousef × Gulf Coast, reason “family”', 'COI number'], ['Khaled: new Job Order; request IR-2026-00005, equipment CEQ-00007 (do not save)', 'Customer Gulf Coast filled'], ['Open the Inspector list in the row', 'Yousef is not listed'], ['Close the form without saving', 'Nothing created'], ['Dina: set “Valid To” = today on the record', 'Conflict ends; history kept']],
  result: 'Impartiality is enforced by the system, not by memory.', watch: 'The same list before and after the relationship.',
}, N(
`هنسجل علاقة ونشوف السيستم بيعمل إيه في الجدولة.`,
`لو اتجاهلت القائمة وكتبت Yousef بالإيد ثم Submit، السيرفر يرفض ويقترح «Available instead: …». ده بيحتاج Save الأول فهيسيب Job Order مسودة، عشان كده مش في الخطوات. الطريقة التانية لتسجيل العلاقة: المفتش نفسه يعمل Impartiality Declaration ويعمل Submit.`,
`الجدول. ما تمسحش السجل؛ قفله بـ Valid To.`, `Yousef يختفي من القائمة.`,
[['العلاقة لها مدة؟', 'أيوه Valid To. فاضي يعني مستمرة.']]));

S('p7demo2', P7, 'demo', 'LIVE DEMO: audit finding to nonconformity', {
  role: 'Quality Manager (dina) → General Manager (mahmoud)', nav: 'Audit, Risk and Impartiality › Internal Audit Plan', pre: 'A department; auditor = Rania, auditee = Khaled; no plan for 2026 yet', safety: 'CREATES test records',
  steps: [['Dina: plan 2026, one row, clauses 7.1 and 7.4 › Save › Prepare', 'IAP-2026'], ['Mahmoud: Approve', 'Auditor and auditee notified'], ['Dina: Start Audit, pick the row', 'Checklist of the two clauses'], ['One Conforming, one Nonconformity, conclusion › Submit', 'NCR created; row Done'], ['New Management Review › Save', '15 inputs with figures'], ['New Risk: likelihood 3, impact 2, owner, date, plan', 'Score 6 High; red on Risk Matrix']],
  result: 'Audit, NCR, review and risk connected in five minutes.', watch: 'Figures in the review come from what we did today.',
}, N(
`لو عملت ديمو الشكوى قبلها، أرقام مراجعة الإدارة هتبين الشكوى والإجراء.`,
`رفض سهل توريه: خلي auditor = auditee وهتطلع The auditor cannot audit themselves. التواريخ لازم جوه سنة الخطة (2026). موظفين الاختبار مالهمش Department، فقاعدة «ما يدققش قسمه» مش هتظهر إلا لو حطيت قسم للموظف.`,
`الجدول.`, `NCR تلقائي ومصفوفة المخاطر.`,
[['مين المدقق الداخلي؟', 'دور Internal Auditor؛ مفيش مستخدم اختبار بالدور ده، فدينا بتسجل وRania هي المسماة مدققة.']]));

S('p7rules', P7, 'rules', 'What Phase 7 refuses', {
  allow: ['Intervals and notice days are configurable', 'Register relationships with clients and subcontractors'],
  refuse: ['Auditing your own department or yourself', 'Submitting an audit without a result per row and a conclusion', 'Approving a review with no decisions', 'A High risk without owner, date and plan', 'Two declarations a year, or declaring for someone else', 'An inspector visiting themselves'],
  next: 'Next: planning the work and measuring it.',
}, N(`مرحلة الحياد هي اللي بتميز جهة التفتيش.`, `test_phase7.py: 8 اختبارات. HR Manager ومدير الجودة بس يقدروا يعملوا إقرار لموظف.`, `مفيش.`, `-`, []));

const P8 = 'Phase 8 · Plans and performance';
S('p8', P8, 'section', 'Phase 8 — Plans, Performance and Sales Reports', {
  purpose: 'Know where we stand against the plan and close the financial cycle.',
  problem: 'The annual plan was disconnected from daily work and sales figures were collected by hand.',
  next: 'This is the last built phase; Phase 9 is on hold.',
}, N(`آخر مرحلة: الخطة، واليومية، ومقارنة المخطط بالمنفذ، والمبيعات والربح.`, `DocTypes: Operational Plan وDaily Activity. تقارير: Plan Performance, Sales Target vs Actual, Inspection Sales Analysis.`, `مفيش.`, `-`, []));

S('p8flow', P8, 'flow', 'How a day’s work reaches the annual plan', {
  steps: [['Annual plan', 'Objectives, activities, targets; GM approves'], ['Break Down', 'Quarters → months → halves or weeks'], ['Daily Activity', 'Quantities against the current plan'], ['Manager approves', 'Own manager or GM only'], ['Roll-up', 'Added to every level up to the year']],
  points: ['Each activity is measured one of three ways: approved daily activities, invoiced amount, or certificates issued', 'The last two are read from the system; nobody types them', 'Cancelling an approved day removes its quantities again'],
}, N(
`المفتش بيسجل زياراته، مديره يعتمد، والرقم يطلع في الأسبوع والشهر والربع والسنة.`,
`operational_plan.py: break_down بيقسم المستهدف ويمنع التكرار؛ achieved وrefresh_plan وrefresh_all (يومياً). daily_activity.py on_submit بينادي refresh_plans. approver_of = Reports To أو General Manager.`,
`في الديمو.`, `-`,
[['لازم أقسم لأسابيع؟', 'لأ، التقسيم اختياري حسب المستوى اللي عايز تتابعه.']]));

S('p8cost', P8, 'two', 'Sales, cost and profit', {
  left: ['Sales reports', ['Sales Target vs Actual: plan targets against net submitted invoices', 'Inspection Sales Analysis: by service, customer or month', 'The total is checked against the invoices themselves', 'Accounting and payroll stay standard ERPNext / HRMS']],
  right: ['Cost, with nothing typed by the inspector', ['Job hours (Start → Complete; else planned) × category hourly cost, per team member', '+ travel cost per site, + equipment cost per service', 'Stored on the invoice at submit; later rate changes do not rewrite it', 'Profit = net invoice − this direct cost (not overheads)']],
}, N(
`الربح هنا هو صافي الفاتورة ناقص تكلفة الفحص المباشرة. مش صافي ربح الشركة.`,
`costing.py: job_hours لو الوقت المسجل أكتر من 3 أضعاف المخطط بياخد المخطط. job_cost = ساعات × مجموع Hourly Cost لفئات الفريق + travel_cost للعنوان. set_invoice_cost على submit. Hourly Cost permlevel 1 (الحسابات والمدير العام). الأسعار في بيانات الاختبار: Junior 55, Senior 85, Manager 120؛ ينبع 450 وباقي المواقع 250؛ ونش 180 وفوركليفت 60.`,
`في الديمو.`, `-`,
[['ليه التكلفة دي تقديرية؟', 'لأنها من سعر ساعة وتكلفة ثابتة، مش من المرتبات والمصاريف الفعلية. ده قرار متاخد.']]));

S('p8shot1', P8, 'shot', 'Annual plan and performance', {
  img: 'plan', img2: 'plan_perf', crop: [224, 0, 1440, 800], crop2: [224, 40, 1440, 800], side: ['Annual 2026: visits, crane sales, all sales, certificates, training', 'Break Down, Refresh Progress and Plan Performance buttons', 'Report: target, achieved, progress and deviation per level'],
}, N(`دي خطة 2026 التجريبية وتقرير الأداء.`, `OP-2026-004 معتمدة. النسب صغيرة لأن البيانات أيام قليلة.`, `Plans and Performance › Operational Plan › OP-2026-004.`, `-`, []));

S('p8shot2', P8, 'shot', 'Inspection Sales Analysis', {
  img: 'sales_analysis', crop: [224, 0, 1440, 640], wide: true, side: ['Net sales SAR 6,500 · matches the invoices: Yes · profit 5,199.98 · margin 80 %', 'Ordered by profit: crane inspection, then forklift', 'Open to the General Manager and Accounts'],
}, N(
`المبيعات 6500 ومتطابقة مع الفواتير، والربح حوالي 5200.`,
`التقرير ref_doctype = Sales Invoice، فالمدير العام اتاخد صلاحية قراءة وتقرير وطباعة وتصدير على فاتورة المبيعات (من غير إنشاء أو تعديل).`,
`افتحه بـ mahmoud.saleh (المدير العام).`, `-`, []));

S('p8demo', P8, 'demo', 'LIVE DEMO: activity, plan and sales', {
  role: 'Inspector (yousef) → Technical Manager → General Manager → Accounts', nav: 'Plans and Performance section', pre: 'Plan OP-2026-004; yousef has no entry for the chosen date', safety: 'CREATES a daily activity (optional)',
  steps: [['GM: open OP-2026-004', 'Targets and progress'], ['Yousef: Daily Activity, current week plan, V01 quantity 1 › Send for Approval', 'Approver = Khaled'], ['Khaled: Approve', 'Week, month, quarter, year move'], ['GM: Plan Performance', 'Updated achieved and deviation'], ['GM: Sales Target vs Actual', 'Invoiced amount includes demo C'], ['Accounts: Inspection Sales Analysis, Order By Profit', 'Matches invoices: Yes']],
  result: 'One day’s entry and one invoice move the management figures.', watch: 'Nobody can approve their own day.',
}, N(
`هنسجل نشاط ونعتمده ونشوف الأرقام بتتحرك، وبعدين الفاتورة بتاعة الديمو تظهر في المبيعات.`,
`لو Yousef سجل النهارده خلاص (DA-2026-12-13-0017 معتمد) اختار تاريخ تاني سابق لسه ما اتسجلش وتغطيه خطة الأسبوع. Karim مالوش Reports To، فيومه بيروح للمدير العام.`,
`الجدول.`, `Achieved يزيد 1 في كل المستويات.`,
[['لو اليوم اتلغى؟', 'الأرقام ترجع.']]));

S('p8rules', P8, 'rules', 'Phase 8 rules', {
  allow: ['Write the reason for deviation after approval', 'Log unplanned work with a description', 'Keep past invoice profit when rates change'],
  refuse: ['A sub-plan without an approved parent one level up', 'Activities the parent does not have, or zero targets', 'Logging a future day, or someone else’s day', 'Approving your own day, or another team’s'],
  next: 'Next: the whole story in one picture.',
}, N(`كده خلصنا المراحل.`, `test_phase8.py: 6 اختبارات منهم اتنين للتكلفة.`, `مفيش.`, `-`, []));

// ---------------------------------------------------------------- wrap-up
const E = 'End to end';
S('dash', E, 'shot', 'Dashboard by role', {
  img: 'dashboard', crop: [224, 0, 1440, 900], side: ['Request pipeline with clickable stages', 'My work and company overview for the chosen period', 'Sections follow the user’s role', 'Newest addition: page inspection-dashboard (not yet committed to Git)'],
}, N(
`الداشبورد بيجمع الصورة: الطلبات في كل مرحلة، والمستني اعتمادي، والشهادات والإيرادات.`,
`page/inspection_dashboard + dashboard/__init__.py get_dashboard(period). كل مستخدم بيشوف أقسام دوره. الشغل ده موجود في الـ working tree ولسه ما اتعملوش commit وقت التحضير.`,
`Inspection › Dashboard بالمدير العام، ودوس على مرحلة في الـ pipeline.`, `تفتح القائمة المفلترة.`, []));

S('e2e', E, 'flow', 'One customer request, end to end', {
  steps: [['1 Setup', 'Type, standard, checklist, authorization, instrument'], ['2 Request', 'Portal or phone'], ['3 Scope', 'Technical Manager'], ['4 Quote', 'Sales'], ['5 LPO + Order', 'Client accepts'], ['6 Schedule', 'Eight checks'], ['7 Inspect', 'Mobile checklist'], ['8 Review + Approve', 'Two more people'], ['9 Certificate', 'CERT or RPT, e-mail'], ['10 Verify + Portal', 'QR, client access'], ['11 Invoice', 'Cost and profit'], ['12 History', 'Equipment updated']],
  points: ['This is the core operational cycle: it is what earns revenue'],
}, N(
`نلم الحكاية: من الإعداد لحد تاريخ المعدة، اتناشر خطوة، وأغلبها السيستم بيعملها لوحده.`,
`لو عايز تقولها في دقيقة: المعدة هي المحور؛ الطلب بيشاور عليها، أمر الشغل بيتحقق من الناس والأجهزة، السجل بيحسب النتيجة، الاعتماد بيطلع الشهادة، والشهادة بتحدث المعدة.`,
`ارجع لـ CEQ-00003 وورّي تاريخه.`, `-`,
[['أكتر خطوة يدوية فين؟', 'ملء قائمة الفحص نفسها. الباقي اختيارات واعتمادات.']]));

S('e2esupport', E, 'table', 'Supporting management processes', {
  cols: ['Process', 'How it touches the core cycle'], w: [4, 8.3],
  rows: [['Equipment and calibration (P4)', 'Blocks an invalid instrument at scheduling'], ['Competence and authorization (P5)', 'Decides who appears in the inspector list'], ['Documents and checklists (P1, P6)', 'Fix what is checked and keep the evidence'], ['Complaints and CAPA (P6)', 'Start from a certificate or job order and correct the cause'], ['Audit, review, risk (P7)', 'Test whether the cycle is followed'], ['Impartiality (P7)', 'Removes conflicted inspectors from a client'], ['Plans and reporting (P8)', 'Count certificates, invoices and daily activity']],
}, N(
`دي مش خطوات في دورة الطلب، دي الحراس والمرايات حواليها.`,
`فرّق للعميل بين الدورة التشغيلية (بتجيب فلوس) والعمليات الداعمة (بتحمي الاعتماد).`,
`مفيش.`, `-`, []));

const C = 'Status and open items';
S('evidence', C, 'stats', 'Implementation evidence', {
  stats: [['9 of 10', 'phases built (0–8), plus 2b'], ['157', 'automated tests, all passing (147 integration, 10 unit)'], ['99', 'DocTypes, 44 of them child tables'], ['13', 'reports, 3 pages, 3 print formats, 14 workflows']],
  foot: 'Counted and run on 13 December 2026, after the gap fixes.',
}, N(
`دي الأرقام من الكود نفسه النهارده.`,
`الـ 157 اتشغلوا كلهم ونجحوا يوم 13 ديسمبر بعد إصلاح الفجوات (147 تكامل و10 unit). الأرقام الأقدم في الورق (138 و140) كانت قبل إضافة اختبارات بعدها. التعديلات الأخيرة لسه من غير commit، فلو الكود اتغير شغّل الاختبارات تاني قبل ما تقول الرقم.`,
`مفيش.`, `-`,
[['الاختبارات بتعمل إيه؟', 'كل اختبار بيعمل سيناريو ويتأكد من النتيجة أو الرفض، وبعدين يرجّع قاعدة البيانات (rollback).']]));

S('gaps', C, 'table', 'Gaps found while preparing: now closed', {
  cols: ['Finding', 'What was done'], w: [5.6, 6.7],
  rows: [['Lead inspector name was empty on job orders', 'Filled on save; existing job orders updated'], ['General Manager could not run Inspection Sales Analysis', 'Read and report access to Sales Invoice'], ['Inspection method was not filled automatically', 'Filled from the checklist of the equipment type'], ['Required instrument category was not enforced', 'Job order refused without it'], ['No Holiday List on the test site', 'Fri / Sat list set; public holidays still to add'], ['Inspectors could open others’ jobs and records', 'Inspectors see only the jobs they are on'], ['Inspector Performance omitted the “To” day', 'The whole day is now included'], ['Managers saw partial or refused inspector reports', 'All inspectors are listed for the managers'], ['A supervisor link showed the wrong name', 'The correct name is shown']],
}, N(
`دي ملاحظات طلعت وإحنا بنراجع، واتقفلت كلها يوم 13 ديسمبر وليها اختبارات.`,
`أماكنها: (1) set_lead_inspector وpatch lead_inspector_name. (2) make_phase8_records. (3) template_method. (4) validate_required_equipment. (5) Inspection Settings.holiday_list (إعداد بيانات، لازم يتعمل تاني على الإنتاج). (6) permission_query_conditions وhas_permission. (7) inspector_performance.py. (8) عمود الموظف Data وصلاحيات قراءة للمديرين. (9) public/js/employee_link.js. التعديلات لسه من غير commit.`,
`مفيش.`, `-`,
[['اتجربت؟', 'أيوه باختبارات آلية وعلى سيرفر الاختبار. التجربة النهائية بتاعتكم في اختبار القبول.']]));

S('open', C, 'table', 'Open items and limitations', {
  cols: ['Item', 'Status'], w: [4.2, 8.1],
  rows: [['Phase 9 (advanced goals)', 'On hold, not built; each item needs its own study and approval'], ['Outgoing e-mail', 'A personal Gmail account on the test site; move to a company mailbox'], ['Source code', '6 local commits not pushed to GitHub; dashboard changes and gap fixes not yet committed'], ['Production set-up', 'E-mail account, Inspection Settings, holiday list with public holidays, company VAT and CR numbers, users, signatures, master data'], ['ZATCA / ETA e-invoicing', 'Excluded by decision. A ksa_compliance app is installed on the test site: confirm it is intended'], ['Data migration from the old system', 'Dropped by decision'], ['Inspection profit', 'Built and tested: direct cost only, no salaries or overheads'], ['Checklist grading (A–D or Pass/Fail)', 'Both are supported; final choice still open']],
}, N(
`دي الحاجات المفتوحة والحدود بوضوح.`,
`git: main متقدم 6 commits عن origin/main، وفيه تعديلات الداشبورد وإصلاحات الفجوات ومجلد docs/ai_context مش متعمل لهم commit (وقت التحضير 13 ديسمبر). شركة الاختبار من غير tax_id. تكلفة الفحص كانت «unresolved» واتقررت يوم 13 ديسمبر واتنفذت في costing.py.`,
`قبل العرض: git status وراجع إن السطر ده لسه صحيح.`, `-`,
[['ZATCA هنعملها إمتى؟', 'مش ضمن النطاق الحالي؛ تتدرس كتطبيق منفصل لو طلبتوها.']]));

S('p9', C, 'cards', 'Phase 9: on hold, not implemented', {
  lead: 'Listed for completeness only. Each item needs study, specification and approval.',
  cards: [['Field', 'Offline mobile app with photo annotation; maps and nearest inspector'], ['Trust', 'Certified e-signature; certificate tamper-proofing study'], ['Intelligence and integration', 'Risk and maintenance prediction; external systems; user-designed reports']],
  foot: 'Nothing on this slide is part of the current delivery.',
}, N(
`المرحلة 9 متأجلة. بنذكرها بس عشان الصورة تكون كاملة.`,
`المصدر: BR-P9-Advanced.md. ما تتكلمش عنها كأنها وعد.`,
`مفيش.`, `-`,
[['ينفع نضيف بند منها دلوقتي؟', 'ندرسه لوحده بعد ما نتأكد إن الحالي مطابق ونقفله.']]));

S('end', C, 'title', 'Thank you', {
  sub: 'Questions and discussion',
  meta: ['Next step: acceptance testing with the client test guide (docs/client_testing)', 'Then production set-up'],
}, N(
`شكراً. الخطوة الجاية إنكم تجربوا بنفسكم بدليل اختبار القبول، ونسجل الملاحظات.`,
`دليل الاختبار: docs/client_testing/Client-Test-Guide-Phases-0-8.pdf.`,
`مفيش.`, `-`,
[['ندخل الإنتاج إمتى؟', 'بعد الاختبار وقفل الملاحظات وإعداد سيرفر الإنتاج.']]));
};
