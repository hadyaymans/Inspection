// Introduction, Phase 0, Phase 1
module.exports = (S, N) => {
S('title', 'Introduction', 'title', 'Inspection Management System', {
  sub: 'System walkthrough, technical learning and live demonstration',
  meta: ['Custom app "inspection" on Frappe v16, ERPNext v16 and Frappe HR', 'Scope: Phases 0 to 8 (including 2b) · Phase 9 is on hold', 'Verified against the code and the test site on 13 December 2026'],
}, N(
`أهلاً بحضراتكم. هنعرض النهارده نظام إدارة الفحص اللي اتبنى على ERPNext، من أول طلب العميل لحد الشهادة والفاتورة، ومعاه الجودة والكفاءة والخطط. هنشرح كل جزء وبعدين نجربه قدامكم على السيستم.`,
`النظام Custom App اسمه inspection فوق Frappe Framework. معنى كده إننا ما عدلناش في كود ERPNext نفسه؛ كل شغلنا في app منفصل في apps/inspection. ده بيخلي التحديثات آمنة وبيخلي الكود يتنقل لأي سيرفر.`,
`مفيش ديمو في السلايد ده. افتح قبل التسجيل المتصفحات لكل دور (راجع سلايد خطة التسجيل).`,
`العميل يفهم إن العرض عملي على السيستم، مش كلام بس.`,
[['هو ده ERPNext ولا سيستم تاني؟', 'ERPNext وFrappe HR زي ما هم، ومعاهم App مخصوص للفحص فيه الشاشات والقواعد بتاعتنا.']]));

S('agenda', 'Introduction', 'table', 'What we will cover', {
  cols: ['Part', 'Subject', 'What you will see'], w: [1.3, 4.6, 6.4],
  rows: [['A', 'Overview and architecture', 'Business areas, lifecycle, how the app is built'], ['0 – 1', 'Foundations and master data', 'Sign-off workflow, printing, checklists, authorizations'], ['2 – 2b', 'Request to certificate', 'One live job from re-inspection request to invoice'], ['3', 'Client portal', 'Certificates, reports, requests, public verification'], ['4 – 5', 'Equipment, purchasing, people', 'Calibration, approved suppliers, qualification'], ['6 – 7', 'Quality management', 'Documents, complaints, audits, risk, impartiality'], ['8', 'Plans and performance', 'Plan breakdown, daily activity, sales and profit'], ['End', 'Full picture and open items', 'End-to-end story, limitations, what is next']],
}, N(
`هنمشي بالترتيب ده. أول نص ساعة على قلب الشغل، وهو من الطلب للشهادة، وبعدين الإدارات اللي بتسند الشغل ده.`,
`ترتيب المراحل هو ترتيب الاعتماد: كل مرحلة بتستخدم اللي قبلها. مثلاً الجدولة (مرحلة 2) بتعتمد على تصاريح المفتشين (مرحلة 1 و5) وعلى معايرة الأجهزة (مرحلة 4).`,
`مفيش.`, `-`,
[['فين المرحلة 9؟', 'متأجلة بقرار وما اتبنتش. هنذكرها في الآخر بس.']]));

S('overview', 'Introduction', 'cards', 'What the system does', {
  lead: 'One system for an ISO/IEC 17020 inspection body, from the client’s call to the certificate, with the evidence an auditor asks for.',
  cards: [['The problem', 'Requests get lost between sales and technical; certificates are late; inspectors are double-booked; instruments are used out of calibration; signatures are on paper.'], ['Who uses it', 'Sales, Technical Manager, inspectors, reviewer and approver, Quality, HR, Purchasing, Accounts, General Manager, and the client on a portal.'], ['Why a dedicated solution', 'ERPNext covers selling, buying, accounts and HR. It has no checklists, certificates, inspector authorization, impartiality or corrective actions. The app adds them.']],
}, N(
`المشكلة اللي بنحلها إن الشغل كان متفرق: طلب في تليفون، وشهادة في Word، وتوقيعات على ورق. دلوقتي كل حاجة في مكان واحد ومترابطة، وأي مراجع أيزو يقدر يشوف مين عمل إيه وإمتى.`,
`ISO/IEC 17020:2012 هو معيار جهات التفتيش (inspection bodies). أهم حاجة فيه: الحياد، كفاءة المفتشين، سلامة الأجهزة، التحكم في الوثائق، والشكاوى. كل واحدة من دول ليها شاشة وقاعدة في النظام.`,
`مفيش.`, `-`,
[['هل النظام بيضمن إننا ناخد الاعتماد؟', 'لأ. النظام بيساعد ويحتفظ بالأدلة، لكن الاعتماد بيعتمد على تطبيق الشغل نفسه وجهة الاعتماد.']]));

S('business', 'Introduction', 'grid', 'Business architecture', {
  lead: 'Six operational areas share the same records',
  items: [['Inspection operations', 'Request, scope, schedule, checklist, review, certificate', 'Phases 2, 2b'], ['Customers and equipment', 'Customers, projects, sites, client equipment, portal', 'Phases 1, 3'], ['Technical management', 'Methods, standards, checklists, instruments, suppliers, capability', 'Phases 1, 4'], ['People and competence', 'Hiring, training, qualification, authorization', 'Phases 1, 5'], ['Quality management', 'Documents, complaints, CAPA, audits, risk, impartiality', 'Phases 6, 7'], ['Management and reporting', 'Plans, daily activity, sales, profit, dashboard', 'Phase 8']],
}, N(
`دي الصورة الكبيرة: ست مناطق شغل، وكلهم بيقروا ويكتبوا في نفس قاعدة البيانات. عشان كده تصريح المفتش اللي الموارد البشرية بتتابعه هو نفسه اللي بيمنع جدولته.`,
`المهم تقدر تشرح الربط: Client Equipment بتتقري من الطلب والبوابة والشهادة. Inspector Authorization بتتقري من الجدولة. Asset (الجهاز) بيتقري من أمر الشغل. ده اللي بيفرق النظام عن ملفات Excel.`,
`مفيش.`, `-`, []));

S('lifecycle', 'Introduction', 'lifecycle', 'The complete lifecycle', {
  main: ['Request', 'Technical scope', 'Quotation', 'LPO and Sales Order', 'Schedule', 'Inspect', 'Review and approve', 'Certificate or report', 'Invoice'],
  support: [['Competence (P5)', 'gates scheduling'], ['Equipment and calibration (P4)', 'gates scheduling'], ['Impartiality and conflicts (P7)', 'gates scheduling'], ['Documents and checklists (P1, P6)', 'drive the inspection'], ['Complaints and CAPA (P6)', 'follow the certificate'], ['Plans and sales reports (P8)', 'measure invoices and activity']],
}, N(
`الخط اللي فوق هو دورة الفلوس: من الطلب للفاتورة. واللي تحت هو اللي بيحمي الدورة دي: كفاءة، وأجهزة، وحياد، ووثائق، وشكاوى، وخطط.`,
`ركز على كلمة gates: يعني بتمنع. الجدولة هي نقطة التفتيش الأساسية: InspectionWorkOrder.before_submit بيتأكد من الأقدمية الزمنية، وحالة الموظف، والأجازة، والتعارض، والتصريح، والنوع C، والحجز المزدوج، وحالة الأجهزة.`,
`مفيش. ارجع للسلايد ده في الآخر وإنت بتلخص.`, `-`,
[['إيه اللي يحصل لو شرط من دول ما اتحققش؟', 'أمر الشغل ما يتعملش أصلاً، ورسالة بتقول السبب. مفيش تحذير بيتعدى.']]));

S('tech', 'Introduction', 'layers', 'Technology and application architecture', {
  layers: [['Users', 'Desk (staff) · Inspector Today and My Approvals pages · /client portal · /verify-certificate (public)'], ['Custom app: inspection', '99 DocTypes (44 child tables) · Python controllers and JavaScript · 14 workflows · 13 reports · 3 pages · 3 print formats · daily and hourly jobs'], ['Extensions of standard DocTypes', 'Custom fields in inspection/custom/*.json · hooks in doctype_triggers/'], ['ERPNext and Frappe HR', 'Customer, Quotation, Sales Order, Sales Invoice, Asset, Supplier, Material Request, Purchase Order · Employee, Training, Leave, Appraisal'], ['Frappe Framework', 'Users and roles · permissions · workflow engine · scheduler · print · e-mail · MariaDB and Redis']],
}, N(
`النظام طبقات. تحت خالص Frappe وهو الإطار، وفوقه ERPNext وHR، وفوقهم التطبيق بتاعنا. ما غيرناش سطر في كود ERPNext.`,
`أربع طرق ضفنا بيها: (1) DocTypes جديدة في inspection/inspection/doctype. (2) Custom Fields على شاشات ERPNext في inspection/custom، وبتتزامن مع migrate. (3) Hooks في hooks.py تحت doc_events بتنادي كود في doctype_triggers. (4) install.py بيعمل الأدوار والـ workflows بعد كل migrate من غير ما يدوس على تعديلات المستخدم.`,
`لو حبيت توري الكود للمهندسين: افتح apps/inspection/inspection/hooks.py.`, `-`,
[['لو ERPNext اتحدث، الشغل يضيع؟', 'لأ، لأن كله في app منفصل. لكن لازم نختبر بعد أي تحديث كبير، وعندنا اختبارات آلية لده.'], ['إيه عدد الـ DocTypes ده؟ كتير', 'منهم 44 child table (جداول جوه شاشات). الشاشات المستقلة حوالي 55.']]));

S('primer', 'Introduction', 'table', 'Five terms used in this presentation', {
  cols: ['Term', 'Plain meaning', 'Example in this system'], w: [2.2, 4.6, 5.5],
  rows: [['DocType', 'A kind of record: its fields, screen and database table', 'Inspection Request, Client Equipment'], ['Controller', 'Python code of a DocType that runs on save or submit', 'inspection_work_order.py refuses an unauthorized inspector'], ['Hook', 'Our code attached to a standard document, without editing it', 'Sales Order submit marks the request Ordered'], ['Workflow', 'States, allowed actions and who may take them', 'Draft → Inspected → Reviewed → Approved'], ['Scheduled job', 'Code the server runs daily or hourly by itself', 'Expire certificates; flag late reports']],
}, N(
`قبل ما نبدأ، خمس كلمات هتتكرر. DocType يعني نوع مستند. Controller هو العقل بتاعه. Hook طريقة نربط بيها كودنا بشاشة من ERPNext. Workflow خطوات الاعتماد. وScheduled job شغل السيستم بيعمله لوحده.`,
`Controller: كلاس Python بيورث Document. أشهر الأحداث: validate (كل حفظ)، before_submit (قبل الاعتماد)، on_submit (بعده)، on_cancel. Submit معناها المستند اتقفل (docstatus=1) وما يتعدلش؛ التصحيح بـ Cancel ثم Amend. Whitelisted method يعني دالة ينفع المتصفح يناديها (@frappe.whitelist).`,
`مفيش.`, `-`,
[['ليه Hook ومش تعديل في ERPNext؟', 'عشان أي تحديث لـ ERPNext ما يمسحش شغلنا، وعشان منطقنا يبقى في مكان واحد نقدر نختبره.']]));

S('roles', 'Introduction', 'table', 'Roles and the demo users on the test site', {
  cols: ['Role', 'Does', 'Demo user (test data)'], w: [3, 5.6, 3.7],
  rows: [['Sales User', 'Requests, quotations, client acceptance', 'omar.haddad'], ['Technical Manager', 'Scope, scheduling, approval, calibration', 'khaled.mansour'], ['Senior Inspection Engineer', 'Writes checklists; reviews records', 'rania.fawzi'], ['Inspector', 'Site work from the phone', 'karim.adel, yousef.nabil'], ['Quality Manager', 'Documents, complaints, audits, risk', 'dina.farouk'], ['General Manager', 'Authorizations, plans, purchases', 'mahmoud.saleh'], ['Accounts / HR / Purchasing', 'Invoices; people; suppliers', 'hala.mostafa, salma.hussein, tamer.adel'], ['Inspection Client (portal)', 'Sees only their own data', 'procurement@alnoor-cement.example']],
  foot: 'Staff e-mail addresses end in @nds-inspection.example. These are test accounts, not real people’s mailboxes.',
}, N(
`كل واحد ليه دور، والدور بيحدد يشوف إيه ويعمل إيه. وأهم قاعدة: اللي فحص، واللي راجع، واللي اعتمد تلات أشخاص مختلفين.`,
`الأدوار بيعملها install.py (ROLES): General Manager, Technical Manager, Quality Manager, Senior Inspection Engineer, Inspector, Admin Officer, Internal Auditor, Inspection Client, Subcontractor. أدوار المبيعات والحسابات والمشتريات والـ HR جاية من ERPNext وHRMS. الصلاحيات في JSON كل DocType، والانتقالات في الـ Workflow.`,
`للدخول بأي user من غير باسورد: وإنت داخل Administrator افتح User ثم Impersonate. أو من التيرمنال: bench --site inspection.erpnext.cloud browse --user <email> (شغال لأن developer_mode مفتوح).`,
`كل متصفح/بروفايل فاتح بدور مختلف.`,
[['مين يقدر يضيف مستخدم أو يغير دور؟', 'System Manager.']]));

S('plan', 'Introduction', 'table', 'Recording plan and prerequisites', {
  cols: ['Before recording', 'Why'], w: [6.6, 5.7],
  rows: [['bench is running (web, workers, Redis)', 'E-mails and background jobs need the workers'], ['One browser profile per role, language English', 'No logging out on camera'], ['Inspection Settings: Minimum Scheduling Lead = 0 (restore to 1 after)', 'Inspector Today offers Start only for jobs dated today or earlier'], ['Holiday List in Inspection Settings (set on the test site)', 'Fridays and Saturdays only: add the public holidays'], ['Upload signature images for the reviewer and approver', 'Certificates print an empty signature column now'], ['Contact Email on the demo request = a mailbox you control', 'Approval sends a real e-mail'], ['Do not open: procedures “ssss”, customer “Tony Stark”, gs-* users', 'Old trial data, not for a client']],
  tag: 'PREPARATION',
}, N(
`السلايد ده ليك إنت مش للعميل. اعمله Hide لو هتعرض الملف نفسه.`,
`السبب في تغيير Lead: get_schedule_defaults بيقترح بكرة، وinspector_today.js بيدي الأزرار بس للشغل اللي تاريخه النهارده (is_today). والبديل لو مش عايز تغير الإعداد: سجّل فيديو الفحص يوم 15 ديسمبر أو بعده على أمر الشغل الموجود JO-2026-00004 (Karim).`,
`نفّذ الجدول قبل ما تدوس Record. أي تغيير في الإعدادات ارجّعه بعد التسجيل.`,
`ديمو من غير مفاجآت.`,
[['ليه الإيميل هيتبعت بجد؟', 'لأن Email Account «Inspection Certificates» شغال على Gmail شخصي. العناوين .example وهمية وهترجع bounce.']]));

// ---------------------------------------------------------------- Phase 0
S('p0', 'Phase 0 · Foundations', 'section', 'Phase 0 — Foundations', {
  purpose: 'The rules every screen follows: who does what, who signs, and how paper looks.',
  problem: 'Paper signatures are slow, it is hard to prove who approved and when, and work stops when a manager is away.',
  next: 'Gives Phase 1 its sign-off for procedures, checklists and authorizations.',
}, N(
`أول مرحلة هي الأساس: الأدوار، والترقيم، ودورة الاعتماد، والتوقيعات، والتفويض، والطباعة.`,
`القواعد دي اتعملت مرة واحدة بطريقة generic، وأي DocType فيه جدول Approval Signature وعليه Workflow بياخدها تلقائي.`,
`مفيش.`, `-`, []));

S('p0flow', 'Phase 0 · Foundations', 'flow', 'Draft → Preparation → Review → Approval', {
  steps: [['Draft', 'Author writes and edits'], ['Prepared', 'Author signs (first signature)'], ['Reviewed', 'A second person signs'], ['Approved', 'A third person signs; record is locked']],
  points: ['No step can be skipped', 'Signed content is locked; “Send Back” returns it to Draft and voids the signatures', 'After approval, a correction is a formal Amend or a new version', 'Each document type has its own actions, roles and state names'],
}, N(
`أي مستند مهم بيمشي في خطوات، وكل خطوة حد معين يقدر يعملها. لو حد حاول ينط خطوة السيستم بيرفض.`,
`الـ Workflow بيحدد الحالات والانتقالات، بس إحنا ضفنا طبقة حماية في approval_signature.py (دالة stamp على كل المستندات بـ hook "*"): بتمنع submit أو تغيير state من غير action، وبتقفل المحتوى بعد أول توقيع، وبتمسح أي صفوف توقيع جاية من المتصفح وتكتب الصف بنفسها.`,
`هنوريه في الديمو.`, `-`,
[['ممكن Administrator يعدل توقيع؟', 'من الشاشة لأ: صفوف التوقيع السيرفر بس اللي بيكتبها. أي حد معاه صلاحية على قاعدة البيانات نفسها ده موضوع أمن سيرفر مش تطبيق.']]));

S('p0impl', 'Phase 0 · Foundations', 'table', 'How it is implemented', {
  cols: ['Feature', 'Where', 'What it does'], w: [2.8, 4.4, 5.1],
  rows: [['Roles and numbering', 'install.py · autoname in each DocType', 'Creates roles; numbers cannot be typed'], ['Signatures', 'doctype/approval_signature/approval_signature.py', 'One server-written row per transition'], ['Signature image', 'User.signature_image · doctype_triggers/core/user/user.py', 'Removes white background and crops'], ['Delegation', 'doctype/approval_delegation/', 'Lends an approver role for set dates; signs “on behalf of”'], ['Bilingual print', 'print_format/ · templates/print/control_box.html', 'Form code, issue / revision, page number'], ['Audit trail', 'Frappe track changes (Activity on the form)', 'Who changed what and when']],
}, N(
`ده اللي ورا الكواليس. الجزء اللي كتبناه بنفسنا هو التوقيع والتفويض والطباعة، والباقي من إمكانيات Frappe.`,
`stamp(): (1) بيدور على Table field من نوع Approval Signature. (2) بيرجع الصفوف القديمة. (3) لو الحالة اتغيرت، _authorise بيلاقي Transition مسموح للـ role، ويمنع self approval، ولو الدور متفوض بيتأكد من المدة ونوع المستند. (4) بيكتب الاسم والوظيفة والوقت وصورة التوقيع. التفويض نفسه بيدي الـ role للنائب وبيشيله بعد المدة بـ scheduled job اسمه sync_all_delegations.`,
`مفيش.`, `-`,
[['التوقيع ده إلكتروني قانوني؟', 'ده توقيع داخلي (مين ومتى)، مش توقيع رقمي معتمد. القرار إنه كفاية حالياً.']]));

S('p0print', 'Phase 0 · Foundations', 'shot', 'Printed output: controlled, bilingual and signed', {
  img: 'cert_print', crop: [355, 100, 1085, 790], side: ['Control box: form code, issue / revision, date, page', 'Arabic and English on the same sheet', 'QR code for public verification', 'Signature table: step, name, designation, date and time', 'Signature images appear once each signer uploads one'],
}, N(
`ده شكل الورقة المطبوعة. فوق صندوق التحكم بالكود والإصدار، وتحت جدول التوقيعات بأسماء اللي فحص وراجع واعتمد.`,
`الـ Print Format اسمه Inspection Certificate وبيستخدم control_box.html. PDF بيتولد بـ Chromium (pdf_generator = chrome) عشان العربي. رقم الصفحة بيبان في الـ PDF مش في معاينة المتصفح.`,
`افتح CERT-2026-00001 ثم Print ثم PDF.`, `PDF عربي وإنجليزي بصندوق التحكم.`,
[['نقدر نغير شكل الشهادة؟', 'أيوه، ده Print Format ويتعدل من غير ما يأثر على البيانات.']]));

S('p0demo', 'Phase 0 · Foundations', 'demo', 'LIVE DEMO: signatures, locking and printing', {
  role: 'Technical Manager (khaled.mansour)', nav: 'Inspection › Behind the Scenes › Inspection Record › INR-2026-00001', pre: 'Existing approved record; nothing is created', safety: 'READ ONLY',
  steps: [['Open INR-2026-00001', 'Status Approved; fields are read only'], ['Open the Approvals table', 'Inspected, Reviewed, Approved: three different names with times'], ['Open the Actions menu', 'Only the actions this role may still take (Withdraw)'], ['Scroll to Activity', 'History of changes by user'], ['Behind the Scenes › Approval Delegation', 'Delegator, delegate, role, from and to dates'], ['Open CERT-2026-00001 › Print', 'Bilingual certificate with control box']],
  result: 'Approval is provable and the signed content cannot be edited.', watch: 'Three different signers. Do not press Withdraw.',
}, N(
`هنفتح سجل فحص معتمد ونشوف مين وقّع، وإن المستند مقفول، وإزاي بيتطبع.`,
`الحقول read only لأن docstatus = 1. زرار Withdraw هو Cancel للسجل، وبيخلي الشهادة Withdrawn (on_cancel في inspection_record.py). عشان كده ما تدوسش عليه.`,
`الخطوات اللي في الجدول. لو عايز توري رفض انتقال، استنى الديمو الرئيسي: بعد ما Rania تعمل Review مش هيظهر لها Approve.`,
`مفيش أي حفظ.`,
[['لو المدير الفني مسافر؟', 'المدير الفني نفسه بيعمل Approval Delegation لمدة محددة، والتوقيع يتكتب فيه نيابة عنه.'], ['النائب يقدر يعتمد شغل كتبه المفوِّض؟', 'لأ، ممنوع.']]));

S('p0rules', 'Phase 0 · Foundations', 'rules', 'What the system permits and refuses', {
  allow: ['Move one step at a time, by the role that owns the step', 'Send back to Draft to correct before approval', 'Lend an approver role for a fixed period', 'Show the delegator on the signature'],
  refuse: ['Approving before review, or changing state by plain save', 'Editing content after it has been signed', 'Approving your own document', 'Delegating administrative roles, or delegating from Administrator'],
  next: 'Next: the master data that a job picks from. Procedures and checklists use this same sign-off.',
}, N(
`خلاصة المرحلة: السيستم هو اللي بيحرس خط الاعتماد، مش الأشخاص.`,
`كل قاعدة ليها test في tests/test_phase0.py، مثلاً wrong_order_and_wrong_role_are_refused وsigned_content_is_locked.`,
`مفيش.`, `-`,
[['إزاي أثبت للمراجع إن القاعدة شغالة؟', 'بالديمو، وبالاختبارات الآلية، وبسجل الـ Activity على المستند.']]));

// ---------------------------------------------------------------- Phase 1
S('p1', 'Phase 1 · Master data', 'section', 'Phase 1 — Inspection Master Data', {
  purpose: 'Every list a job order picks from, so a new equipment type needs no programmer.',
  problem: 'Inspectors used different checklists, client equipment data was scattered, and it was unclear who may inspect what.',
  next: 'Phase 2 reads these records to build quotations, job orders and checklists.',
}, N(
`المرحلة دي هي قاموس الشغل: أنواع المعدات، الطرق، المعايير، قوائم الفحص، معدات العملاء، أجهزتنا، وتصاريح المفتشين.`,
`لو البيانات دي غلط، كل اللي بعدها غلط. عشان كده قوائم الفحص والإجراءات ليها اعتماد وإصدارات.`,
`مفيش.`, `-`, []));

S('p1chain', 'Phase 1 · Master data', 'flow', 'How the records relate', {
  steps: [['Equipment Type', 'Category, attributes, service item, certificate period'], ['Reference Standard', 'Acceptance criteria: min, max, unit'], ['Inspection Method', 'Standard, equipment types, instrument category'], ['Checklist Template', 'Items and limits; approved and versioned'], ['Client Equipment', 'Serial, site, history'], ['Inspector Authorization', 'Who may inspect which type, until when']],
  points: ['Picking client equipment brings its type; the type brings the service item and the current approved checklist', 'Measured items copy their limits from the standard into the template', 'The inspection method is filled from the checklist of the equipment type and can be changed'],
}, N(
`الفكرة إنك بتعرّف نوع المعدة مرة، وبعد كده النظام يعرف قائمة الفحص والحدود والخدمة المحاسبية لوحده.`,
`مهم جداً تبقى دقيق هنا: التلقائي فعلاً هو equipment_type من Client Equipment، وservice_item من Equipment Type، وقائمة الفحص المعتمدة الحالية (get_current_template)، وحدود القياس (fill_limits في القالب). وكمان طريقة الفحص (inspection_method) بتتملى من قالب قائمة الفحص المعتمد (template_method) ولو اخترت غيرها بإيدك بتفضل زي ما هي. والمعيار بييجي من خلال بنود القالب.`,
`في الديمو: اختار معدة في طلب وشوف النوع بيتملى.`, `-`,
[['يعني لازم أختار طريقة الفحص بإيدي؟', 'لأ، بتتملى من قالب الفحص بتاع نوع المعدة لو القالب فيه طريقة، وتقدر تغيرها.']]));

S('p1impl', 'Phase 1 · Master data', 'table', 'Main records and what controls them', {
  cols: ['DocType', 'Key fields', 'Rule in code'], w: [3.1, 4.3, 4.9],
  rows: [['Customer (standard)', 'Projects table (custom field)', 'Project code unique across customers'], ['Address (standard)', 'Type Site, projects', 'Only the customer’s active projects'], ['Client Equipment', 'customer, type, serial, next inspection', 'Serial unique per customer'], ['Inspection Checklist Template', 'items, version, is_current', 'Approved current version only; limits checked'], ['Inspector Competency', 'accreditation body, expiry, type', 'Basis of an authorization'], ['Inspector Authorization', 'scope rows, valid from / to', 'Cannot outlast the competency'], ['Asset (standard)', 'service and calibration status', 'Status computed from the expiry date']],
}, N(
`دول أهم الشاشات. لاحظ إن العميل والعنوان والأصل شاشات ERPNext الأصلية، وإحنا ضفنا عليها حقول.`,
`Custom fields في inspection/custom/customer.json وaddress.json وasset.json. الكود في doctype_triggers/selling/customer وcontacts/address وassets/asset. versioning.py مسؤول عن الإصدارات: set_version وmake_current وrequire_approved.`,
`مفيش.`, `-`,
[['ليه Asset مش DocType جديد للأجهزة؟', 'عشان نستفيد من دورة الأصول والمحاسبة في ERPNext وما نسجلش الجهاز مرتين.']]));

S('p1std', 'Phase 1 · Master data', 'shot', 'Standard and method: where limits come from', {
  img: 'standard', img2: 'method', crop: [224, 0, 1440, 700], crop2: [224, 0, 1440, 700], side: ['Reference Standard holds acceptance criteria (BS-7121: hook throat opening 0–5 %, wire rope 0–10 %)', 'Inspection Method VPL links the standard and the equipment types', '“Required test equipment” is enforced: no job order without an instrument of each listed category'],
}, N(
`المعيار المرجعي فيه حدود القبول. الونش لو فتحة الخطاف زادت عن 5% يبقى غير آمن، والرقم ده جاي من هنا.`,
`Reference Standard فيه child table اسمه Acceptance Criterion. Inspection Method فيه equipment_types وtest_equipment_categories. الحقل الأخير إلزامي: validate_required_equipment في أمر الشغل بيرفض الاعتماد لو مفيش جهاز من كل فئة مكتوبة في الطريقة (مثلاً VLT محتاجة Load Cell).`,
`Setup › Reference Standard › BS-7121، وبعدين Inspection Method › VPL.`, `يظهر جدول الحدود.`,
[['لو المعيار اتغير، الشهادات القديمة تتغير؟', 'لأ. الحدود اتنسخت في القالب ثم في سجل الفحص وقت إنشائه.']]));

S('p1tpl', 'Phase 1 · Master data', 'shot', 'Checklist template: approved and versioned', {
  img: 'template', crop: [224, 0, 1440, 900], side: ['Four result types: Pass/Fail/N/A, Measured Value, Condition A–D, Text', 'Mandatory and “requires photo” per item', 'Approved version is locked; “New Version” makes v2', 'A scheduled job keeps the version it was given'],
}, N(
`دي قائمة الفحص اللي المفتش هيشوفها على الموبايل. كل بند له نوع نتيجة، وممكن يكون إجباري أو محتاج صورة.`,
`أمر الشغل بيربط checklist_template لكل صف في set_templates أثناء الحفظ كمسودة، وبيتثبت مع الـ Submit. السجل بينسخ البنود من القالب (load_template)، فحتى لو صدر إصدار 2 بعدين، الشغل القديم فاضل على إصدار 1.`,
`Setup › Inspection Checklist Template › CL-EOT-v1. ورّي زرار New Version من غير ما تدوس.`, `القالب Approved وغير قابل للتعديل.`,
[['ليه مش بنعدل القالب على طول؟', 'عشان أي شهادة قديمة تفضل مربوطة بالبنود اللي اتفحصت بيها فعلاً.']]));

S('p1demo', 'Phase 1 · Master data', 'demo', 'LIVE DEMO: from equipment type to authorization', {
  role: 'Technical Manager (khaled.mansour)', nav: 'Inspection › Setup, then Customers and Equipment', pre: 'Existing records EOT, BS-7121, CL-EOT-v1, CEQ-00003', safety: 'READ ONLY',
  steps: [['Equipment Type › EOT', 'Attributes, service item SVC-CRANE-INSP, 12 months'], ['Reference Standard › BS-7121', 'Limits for the measured checks'], ['Checklist Template › CL-EOT-v1', 'Six checks, one needs a photo'], ['Client Equipment › CEQ-00003', 'EOT-02, serial DEM-2019-4472, last inspection, who worked on it'], ['Inspector Authorization › IAUTH-2026-00004', 'Scope, validity, two signatures'], ['People › Competency Matrix', 'A = authorized per inspector and type']],
  result: 'Selecting this crane in a request is enough to find its service, checklist and eligible inspectors.', watch: 'A new equipment type is data only, no code.',
}, N(
`هنمشي من نوع المعدة لحد المفتش المصرح له. ده نفس المسار اللي السيستم بيمشيه لوحده وقت الجدولة.`,
`تقارير Competency Matrix وQualified Inspectors بتعرض كل المفتشين للمدير الفني والمدير العام ومدير الجودة (عمود الموظف نص عادي، فصلاحيات الموظف من HRMS ما بتخفيش صفوف).`,
`الخطوات في الجدول. وريه جدول Who Worked On It في المعدة لأنه أساس قاعدة النوع C.`, `كل الشاشات بتفتح ببياناتها.`,
[['لو ضفنا نوع جديد زي وعاء ضغط؟', 'Equipment Type ثم Standard ثم Method ثم Procedure ثم Checklist Template باعتماده. كله من الشاشات.']]));

S('p1rules', 'Phase 1 · Master data', 'rules', 'Version control and master data rules', {
  allow: ['Add equipment types, attributes, standards and checklists from the screens', 'Make a new version of a procedure or checklist', 'Rename a code; linked records follow'],
  refuse: ['Using a procedure or checklist that is not approved', 'Duplicate check items, or a measured item without limits', 'An authorization that outlasts its competency', 'A second equipment with the same serial for one customer'],
  next: 'Next: the request-to-certificate cycle that consumes all of this.',
}, N(
`أهم نقطة هنا: أمر الشغل بيفضل على نسخة القائمة اللي بدأ بيها.`,
`الاختبارات: only_the_approved_current_version_is_used وtemplate_refuses_wrong_entries وauthorization_cannot_outlast_the_competency في test_phase1.py.`,
`مفيش.`, `-`,
[['مين يقدر يعدل البيانات الأساسية؟', 'المدير الفني ومدير الجودة ومدير النظام. المفتش قراءة بس.']]));
};
