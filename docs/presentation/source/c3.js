// Phases 4 and 5
module.exports = (S, N) => {
const P4 = 'Phase 4 · Equipment, suppliers, purchasing';
S('p4', P4, 'section', 'Phase 4 — Equipment, Suppliers and Purchasing', {
  purpose: 'Instruments are calibrated, suppliers are approved, and work is only sold when it can be delivered.',
  problem: 'Calibration expired unnoticed, purchases went to unevaluated suppliers, and work was accepted without the means to do it.',
  next: 'These records gate the scheduling and scope approval of Phase 2.',
}, N(
`المرحلة دي بتحمي جودة الفحص نفسه: لو الجهاز مش معاير، القياس مالوش قيمة.`,
`الجهاز هو Asset بتاع ERPNext + حقول. السجلات: Calibration Record وEquipment Service Log وAccess Authorization وLab Software وBackup Log وStorage Condition Log.`,
`مفيش.`, `-`, []));

S('p4equip', P4, 'flow', 'Life of a test instrument', {
  steps: [['Register', 'Asset with calibration settings'], ['Calibrate', 'Record reviewed, approved lab only'], ['Due', 'Alert 3 months before expiry'], ['Out of service', 'Fault, failed check or notice'], ['Return', 'Technical Manager, after an OK check']],
  points: ['Calibration status (Valid / Due / Expired) is computed from the expiry date and refreshed daily', 'Accepted calibration updates the asset; a rejected one changes nothing', 'Preventive maintenance, site check-out / check-in and faults are Equipment Service Log entries'],
}, N(
`الجهاز له دورة حياة، والسيستم متابعها. ولو خرج من الخدمة مش هيتختار في أي أمر شغل.`,
`doctype_triggers/assets/asset/asset.py: set_calibration_status على validate، وrefresh_calibration_status يومياً. calibration_record.on_submit بيحدث الـ Asset لو Accepted، وبيرفض لو المعمل مش Supplier معتمد. equipment_service_log.on_submit بيغير service_status.`,
`في الديمو.`, `-`,
[['لو شهادة المعايرة جت والنتائج برا الحدود؟', 'Rejected بسبب مكتوب، والجهاز يفضل على معايرته القديمة.']]));

S('p4supply', P4, 'flow', 'Controlled purchasing', {
  steps: [['Supplier Evaluation', '≥80 Approved · 65–79 Conditional · <65 Not Approved'], ['Material Request', 'Purchase User'], ['Technical Review', 'Technical Manager'], ['GM Approval', 'General Manager'], ['Quotations', 'Comparison report'], ['Purchase Order', 'Approved supplier + approved request'], ['Receipt', 'Evaluated before submit']],
  points: ['Standard ERPNext buying screens; the app adds the approval workflow, the supplier gate and the receipt evaluation', 'Supplier approval status can only come from a submitted evaluation'],
}, N(
`مفيش أمر شراء لمورد مش متقيم، ومفيش استلام من غير تقييم.`,
`Workflow «Purchase Request Approval» على Material Request (install.py make_phase4_records). hooks: purchase_order.validate وpurchase_receipt.before_submit. supplier_evaluation.on_submit بيكتب approval_status وlast_score وnext_evaluation_date على المورد.`,
`في الديمو.`, `-`,
[['المورد المشروط نشتري منه؟', 'أيوه، Conditional يعتبر معتمد تحت المتابعة.']]));

S('p4cap', P4, 'two', 'Capability and independence', {
  left: ['Quarterly capability review', ['Each inspection activity: personnel, equipment, procedure', 'Submitted by the General Manager, valid three months', 'Unavailable activity: request refused unless an approved subcontractor or a GM exception']],
  right: ['Type C independence', ['“Who Worked On It” table on the client equipment', 'Repair, maintenance or sale by an employee is recorded', 'That employee is refused on that equipment', 'Type A is the conflict register of Phase 7']],
}, N(
`قبل ما نبيع، نتأكد إننا نقدر ننفذ. ومن صلّح المعدة ما يفحصهاش.`,
`check_request في capability_review.py بيتنادى من InspectionRequest.before_submit (Approve Scope). worked_on في inspection_work_order.py بيقرا Client Equipment Work Record.`,
`في الديمو: افتح CAP-2026-00001.`, `-`,
[['إيه نوع A وB وC؟', 'تصنيف الأيزو لاستقلالية جهة التفتيش. A مستقلة تماماً، وC ممكن تكون ليها أنشطة تانية على المعدات، فلازم نفصل الأشخاص.']]));

S('p4shot1', P4, 'shot', 'Supplier evaluations and capability review', {
  img: 'supplier_eval', img2: 'capability', crop: [224, 0, 1440, 420], crop2: [224, 40, 1440, 640], side: ['Precision Calibration Lab 90.4 % Approved', 'Arabian Lifting Services 74.2 % Conditional', 'Al Waha General Trading 58 % Not Approved', 'Capability: one activity not available, with a subcontractor named'],
}, N(
`ده ديمو جاهز في بيانات الاختبار: تلات موردين بتلات نتايج.`,
`Capability Review CAP-2026-00001 فيه نشاط الأحمال الثقيلة غير متاح ومقاول باطن Arabian Lifting Services.`,
`Suppliers and Purchasing › Supplier Evaluation، وCapability › Capability Review.`, `-`, []));

S('p4shot2', P4, 'shot', 'Calibration record and service log', {
  img: 'calibration', img2: 'servicelog', crop: [224, 0, 1440, 700], crop2: [224, 0, 1440, 420], side: ['CAL-2026-00001: lab, certificate, tolerance and traceability checks, reviewer and date', 'Service log: check-out, check-in, fault, intermediate check, maintenance', 'Dynamometer DYN-02: calibration expired, out of service'],
}, N(
`سجل المعايرة بيتراجع من المدير الفني قبل ما يتقبل، وسجل الخدمة هو تاريخ الجهاز.`,
`الأجهزة: LC-25-017 Valid، UTG-04 Due، DYN-02 Expired وOut of Service.`,
`Test Equipment › Calibration Record ثم Equipment Service Log.`, `-`, []));

S('p4demo', P4, 'demo', 'LIVE DEMO: equipment and purchasing controls', {
  role: 'Technical Manager, then Purchase User (tamer.adel)', nav: 'Test Equipment and Suppliers and Purchasing sections', pre: 'DYN-02, CAL-2026-00001, MAT-MR-2026-00001', safety: 'READ ONLY + one refusal (nothing saved)',
  steps: [['Asset › DYN-02 › Test Equipment section', 'Expired, Out of Service'], ['New Job Order › Test equipment list (do not save)', 'DYN-02 is not offered'], ['Calibration Record CAL-2026-00001', 'Review checks and reviewer'], ['Material Request MAT-MR-2026-00001', 'Approved after technical and GM steps'], ['New Purchase Order for Al Waha General Trading › Save', 'Refused: supplier not approved'], ['Capability Review CAP-2026-00001', 'One unavailable activity']],
  result: 'Bad instruments and suppliers are blocked before they reach a job or an order.', watch: 'The refusal message; discard the unsaved order.',
}, N(
`هنشوف جهاز منتهي ما بيظهرش للجدولة، ومورد غير معتمد ما ينفعش يتعمله أمر شراء.`,
`في أمر الشراء لازم تملا صنف وكمية عشان الحفظ يوصل للـ validate. الرسالة هتيجي من purchase_order.py. لو ما اتحفظش مفيش أي سجل. المدير الفني Khaled عنده قراءة بس على Purchase Order، فاعملها بـ tamer.`,
`الجدول.`, `رسالة رفض حمرا.`,
[['كلمات سر الأجهزة محفوظة إزاي؟', 'حقل Password مشفر، يشوفه المدير الفني ومدير النظام بس، وكل مرة بتتسجل.']]));

S('p4rules', P4, 'rules', 'Phase 4 rules', {
  allow: ['Evaluate suppliers and buy from approved or conditional ones', 'Return an instrument to service after an OK check', 'Accept unavailable work with a subcontractor or GM exception'],
  refuse: ['Scheduling with an expired or out-of-service instrument', 'Purchase Order without approved supplier and request', 'Submitting a receipt without evaluation', 'Calibration from a body that is not an approved supplier'],
  next: 'Next: making sure the people are qualified as well as the instruments.',
}, N(
`زي ما الأجهزة لازم تبقى معايرة، الناس لازم تبقى مؤهلة.`,
`الاختبارات في test_phase4.py (19 اختبار).`,
`مفيش.`, `-`, []));

// ---------------------------------------------------------------- Phase 5
const P5 = 'Phase 5 · People and competence';
S('p5', P5, 'section', 'Phase 5 — People and Competence', {
  purpose: 'Nobody inspects unless qualified and authorized, and the employee’s whole cycle is on record.',
  problem: 'Hard to prove an inspector is competent; authorization and training dates were missed.',
  next: 'Feeds the pick list and the checks at scheduling.',
}, N(
`المرحلة دي مبنية على Frappe HR زي ما هو، وزودنا عليه الحتة الخاصة بالمفتشين.`,
`شاشات HRMS: Job Opening, Job Applicant, Interview, Job Offer, Training Event, Appraisal, Leave Application, Employee Separation, Employee Checkin. الجديد بتاعنا: Training Plan, Training Request, Training Effectiveness, Inspector Qualification.`,
`مفيش.`, `-`, []));

S('p5flow', P5, 'flow', 'From applicant to scheduled inspector', {
  steps: [['Hire', 'Opening → Applicant → Interview → Offer → Employee'], ['Train', 'Request → Event → Feedback → Effectiveness'], ['Qualify', 'Orientation + supervised jobs ≥ 76 %'], ['Competency', 'Accreditation certificate'], ['Authorize', 'TM prepares, GM approves'], ['Schedule', 'Appears in the inspector list']],
  points: ['Training Plan lines turn Scheduled / Done when a matching Training Event is created', 'Approved leave, separation or an expired authorization removes the inspector from the list', 'Technical Manager is alerted 30 days before an authorization or competency expires'],
}, N(
`القصة: متقدم يتعين، يتدرب، يشتغل تحت إشراف، يتأهل، يتصرح له، وساعتها بس يظهر في الجدولة.`,
`في بيانات الاختبار Karim Adel عدى المسار ده كله (live_cycle.run_phase5). pass_score من Inspection Settings (76%).`,
`في الديمو.`, `-`,
[['لازم أعدي بالتعيين من النظام؟', 'لأ. الموظف الموجود بيتعمل له Qualification مباشرة، بس التدريب التعريفي لازم يكون Training Event حضره.']]));

S('p5diff', P5, 'cards', 'Qualified is not the same as authorized', {
  lead: 'Three records answer three different questions.',
  cards: [['Inspector Qualification', 'Has this person completed our training and supervised work? Internal, scored, with a recommendation.'], ['Inspector Competency', 'What external evidence do we hold? Accreditation body, certificate number, expiry date, equipment type.'], ['Inspector Authorization', 'What may this person inspect today? Scope rows and validity, signed by the Technical and General Managers. Scheduling checks this.']],
  foot: 'Authorization is refused without a submitted “Qualified” record and a valid competency.',
}, N(
`لو العميل سأل ليه تلات شاشات: التأهيل ده رأينا الداخلي، والكفاءة شهادة برّه، والتصريح هو القرار الرسمي إنه يشتغل.`,
`inspector_authorization.py validate: find_qualification بنفس نوع المعدة وفئة مساوية أو أعلى، وfind_competency، وvalid_to ما يعديش expiry الكفاءة. is_authorized وقت الجدولة بيتأكد من التصريح + الكفاءة في تاريخ الشغل.`,
`في الديمو.`, `-`,
[['موظف مؤهل من غير تصريح، ينفع يتجدول؟', 'لأ.'], ['لو الكفاءة انتهت والتصريح لسه ساري؟', 'مش هيتقبل: الاتنين بيتفحصوا في تاريخ الشغل.']]));

S('p5shot', P5, 'shot', 'Qualification file and qualified-inspector list', {
  img: 'qualification', img2: 'qualified', crop: [224, 0, 1440, 700], crop2: [224, 40, 1440, 320], side: ['Karim Adel: scope, orientation training, supervised jobs, category Senior', '“Issue Authorization” starts from the qualification', 'Qualified Inspectors report: who, which equipment, until when'],
}, N(
`ملف التأهيل فيه التدريب والأعمال تحت الإشراف بدرجاتها، ومنه زرار يصدر التصريح.`,
`حقل Supervisor بيعرض اسم المشرف الصح (Rania Fawzi): ملف employee_link.js بيمنع ERPNext يلزق اسم موظف المستند على أي لينك موظف تاني.`,
`People › Inspector Qualification › IQ-2026-00002.`, `-`, []));

S('p5demo', P5, 'demo', 'LIVE DEMO: how competence gates scheduling', {
  role: 'Technical Manager', nav: 'People section, then a request’s Schedule dialog', pre: 'IQ-2026-00002, IAUTH-2026-00004, a request with Ordered status', safety: 'READ ONLY (close the dialog without scheduling)',
  steps: [['Inspector Qualification IQ-2026-00002', 'Training, supervised jobs, Qualified'], ['Inspector Authorization IAUTH-2026-00004', 'Forklift and EOT only, valid to 12-12-2027'], ['Competency Matrix', 'Karim has no Mobile Crane'], ['Schedule dialog for an EOT request', 'Karim listed'], ['Same list in a new Job Order with mobile-crane equipment', 'Karim not listed'], ['Training Request TRQ-2026-00001', 'Approved and Attended']],
  result: 'The pick list follows authorization, not the job title.', watch: 'Close without saving.',
}, N(
`هنثبت إن القائمة بتتغير حسب المعدة: Karim يظهر للونش العلوي وما يظهرش للونش المتحرك.`,
`محتاج طلب لسه ما اتجدولش (Ordered). أثناء الديمو الرئيسي تقدر تعمل الخطوة دي قبل ما تدوس Schedule. القائمة دي من inspector_query.`,
`الجدول. الترتيب العملي: اعمل خطوات 4 و5 جوه ديمو B.`, `القائمة بتفلتر.`,
[['لو المفتش في أجازة؟', 'ما يظهرش في القائمة، ولو اتكتب بالإيد أمر الشغل يرفضه.']]));

S('p5rules', P5, 'rules', 'Phase 5 rules', {
  allow: ['Use standard HRMS screens for the HR cycle', 'Qualify with an average of 76 % or more (configurable)', 'Mobile check-in that records location'],
  refuse: ['Authorization without qualification and competency', 'Qualifying yourself, or below the pass score', 'Assigning an inspector on leave, separated or expired', 'Judging training effectiveness for someone who did not attend'],
  next: 'Next: the management system that keeps all of this under control.',
}, N(
`الخلاصة: الكفاءة مش ورقة محفوظة، دي شرط شغال في الجدولة.`,
`الموبايل بيسجل الموقع بس ومفيش رفض بسبب المسافة. الحضور محتاج تطبيق Frappe HR، وما اتجربش على موبايل حقيقي في التحضير ده.`,
`مفيش.`, `-`, []));
};
