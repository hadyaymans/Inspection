// Phase 2, Phase 2b and the main live scenario, Phase 3
module.exports = (S, N) => {
const P2 = 'Phase 2 · Request to certificate';
S('p2', P2, 'section', 'Phase 2 — Request to Certificate', {
  purpose: 'The core of the business: from the client’s call to the certificate and the invoice.',
  problem: 'Requests got lost between sales and technical, certificates were late, inspectors were double-booked and instruments could be out of calibration.',
  next: 'Phase 2b then puts the daily work of this cycle on three screens.',
}, N(
`دي أهم مرحلة: دي اللي بتجيب الفلوس. هنشرحها الأول، وبعدين ننفذها كلها live على طلب واحد.`,
`ثلاثة DocTypes أساسية: Inspection Request (الطلب)، Inspection Work Order (أمر الشغل، وظاهر للمستخدم باسم Job Order)، Inspection Record (قائمة الفحص المملوءة)، والنتيجة Inspection Certificate. ومعاهم Quotation وSales Order وSales Invoice من ERPNext.`,
`مفيش.`, `-`, []));

S('p2flow', P2, 'flow', 'The business cycle', {
  steps: [['Request', 'Sales'], ['Scope', 'Technical Manager'], ['Quotation', 'Sales'], ['LPO → Sales Order', 'Sales'], ['Job Order', 'Technical Manager'], ['Inspection Record', 'Inspector'], ['Review → Approve', 'Senior Eng. → Tech. Manager'], ['Certificate / Report', 'System + e-mail'], ['Invoice', 'Accounts']],
  points: ['Request statuses: Draft → Technical Review → Service Order → Quoted → Ordered → Scheduled → Certified → Invoiced', 'No job order without the client’s LPO; no invoice before every record is approved'],
}, N(
`تسع خطوات، وكل خطوة ليها صاحب. الطلب نفسه حالته بتتحرك لوحدها مع كل خطوة.`,
`في الطلب حقلين شكلهم متشابه: workflow_state (آخره Service Order لأن الـ workflow بيقف عنده) وstatus (بيكمل لحد Invoiced). عشان كده هتلاقي البادج فوق مكتوب Service Order والشريط واصل Invoiced. الـ hooks اللي بتحدث status: quotation.on_submit وsales_order.on_submit وsales_invoice.on_submit، وكمان on_submit لأمر الشغل وupdate_reported.`,
`مفيش.`, `-`,
[['ليه البادج مكتوب Service Order والطلب متفوتر؟', 'دي حالة دورة الاعتماد. مرحلة الشغل الفعلية في حقل Status وشريط Progress.']]));

S('p2people', P2, 'cards', 'Inspector, reviewer, approver: three different people', {
  lead: 'The separation is enforced on the server, not by convention.',
  cards: [['Inspector', 'Must be on the job order team. Fills the checklist, photos and findings, then “Send for Review”.'], ['Reviewer', 'Senior Inspection Engineer or Technical Manager. Cannot be the inspector.'], ['Approver', 'Technical Manager or General Manager. Cannot be the inspector or the reviewer.']],
  foot: 'inspection_record.py › check_signers()',
}, N(
`القاعدة دي من صميم الأيزو: محدش يعتمد شغل نفسه. حتى المدير الفني لو راجع، ما يقدرش يعتمد نفس السجل.`,
`check_signers() بتشتغل وقت تغيير الحالة لـ Reviewed أو Approved: بتقارن المستخدم الحالي بـ user_id بتاع الموظف المفتش، وبتقارن المعتمد بأسماء اللي عملوا خطوة Reviewed في جدول التوقيعات (اللي مش ملغية). ودي فوق صلاحيات الـ workflow.`,
`في الديمو: Rania تعمل Review ومش هيبقى عندها Approve.`, `-`,
[['لو شركة صغيرة ومفيش تلاتة؟', 'لازم تلاتة. ده قرار متاخد (BR-P2) ومتنفذ.']]));

S('p2request', P2, 'two', 'Request, technical scope, quotation, LPO', {
  left: ['Request and scope', ['Sales records customer, site and equipment rows', 'Each row: client equipment or a type with quantity', 'Technical Manager must set the inspection type on every row', 'Capability review is checked at “Approve Scope”', 'After approval the request is a locked service order']],
  right: ['Quotation and order', ['Generated from the service order: one line per row', 'Validity from Inspection Settings; VAT template is mandatory', 'New versions by Amend', '“Client Accepted” takes LPO number, date and copy', 'Sales Order is created and submitted automatically']],
}, N(
`المبيعات بتسجل، والمدير الفني بيحدد النطاق، وبعدين العرض بيطلع لوحده من غير ما حد يكتب البنود تاني.`,
`make_quotation في inspection_request.py بيبني Quotation من صفوف الطلب، وبياخد valid_till من quotation_validity_days والضريبة من vat_template. hook في doctype_triggers/selling/quotation بيرفض عرض من غير صلاحية أو ضريبة. accept_quotation بيستخدم make_sales_order الأصلي بتاع ERPNext، وبيملا po_no وpo_date، وhook الـ Sales Order بيرفض من غيرهم.`,
`في الديمو A.`, `-`,
[['السعر بييجي منين؟', 'من صف الطلب (rate). طلبات البوابة بتيجي من غير سعر، فالمبيعات لازم تكتبه قبل العرض.'], ['الضريبة 15% ثابتة؟', 'من قالب الضريبة في Inspection Settings.']]));

S('p2schedule', P2, 'table', 'Scheduling: what is checked before a job order exists', {
  cols: ['Check', 'Refused when', 'Comes from'], w: [3.2, 6.2, 2.9],
  rows: [['Commercial', 'Request not approved or no Sales Order', 'Phase 2'], ['Lead time', 'Start is earlier than the minimum days', 'Settings'], ['Availability', 'Left, relieved or on approved leave', 'Phase 5'], ['Impartiality', 'Declared relationship with the client; others are suggested', 'Phase 7'], ['Authorization', 'No valid authorization for type / method on that date', 'Phases 1, 5'], ['Independence (type C)', 'Inspector repaired, maintained or sold this equipment', 'Phase 4'], ['Double booking', 'Overlapping scheduled or running job', 'Phase 2'], ['Instruments', 'Out of service, calibration ends before the job, restricted, or a category the method requires is missing', 'Phases 1, 4']],
  foot: 'inspection_work_order.py › before_submit(). The pick list already hides ineligible inspectors.',
}, N(
`دي أقوى نقطة في النظام. قبل ما يتعمل أمر شغل، السيستم بيعمل تمن فحوصات. لو واحد فشل، مفيش حاجة بتتحفظ.`,
`before_submit بينادي validate_inspectors وvalidate_test_equipment. schedule_jobs بيجمع الصفوف اللي ليها نفس المفتش والمساعد والميعاد في أمر شغل واحد، ولو أي واحد اترفض الـ request كله بيعمل rollback. is_authorized بيتأكد من التصريح المعتمد + كفاءة سارية. ولو الطريقة طالبة فئة أجهزة (مثلاً Load Cell) لازم جهاز منها يتحدد، وإلا الأمر يترفض.`,
`في الديمو B.`, `-`,
[['ينفع المدير العام يتخطى الرفض؟', 'لأ، مفيش override. لازم تتصلح البيانات (تصريح، معايرة...).'], ['المفتش المساعد بيتفحص برضه؟', 'أيوه، كل الفريق.']]));

S('p2result', P2, 'two', 'Checklist execution and the Safe / Unsafe result', {
  left: ['Computed from the checks', ['Measurement outside limits → Unsafe', 'Any “Fail” or condition “D” → Unsafe', 'Otherwise Safe', 'Mandatory items and required photos block “Send for Review”']],
  right: ['Override by the Technical Manager', ['Only the Technical Manager can change the computed result', 'A written reason is required', 'Both values are stored: computed_result and result', 'Counted in Inspector Performance as “Results Changed by TM”']],
}, N(
`المفتش ما بيختارش آمن أو غير آمن. السيستم بيحسبها من البنود. والمدير الفني بس يقدر يغيرها وبسبب مكتوب.`,
`inspection_record.py: check_items بيعلم out_of_limits، وset_result بيحسب computed_result. FAILING = {"Fail","D"}. لو result مختلفة عن computed: لازم الدور Technical Manager (أو Administrator) وoverride_reason. الحساب على السيرفر، فالصفحة بتاعة الموبايل ما تقدرش تتلاعب.`,
`في الديمو B: اكتب قياس داخل الحدود. ولو عايز توري Unsafe افتح INR-2026-00002.`, `-`,
[['لو القياس على الحد بالظبط؟', 'داخل الحدود. الرفض لما يبقى أقل من الأدنى أو أكبر من الأقصى.']]));

S('p2cert', P2, 'two', 'Certificate or report, QR and e-mail', {
  left: ['Issued by approval only', ['Safe → CERT-YYYY-##### with validity 1, 3, 6 or 12 months', 'Unsafe → RPT-YYYY-##### with no validity', 'Nobody can create or edit one by hand', 'Updates the client equipment: last, next, current certificate']],
  right: ['After issue', ['PDF e-mailed to the request’s contact (else customer e-mail)', 'QR opens /verify-certificate with a random key', 'Correction: Withdraw the record, Amend, re-approve; the old one becomes Superseded', 'Daily job marks past-date certificates Expired']],
}, N(
`أول ما المعتمد يدوس Approve، الشهادة بتتولد وتتبعت للعميل ومعدة العميل بتتحدث، من غير أي خطوة يدوية.`,
`InspectionRecord.on_submit ينادي issue() في inspection_certificate.py. validate بترفض أي إنشاء من غير flags.issuing. الإيميل بيتعمل enqueue (محتاج workers)، ولو مفيش حساب إيميل بيكتب comment على الشهادة والاعتماد ما يقفش. verification_key = generate_hash(20).`,
`في الديمو C وD.`, `-`,
[['لو غلطنا في شهادة صدرت؟', 'Withdraw للسجل، Amend، اعتماد من جديد. القديمة تفضل موجودة ومكتوب إنها Superseded.'], ['QR ممكن يتزور؟', 'المفتاح عشوائي ومربوط بالسيرفر. اللي يمسح الكود يشوف الحالة الحقيقية من النظام.']]));

S('p2sla', P2, 'two', '48 working hours and invoicing', {
  left: ['Report deadline', ['Starts at “Complete Site Visit”', 'Counts working hours between the day start and end, skipping holidays', 'Hourly job marks late jobs and alerts the Technical Manager', 'Report Status: On Time or Late']],
  right: ['Invoice', ['Only after every record on the request is approved', 'Built from the Sales Order (ERPNext invoice)', 'On submit the request becomes Invoiced', 'Cost and profit are stored on the invoice (Phase 8)']],
}, N(
`مهلة التقرير النهائي 48 ساعة شغل من ساعة ما المفتش يقفل الزيارة. ولو اتأخر المدير الفني بيتنبه.`,
`complete_job يحسب report_due_by بـ add_working_hours (working_hours.py). الإجازات من Holiday List في Inspection Settings أو الخاصة بالشركة. سيرفر الاختبار عليه قائمة Inspection Weekends 2026-2027 (جمعة وسبت بس، والأعياد لسه ما اتضافتش). flag_late_reports في scheduler_events hourly. hook الـ Sales Invoice بيرفض الفاتورة لو status مش Certified.`,
`في الديمو C.`, `-`,
[['48 ساعة ولا يومين شغل؟', 'ساعات شغل: مع يوم 8 لـ5 يعني حوالي 5 أيام ونص شغل. لو المقصود يومين تقويم لازم نعدل الإعداد أو القاعدة. راجعها مع العميل.']]));

S('p2hub', P2, 'shot', 'One record shows the whole job', {
  img: 'ir_invoiced', crop: [224, 40, 1140, 420], wide: true, side: ['IR-2026-00001: two cranes, one Safe and one Unsafe', 'Stage bar, quotation, order, LPO and invoice', 'Per machine: job order, record, certificate or report'],
}, N(
`من شاشة واحدة تعرف الشغلانة وصلت فين: العرض، أمر البيع، رقم الـ LPO، الفاتورة، ولكل معدة أمر شغلها وسجلها وشهادتها.`,
`get_progress() بيجمع البيانات دي، وrender_hub في inspection_request.js بيرسمها. اسم المفتش الرئيسي بيتملى من الموظف في set_lead_inspector، والأوامر القديمة اتملت بـ patch.`,
`افتح IR-2026-00001 وورّي الجدول ودوس على لينك الشهادة.`, `-`, []));

S('p2unsafe', P2, 'shot', 'An unsafe result, as printed', {
  img: 'rpt_print', crop: [355, 100, 1085, 790], side: ['RPT-2026-00001 for crane EOT-02', 'Hook throat opening 7.2 % against a limit of 0–5 %', 'The failed row is printed in red', 'This is the crane we re-inspect in the live demo'],
}, N(
`ده تقرير غير آمن حقيقي من بيانات الاختبار: الخطاف فتحته زادت 7.2% والحد 5%. قصتنا في الديمو: العميل غيّر الخطاف وطالب إعادة فحص.`,
`نفس الـ Print Format، والفرق في document_type = Report وstatus = Unsafe ومفيش valid_until.`,
`افتح RPT-2026-00001 › Print.`, `تقرير غير آمن بالبند الأحمر.`, []));

// ---------------------------------------------------------------- Phase 2b
const PB = 'Phase 2b · Simplified daily work';
S('p2b', PB, 'section', 'Phase 2b — Simplified Daily Workflow', {
  purpose: 'Run a normal job on three screens: Inspection Request, Inspector Today, My Approvals.',
  problem: 'One job passed through seven documents, each opened, filled and saved by hand, with the same data typed more than once.',
  next: 'Same business rules as Phase 2; only the way of reaching them changed.',
}, N(
`بعد ما خلصنا مرحلة 2 لقينا الموظف بيتنقل بين سبع شاشات. 2ب لمّت الشغل في تلات شاشات من غير ما تشيل أي قاعدة.`,
`ولا قاعدة اتغيرت: schedule_jobs بيعمل insert وsubmit عادي، وInspector Today بيستخدم نفس apply_workflow ونفس controllers.`,
`مفيش.`, `-`, []));

S('p2bscreens', PB, 'grid', 'Three screens and what happens behind them', {
  lead: 'The full forms still exist under “Behind the Scenes”',
  items: [['Inspection Request', '“Next” button shows only the step your role can take; linked documents and each machine’s progress', 'Sales, Technical Manager, Accounts'], ['Inspector Today', 'Own jobs on a phone; Start Job, checklist, photo, Send for Review, Complete Site Visit; no prices', 'Inspector'], ['My Approvals', 'A card per record with failed checks and photos; Preview PDF; Review, Approve or Send Back', 'Reviewer, Approver'], ['Client Accepted', 'Creates and submits the Sales Order', 'One dialog'], ['Schedule', 'All machines at once; one job order per team and time', 'One dialog'], ['Create Invoice', 'Invoice from the Sales Order', 'One button']],
}, N(
`المبيعات والمدير الفني على الطلب، المفتش على شغل النهارده من الموبايل، والمراجع والمعتمد على اعتماداتي.`,
`الملفات: inspection_request.js (add_next_step وaccept_dialog وschedule_dialog)، page/inspector_today، page/inspection_approvals. get_pending بيستبعد السجلات اللي المستخدم هو مفتشها. و"شغلي بس" مطبقة كمان على قوائم أمر الشغل وسجل الفحص والتقويم (permission_query_conditions وhas_permission) لأي مستخدم دوره مفتش بس.`,
`الديمو الجاي.`, `-`,
[['المفتش يقدر يشوف شغل غيره؟', 'لأ. المفتش بيشوف أوامر الشغل اللي هو في فريقها وسجلاتها بس. المديرين والمبيعات والحسابات بيشوفوا الكل.']]));

S('story', PB, 'flow', 'The live scenario: re-inspecting an unsafe crane', {
  steps: [['Client portal', 'Sees RPT-2026-00001 and the re-inspection request'], ['A · Order', 'Scope, quotation, LPO'], ['B · Field', 'Schedule and inspect'], ['C · Issue', 'Review, approve, invoice'], ['D · Proof', 'QR, portal, equipment history']],
  points: ['Uses the existing draft request IR-2026-00003 (crane EOT-02, Al Noor Cement), so no extra request is created', 'This demo does create records and cannot be undone: rehearse the order, then record once', 'If IR-2026-00003 has already been used, raise a new Re-inspection from the portal'],
}, N(
`هنمشي قصة واحدة كاملة: ونش طلع غير آمن، العميل أصلحه وطلب إعادة فحص من البوابة، ولحد ما ياخد الشهادة والفاتورة.`,
`IR-2026-00003 طلب Re-inspection من البوابة، Draft، فيه CEQ-00003، من غير سعر وemail العميل وهمي. عدّل الاتنين قبل الإرسال.`,
`ابدأ من متصفح العميل: Certificates وشاور على RPT، وبعدين Requests وشاور على IR-2026-00003.`, `-`,
[['لو حاجة فشلت أثناء التسجيل؟', 'الرسالة نفسها هي الشرح: اقراها بصوت وقول دي قاعدة شغل، وصلّحها وكمل.']]));

S('demoA', PB, 'demo', 'LIVE DEMO A: request to Sales Order', {
  role: 'Sales (omar) → Technical Manager (khaled) → Sales', nav: 'Inspection › Daily Work › Inspection Request › IR-2026-00003', pre: 'Draft re-inspection request; a mailbox you control', safety: 'CREATES RECORDS',
  steps: [['Sales: set Contact Email, set Rate (e.g. 1,850), Save', 'Request still Draft'], ['Sales: Next: Send to Technical', 'Status Technical Review'], ['Technical Manager: set Inspection Type PER on the row, Save', 'Method is filled from the checklist (VPL)'], ['Technical Manager: Next: Approve Scope', 'Service Order; request locked'], ['Sales: Next: Create Quotation › Save › Submit', 'One line, VAT 15 %, validity date'], ['Sales: Next: Client Accepted (LPO no., date)', 'Sales Order created; status Ordered']],
  result: 'Status Ordered; quotation and Sales Order appear under Progress.', watch: 'Nothing is typed twice. Sales gets no “Schedule” button.',
}, N(
`المبيعات بتكمل الطلب وتبعته للفني، الفني يحدد نوع الفحص ويعتمد، المبيعات تطلع العرض، ولما العميل يوافق بنكتب رقم أمر الشراء وأمر البيع بيتعمل لوحده.`,
`الزرار بيتغير حسب الحالة والدور (add_next_step). الأزرار دي للعرض بس؛ الصلاحية الحقيقية على السيرفر. LPO ممكن تكتبه NCC-PO-DEMO-01.`,
`الجدول. بعد كل خطوة ارجع للطلب وورّي شريط Progress اتحرك.`, `Sales Order مربوط بالطلب وStatus = Ordered.`,
[['لو العميل غير رأيه بعد الموافقة؟', 'Inspection Change Request: المبيعات ترسل والمدير الفني يعتمد، ولو فيه فرق سعر لازم عرض معدل.'], ['لو المبيعات حاولت تجدول؟', 'الزرار مش ظاهر، والسيرفر بيطلب صلاحية submit على أمر الشغل.']]));

S('demoB', PB, 'demo', 'LIVE DEMO B: schedule and inspect', {
  role: 'Technical Manager → Inspector (karim.adel)', nav: 'Request › Next: Schedule, then Daily Work › Inspector Today', pre: 'Lead time set to 0; load cell LC-25-017; a photo on the phone', safety: 'CREATES RECORDS',
  steps: [['Next: Schedule; open the Lead Inspector list', 'Only authorized, available, unconflicted inspectors'], ['Karim, start today (later than now), end, load cell › Schedule', 'Job order JO-… ; status Scheduled'], ['Inspector: open Inspector Today', 'The job under “Today”, no prices'], ['Start Job, then Start checklist', 'Six checks from CL-EOT-v1'], ['Hook 2.0 with photo, rope 4.0, A, Pass…, Save', 'Result so far: Safe'], ['Send for Review, then Complete Site Visit', 'Record Inspected; 48 h deadline set']],
  result: 'Record “Inspected” and locked for the inspector; report due time recorded.', watch: 'The photo rule: try “Send for Review” without it first.',
}, N(
`المدير الفني يجدول من نافذة واحدة، والمفتش يشتغل من الموبايل: يبدأ الشغل، يملا القائمة، يصور، ويبعت للمراجعة.`,
`صغّر نافذة المتصفح لمقاس موبايل أو F12 › device toolbar. Send for Review من غير صورة هيترفض برسالة Check 1 needs a photo، وده رفض آمن (مفيش حفظ للحالة). لو الإعداد Lead = 1 الشغل هيبقى بكرة وهيظهر تحت Coming up من غير أزرار.`,
`الجدول. ورّي رسالة الصورة الإجبارية قبل ما ترفعها.`, `Inspection Record جديد INR-… بحالة Inspected.`,
[['لو مفيش نت في الموقع؟', 'النظام محتاج نت. التطبيق أوفلاين من بنود المرحلة 9 المتأجلة.'], ['ليه Karim؟', 'معاه تصريح ساري على EOT وما اشتغلش على المعدة دي.']]));

S('p2bshots', PB, 'shot', 'Inspector Today and My Approvals', {
  img: 'today', img2: 'approvals', crop: [224, 0, 1340, 330], crop2: [224, 0, 1340, 330], side: ['Left: upcoming job for Karim (JO-2026-00004), before its date: no action buttons', 'Right: My Approvals with nothing pending', 'During the demo both pages fill with the new job and record'],
}, N(
`الشاشتين دول هما اللي هتشتغل عليهم في الديمو. قبل ميعاد الشغل المفتش بيشوفه بس من غير أزرار.`,
`get_jobs بيرجع المفتوح لحد أسبوع قدام، والأزرار بس لـ is_today.`,
`لو التسجيل يوم 15 ديسمبر أو بعده، JO-2026-00004 هيبقى بديل جاهز لديمو الموبايل.`, `-`, []));

S('demoC', PB, 'demo', 'LIVE DEMO C: review, approve, invoice', {
  role: 'Senior Engineer (rania) → Technical Manager (khaled) → Accounts (hala)', nav: 'Daily Work › My Approvals, then the request', pre: 'The record from demo B; signature images uploaded', safety: 'IRREVERSIBLE: issues a certificate, sends e-mail, books an invoice',
  steps: [['Rania: My Approvals › Preview', 'The record as it will print'], ['Rania: Review', 'Reviewed; she is offered no Approve'], ['Khaled: My Approvals › Approve', 'CERT-… issued; request Certified'], ['Check the mailbox and the certificate’s “Emailed On”', 'PDF attached'], ['Accounts: request › Next: Create Invoice › Save › Submit', 'Request Invoiced; all stages complete'], ['Open the invoice', 'Inspection Cost and Inspection Profit filled']],
  result: 'Certificate Valid for 12 months; invoice submitted; request Invoiced.', watch: 'Three different names on the printed certificate.',
}, N(
`المراجع يشوف ويراجع، المعتمد يعتمد، والشهادة تطلع وتتبعت لوحدها. وبعدين الحسابات تعمل الفاتورة بزرار.`,
`My Approvals بينادي act() اللي بيعمل apply_workflow، فنفس check_signers ونفس on_submit. لو الإيميل ما وصلش: شوف Email Queue، وإن الـ worker شغال.`,
`الجدول. قول للعميل إن Approve خطوة ما بترجعش؛ التصحيح بإصدار جديد.`, `CERT جديدة + فاتورة.`,
[['لو المعتمد رفض؟', 'Send Back مع سبب: السجل يرجع Draft للمفتش والتوقيعات تتلغي.']]));

S('demoD', PB, 'demo', 'LIVE DEMO D: proof for the client', {
  role: 'Anyone, then the client (portal), then Technical Manager', nav: 'QR on the PDF → /client → Client Equipment › CEQ-00003', pre: 'Certificate from demo C', safety: 'READ ONLY',
  steps: [['Scan the QR (or /verify-certificate with number + serial)', 'Status Valid, dates, type, serial only'], ['Portal: Certificates', 'New certificate at the top; download PDF'], ['Portal: Requests', 'The request shows as Invoiced'], ['Client Equipment › CEQ-00003', 'Last inspection, next date, current certificate'], ['Portal: History on EOT-02', 'The old unsafe report and the new certificate']],
  result: 'The crane’s history moved from Unsafe to Safe and everyone sees the same truth.', watch: 'No client name or findings on the public page.',
}, N(
`دلوقتي الإثبات: أي حد يمسح الكود يتأكد، والعميل يلاقي الشهادة في البوابة، وتاريخ المعدة اتحدث.`,
`QR على سيرفر الاختبار بيشاور على عنوان الموقع المحلي، فالمسح من موبايل محتاج الموبايل يوصل للسيرفر. البديل: افتح اللينك في المتصفح أو اكتب الرقم والسيريال DEM-2019-4472.`,
`الجدول.`, `صفحة التحقق خضرا، وCEQ-00003 عليها الشهادة الجديدة.`,
[['التقرير الغير آمن القديم بيتمسح؟', 'لأ، بيفضل في التاريخ.']]));

// ---------------------------------------------------------------- Phase 3
const P3 = 'Phase 3 · Client portal';
S('p3', P3, 'section', 'Phase 3 — Client Portal', {
  purpose: 'Clients get their certificates, reports and new requests without calling.',
  problem: 'Time is lost re-sending certificates, and clients forget renewal dates.',
  next: 'Portal requests enter Phase 2 as drafts for Sales.',
}, N(
`العميل يدخل بنفسه: يشوف شهاداته، ينزلها، يطلب فحص، ويتابع.`,
`صفحة ويب (www/client.py وclient.html) مش Desk. منطقها في portal.py.`,
`مفيش.`, `-`, []));

S('p3security', P3, 'flow', 'Security: the customer comes from the login, never from the browser', {
  steps: [['Sign in', 'Website user with role Inspection Client'], ['customer_of(user)', 'Customer › Portal Users table'], ['Every query', 'Filtered by that customer'], ['Downloads', 'Ownership re-checked per certificate']],
  points: ['Changing a number in the address bar cannot reach another client’s document', 'Access is given from the Customer form: “Add Portal User”; a staff account is refused', 'Public verification: number + serial or QR key, at most 30 lookups an hour per address'],
}, N(
`أهم سؤال من أي عميل: حد تاني يقدر يشوف شهاداتي؟ الإجابة: لأ، لأن هوية العميل بتيجي من تسجيل الدخول مش من أي قيمة في المتصفح.`,
`require_customer بيدور في Portal User بالـ session user. _own_certificate بيقارن customer الشهادة. submit_request بيتأكد إن المعدة والموقع بتوع نفس العميل. too_many_lookups بيستخدم cache incr لكل IP.`,
`في الديمو: غير اسم الشهادة في لينك التحميل لشهادة Gulf Coast (CERT-2026-00003) وورّي الرفض.`, `-`,
[['لو موظف عند العميل ساب الشغل؟', 'نشيل صفه من Portal Users أو نقفل المستخدم.'], ['ينفع العميل يبقى له أكتر من مستخدم؟', 'أيوه، كلهم مربوطين بنفس العميل.']]));

S('p3shot1', P3, 'shot', 'Certificates with colour-coded expiry', {
  img: 'portal', crop: [115, 60, 1325, 775], wide: true, side: ['Counters: valid, 60 days, 30 days, unsafe, expired', 'Red: 30 days or less; amber: 60', 'PDF per certificate, merged PDF of selected, Excel'],
}, N(
`دي أول صفحة للعميل. فوق العدادات، والأحمر يعني باقي أقل من 30 يوم.`,
`portal.certificates بيحسب days_left وflag من first_reminder_days وsecond_reminder_days. download_certificates بيدمج بـ pypdf لحد 100 شهادة.`,
`ادخل بـ procurement@alnoor-cement.example.`, `-`, []));

S('p3shot2', P3, 'shot', 'Reports and requests', {
  img: 'portal_reports', img2: 'portal_requests', crop: [115, 60, 1325, 830], crop2: [115, 60, 1325, 830], side: ['Reports: project follow-up, defective equipment, inspections due, equipment history (Excel)', 'Requests: every request with its stage', 'New inspection or re-inspection reaches Sales as a draft with a notification', 'Documents: shared with one client or all'],
}, N(
`العميل عنده تقارير جاهزة، ومتابعة لطلباته مرحلة بمرحلة.`,
`REPORTS في portal.py أربعة. project_followup نفسه متاح للموظفين كتقرير Project Follow-up. إيميل التذكير بيتبعت مرة عند 60 ومرة عند 30 يوم (send_expiry_reminders يومياً).`,
`Tabs: Reports ثم Requests ثم Documents.`, `-`, []));

S('p3demo', P3, 'demo', 'LIVE DEMO: the client’s view', {
  role: 'Client (procurement@alnoor-cement.example)', nav: '/client', pre: 'Separate browser profile; Gulf Coast certificate number CERT-2026-00003', safety: 'READ ONLY (do not send a request)',
  steps: [['Certificates: search the serial DEM-2019-4471', 'One certificate'], ['Select two › PDF of selected; then Excel', 'One merged PDF; a spreadsheet'], ['Equipment › History', 'All documents of that crane'], ['Reports › Project follow-up, then Defective', 'One line per equipment with its status'], ['Request Inspection tab', 'Form for new or re-inspection (show only)'], ['Change a download link to CERT-2026-00003', 'Refused: not found']],
  result: 'The client sees everything of theirs and nothing of others.', watch: 'The refusal in the last step.',
}, N(
`هنشوف السيستم بعين العميل، وفي الآخر هنحاول نوصل لشهادة عميل تاني ونترفض.`,
`لينك التحميل: /api/method/inspection.portal.download_certificate?name=CERT-2026-00003 وإنت داخل بحساب Al Noor. الرسالة: Certificate ... was not found.`,
`الجدول. ما تبعتش طلب جديد؛ الديمو الرئيسي بيستخدم طلب موجود.`, `PermissionError في آخر خطوة.`,
[['البوابة عربي؟', 'العناوين فيها بالعربي والإنجليزي مع بعض.']]));

S('p3rules', P3, 'rules', 'Portal rules', {
  allow: ['View and download own certificates and reports', 'Request a new inspection or a re-inspection', 'Read documents shared with them', 'Verify any certificate by QR, or number plus serial'],
  refuse: ['Reading another client’s records', 'Requesting on another client’s equipment or site', 'Guessing numbers: serial must match and lookups are limited', 'Showing client name or findings on the public page'],
  next: 'Next: the company’s own instruments, suppliers and capability.',
}, N(
`البوابة للقراءة والطلب بس. أي اعتماد أو سعر فاضل عندنا.`,
`الاختبارات في test_phase3.py: client_sees_only_own_certificates وanother_clients_certificate_cannot_be_reached وverification_is_rate_limited.`,
`مفيش.`, `-`, []));
};
