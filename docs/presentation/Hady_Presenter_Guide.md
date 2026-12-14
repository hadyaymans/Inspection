# دليل المقدِّم — نظام إدارة الفحص (المراحل 0 إلى 8)

ده دليلك إنت يا هادي. **فيه ملاحظات داخلية وفجوات، ما تبعتوش للعميل.** ونفس الكلام على ملف الـ pptx لأن الملاحظات جواه: قبل ما تبعته للعميل امسح الـ speaker notes.

اتراجع على الكود وسيرفر الاختبار `inspection.erpnext.cloud` يوم 13 ديسمبر 2026. أرقام السلايدات هنا هي نفس أرقام الـ pptx.

## 1. قبل أي حاجة: أهم 8 ملاحظات

1. **الفجوات اللي طلعت في المراجعة اتصلحت** (سلايد 86)، بس **لسه من غير commit**.
2. **لازم ترفق جهاز القياس** لو طريقة الفحص طالباه (مثلاً VLT محتاجة Load Cell)، وإلا أمر الشغل هيترفض.
3. **المفتش بيشوف شغله بس** في القوائم والتقويم.
4. **طريقة الفحص بتتملى لوحدها** من قالب الفحص.
5. **Holiday List** على سيرفر الاختبار فيها الجمعة والسبت بس، من غير الأعياد.
6. **مفيش بيانات خالص للمرحلتين 6 و7** (ولا وثيقة، شكوى، تدقيق، مخاطرة، إقرار). الديمو بتاعهم بيتعمل live.
7. **إعداد Lead Time = 1** بيمنع إنك تجدول وتفحص في نفس اليوم من Inspector Today.
8. **سيرفر الاختبار عليه `ksa_compliance` و`my_theme`** (أيقونة ZATCA بتظهر في الصفحة الرئيسية)، والمشروع بيقول ZATCA مستبعدة. اتأكد قبل ما العميل يشوف.

## 2. المفاهيم التقنية اللي لازم تفهمها

| المفهوم | يعني إيه | عندنا فين |
|---|---|---|
| DocType | نوع مستند: حقوله وشاشته وجدوله | `inspection/inspection/doctype/` (99، منهم 44 جدول فرعي) |
| Controller | كود Python للمستند: `validate` كل حفظ، `before_submit` قبل الاعتماد، `on_submit` بعده، `on_cancel` | مثال: `inspection_work_order.py` |
| Submit / Amend | Submit بيقفل المستند (docstatus=1). التصحيح Cancel ثم Amend | السجل والشهادة وأمر الشغل |
| Hook | ربط كودنا بحدث على مستند من غير ما نعدل الأصل. `doc_events` في `hooks.py` | `doctype_triggers/<module>/<doctype>/` |
| Hook "*" | بيشتغل على كل المستندات | `approval_signature.stamp` |
| Custom Field | حقل زيادة على شاشة ERPNext من غير تعديل الكود | `inspection/inspection/custom/<doctype>.json` |
| Workflow | حالات + actions + الدور المسموح | 14 workflow في `install.py`، والمستخدم يقدر يعدلهم من الشاشة |
| Permission | مين يقرا/يكتب/يعمل submit لكل DocType | JSON كل DocType |
| User Permission | قصر المستخدم على سجلات معينة (HRMS بيعمله على الموظف) | سبب إن المدير الفني بيشوف فريقه بس في تقريرين |
| Whitelisted method | دالة Python المتصفح يقدر يناديها؛ لازم تتحقق من الصلاحية جواها | `@frappe.whitelist()` |
| Scheduler | شغل يومي/كل ساعة لوحده | `scheduler_events`: 15 يومي + 1 كل ساعة |
| Enqueue | شغل في الخلفية عن طريق worker وRedis | إرسال إيميل الشهادة |
| `db_set` / `db.set_value` | كتابة مباشرة من غير تشغيل `validate` | تحديث حالة الطلب ومعدة العميل |
| Rollback | لو حصل throw، كل اللي اتعمل في الطلب ده بيتلغي | نافذة الجدولة: صف واحد مرفوض = مفيش حاجة اتحفظت |

**سؤال متوقع: الحماية في الشاشة ولا في السيرفر؟** الأزرار والفلاتر في JavaScript للتسهيل. القرار الحقيقي في Python، فحتى لو حد نادى الـ API مباشرة هيترفض.

## 3. التنقل في النظام

- Desk: `/desk/inspection` (الـ workspace والقائمة الجانبية). الداشبورد: `/desk/inspection-dashboard`.
- المفتش: `/desk/inspector-today`. المراجع والمعتمد: `/desk/inspection-approvals`.
- العميل: `/client`. التحقق العام: `/verify-certificate`.
- أقسام القائمة: Daily Work، Reports، Behind the Scenes، Customers and Equipment، Client Portal، Test Equipment، Suppliers and Purchasing، Capability، People، Quality، Audit Risk and Impartiality، Plans and Performance، Accounts and Payroll، Setup.
- أسماء ممكن تلخبطك: **Job Order** = DocType `Inspection Work Order`. **Relationships Register / Conflict of Interest** = `Inspector Conflict of Interest`. **Purchase Request** = `Material Request`.

### الدخول بدور معين
على السيرفر ده `developer_mode` مفتوح:

```bash
cd /home/hady/benches/inspection/sites
../env/bin/python -m frappe.utils.bench_helper frappe --site inspection.erpnext.cloud browse --user omar.haddad@nds-inspection.example
```
(الأمر `bench` العادي مش بيتعرف على مجلد الـ bench ده.) أو من Administrator: User ← المستخدم ← Impersonate.

## 4. متطلبات الديمو (checklist قبل التسجيل)

- [ ] bench شغال (web + worker + Redis على 13005 و11005).
- [ ] بروفايل متصفح لكل دور: omar، khaled، karim، rania، hala، mahmoud، dina، tamer، العميل.
- [ ] Inspection Settings: Minimum Scheduling Lead = 0 (رجّعه 1 بعد التسجيل)، وراجع إن Holiday List متحددة.
- [ ] صور توقيع لـ rania وkhaled (وkarim لو هو المفتش): User ← Signature Image.
- [ ] في IR-2026-00003: Contact Email = صندوق بريدك، وRate = 1850.
- [ ] صورة على الموبايل/الكمبيوتر لبند الخطاف.
- [ ] CERT-2026-00003 جاهز لاختبار الرفض في البوابة.
- [ ] ما تفتحش: إجراءات «ssss»، العميل «Tony Stark»، مستخدمين `gs-*`، قالب CL-OHC.
- [ ] `git status`: فيه شغل الداشبورد من جلسة تانية لسه ما اتعملش commit.

## 5. ترتيب العرض والديمو

الترتيب: مقدمة ← 0 ← 1 ← 2 ← 2ب (الديمو الرئيسي A→D) ← 3 ← 4 ← 5 ← 6 ← 7 ← 8 ← الخلاصة.

| Slide | Demo | Role | Safety |
|---|---|---|---|
| 14 | signatures, locking and printing | Technical Manager (khaled.mansour) | READ ONLY |
| 21 | from equipment type to authorization | Technical Manager (khaled.mansour) | READ ONLY |
| 36 | A: request to Sales Order | Sales (omar) → Technical Manager (khaled) → Sales | CREATES RECORDS |
| 37 | B: schedule and inspect | Technical Manager → Inspector (karim.adel) | CREATES RECORDS |
| 39 | C: review, approve, invoice | Senior Engineer (rania) → Technical Manager (khaled) → Accounts (hala) | IRREVERSIBLE: issues a certificate, sends e-mail, books an invoice |
| 40 | D: proof for the client | Anyone, then the client (portal), then Technical Manager | READ ONLY |
| 45 | the client’s view | Client (procurement@alnoor-cement.example) | READ ONLY (do not send a request) |
| 53 | equipment and purchasing controls | Technical Manager, then Purchase User (tamer.adel) | READ ONLY + one refusal (nothing saved) |
| 59 | how competence gates scheduling | Technical Manager | READ ONLY (close the dialog without scheduling) |
| 65 | a document through its life | Technical Manager → Quality Manager (dina) → General Manager (mahmoud) | CREATES test records |
| 66 | complaint → NCR → corrective action | Quality Manager (dina); Technical Manager (khaled) investigates and verifies | CREATES test records and sends e-mails |
| 72 | impartiality keeps an inspector off a client | Quality Manager (dina), then Technical Manager | CREATES a test record |
| 73 | audit finding to nonconformity | Quality Manager (dina) → General Manager (mahmoud) | CREATES test records |
| 80 | activity, plan and sales | Inspector (yousef) → Technical Manager → General Manager → Accounts | CREATES a daily activity (optional) |

### ترتيب البروفة المقترح
1. **بروفة قراءة فقط** (مفيش أي تغيير): سلايدات 14 و21 و45 و53 و59.
2. **بروفة الديمو الرئيسي** A→D (سلايدات 36 إلى 40). بتستهلك IR-2026-00003، فللتسجيل الفعلي اطلب Re-inspection جديد من البوابة.
3. **المرحلة 6** (سلايدات 65 و66).
4. **المرحلة 7** (سلايد 73 وبعده 72) عشان أرقام مراجعة الإدارة تبان.
5. **المرحلة 8** (سلايد 80) في الآخر عشان الفاتورة والنشاط يظهروا.
6. بروفة كاملة بالتوقيت، وبعدين التسجيل.

> قاعدتك إن بيانات الاختبار ما تتمسحش: كل بروفة هتسيب سجلات. ده مقصود، بس قلل التكرار.

### لو حاجة ما اشتغلتش أثناء التسجيل
| المشكلة | السبب الغالب | البديل |
|---|---|---|
| الإيميل ما وصلش | worker أو Redis واقفين، أو Gmail | ورّي Email Queue |
| مفيش زرار Start Job في Inspector Today | الشغل بتاريخ بكرة | Job Order ← Full form ← Start Job (أزرار القائمة هتظهر بس يوم الشغل)، أو JO-2026-00004 من 15 ديسمبر |
| المفتش مش في القائمة | تصريح/أجازة/تعارض | اشرحها كقاعدة واختار Yousef |
| QR ما بيفتحش من الموبايل | العنوان محلي | افتح اللينك في المتصفح |
| Approve مش ظاهر | إنت اللي راجعت أو فحصت | ادخل بمعتمد تاني |

## 6. ملاحظات أمان
- ما تستخدمش بيانات إنتاج؛ السيرفر ده اختبار.
- الخطوات المكتوب عليها CREATES أو IRREVERSIBLE بتكتب في قاعدة البيانات.
- ما تدوسش Withdraw أو Cancel على بيانات الديمو الموجودة.
- كلمات السر ما تظهرش على الشاشة (بلاش Show Password وإنت بتسجل).

---

# السلايدات واحد واحد


---

## Introduction

### Slide 1: Inspection Management System

System walkthrough, technical learning and live demonstration

- Custom app "inspection" on Frappe v16, ERPNext v16 and Frappe HR
- Scope: Phases 0 to 8 (including 2b) · Phase 9 is on hold
- Verified against the code and the test site on 13 December 2026


**أ. هتقول إيه**

أهلاً بحضراتكم. هنعرض النهارده نظام إدارة الفحص اللي اتبنى على ERPNext، من أول طلب العميل لحد الشهادة والفاتورة، ومعاه الجودة والكفاءة والخطط. هنشرح كل جزء وبعدين نجربه قدامكم على السيستم.


**ب. محتاج تفهم**

النظام Custom App اسمه inspection فوق Frappe Framework. معنى كده إننا ما عدلناش في كود ERPNext نفسه؛ كل شغلنا في app منفصل في apps/inspection. ده بيخلي التحديثات آمنة وبيخلي الكود يتنقل لأي سيرفر.


**ج. هتعرض إيه**

مفيش ديمو في السلايد ده. افتح قبل التسجيل المتصفحات لكل دور (راجع سلايد خطة التسجيل).


**د. النتيجة المتوقعة**

العميل يفهم إن العرض عملي على السيستم، مش كلام بس.


**هـ. أسئلة محتملة**

- س: هو ده ERPNext ولا سيستم تاني؟
  ج: ERPNext وFrappe HR زي ما هم، ومعاهم App مخصوص للفحص فيه الشاشات والقواعد بتاعتنا.

### Slide 2: What we will cover

| Part | Subject | What you will see |
|---|---|---|
| A | Overview and architecture | Business areas, lifecycle, how the app is built |
| 0 – 1 | Foundations and master data | Sign-off workflow, printing, checklists, authorizations |
| 2 – 2b | Request to certificate | One live job from re-inspection request to invoice |
| 3 | Client portal | Certificates, reports, requests, public verification |
| 4 – 5 | Equipment, purchasing, people | Calibration, approved suppliers, qualification |
| 6 – 7 | Quality management | Documents, complaints, audits, risk, impartiality |
| 8 | Plans and performance | Plan breakdown, daily activity, sales and profit |
| End | Full picture and open items | End-to-end story, limitations, what is next |


**أ. هتقول إيه**

هنمشي بالترتيب ده. أول نص ساعة على قلب الشغل، وهو من الطلب للشهادة، وبعدين الإدارات اللي بتسند الشغل ده.


**ب. محتاج تفهم**

ترتيب المراحل هو ترتيب الاعتماد: كل مرحلة بتستخدم اللي قبلها. مثلاً الجدولة (مرحلة 2) بتعتمد على تصاريح المفتشين (مرحلة 1 و5) وعلى معايرة الأجهزة (مرحلة 4).


**ج. هتعرض إيه**

مفيش.


**هـ. أسئلة محتملة**

- س: فين المرحلة 9؟
  ج: متأجلة بقرار وما اتبنتش. هنذكرها في الآخر بس.

### Slide 3: What the system does

One system for an ISO/IEC 17020 inspection body, from the client’s call to the certificate, with the evidence an auditor asks for.

- **The problem:** Requests get lost between sales and technical; certificates are late; inspectors are double-booked; instruments are used out of calibration; signatures are on paper.
- **Who uses it:** Sales, Technical Manager, inspectors, reviewer and approver, Quality, HR, Purchasing, Accounts, General Manager, and the client on a portal.
- **Why a dedicated solution:** ERPNext covers selling, buying, accounts and HR. It has no checklists, certificates, inspector authorization, impartiality or corrective actions. The app adds them.


**أ. هتقول إيه**

المشكلة اللي بنحلها إن الشغل كان متفرق: طلب في تليفون، وشهادة في Word، وتوقيعات على ورق. دلوقتي كل حاجة في مكان واحد ومترابطة، وأي مراجع أيزو يقدر يشوف مين عمل إيه وإمتى.


**ب. محتاج تفهم**

ISO/IEC 17020:2012 هو معيار جهات التفتيش (inspection bodies). أهم حاجة فيه: الحياد، كفاءة المفتشين، سلامة الأجهزة، التحكم في الوثائق، والشكاوى. كل واحدة من دول ليها شاشة وقاعدة في النظام.


**ج. هتعرض إيه**

مفيش.


**هـ. أسئلة محتملة**

- س: هل النظام بيضمن إننا ناخد الاعتماد؟
  ج: لأ. النظام بيساعد ويحتفظ بالأدلة، لكن الاعتماد بيعتمد على تطبيق الشغل نفسه وجهة الاعتماد.

### Slide 4: Business architecture

Six operational areas share the same records

- **Inspection operations:** Request, scope, schedule, checklist, review, certificate (Phases 2, 2b)
- **Customers and equipment:** Customers, projects, sites, client equipment, portal (Phases 1, 3)
- **Technical management:** Methods, standards, checklists, instruments, suppliers, capability (Phases 1, 4)
- **People and competence:** Hiring, training, qualification, authorization (Phases 1, 5)
- **Quality management:** Documents, complaints, CAPA, audits, risk, impartiality (Phases 6, 7)
- **Management and reporting:** Plans, daily activity, sales, profit, dashboard (Phase 8)


**أ. هتقول إيه**

دي الصورة الكبيرة: ست مناطق شغل، وكلهم بيقروا ويكتبوا في نفس قاعدة البيانات. عشان كده تصريح المفتش اللي الموارد البشرية بتتابعه هو نفسه اللي بيمنع جدولته.


**ب. محتاج تفهم**

المهم تقدر تشرح الربط: Client Equipment بتتقري من الطلب والبوابة والشهادة. Inspector Authorization بتتقري من الجدولة. Asset (الجهاز) بيتقري من أمر الشغل. ده اللي بيفرق النظام عن ملفات Excel.


**ج. هتعرض إيه**

مفيش.

### Slide 5: The complete lifecycle

Request → Technical scope → Quotation → LPO and Sales Order → Schedule → Inspect → Review and approve → Certificate or report → Invoice

- Competence (P5): gates scheduling
- Equipment and calibration (P4): gates scheduling
- Impartiality and conflicts (P7): gates scheduling
- Documents and checklists (P1, P6): drive the inspection
- Complaints and CAPA (P6): follow the certificate
- Plans and sales reports (P8): measure invoices and activity


**أ. هتقول إيه**

الخط اللي فوق هو دورة الفلوس: من الطلب للفاتورة. واللي تحت هو اللي بيحمي الدورة دي: كفاءة، وأجهزة، وحياد، ووثائق، وشكاوى، وخطط.


**ب. محتاج تفهم**

ركز على كلمة gates: يعني بتمنع. الجدولة هي نقطة التفتيش الأساسية: InspectionWorkOrder.before_submit بيتأكد من الأقدمية الزمنية، وحالة الموظف، والأجازة، والتعارض، والتصريح، والنوع C، والحجز المزدوج، وحالة الأجهزة.


**ج. هتعرض إيه**

مفيش. ارجع للسلايد ده في الآخر وإنت بتلخص.


**هـ. أسئلة محتملة**

- س: إيه اللي يحصل لو شرط من دول ما اتحققش؟
  ج: أمر الشغل ما يتعملش أصلاً، ورسالة بتقول السبب. مفيش تحذير بيتعدى.

### Slide 6: Technology and application architecture

- **Users:** Desk (staff) · Inspector Today and My Approvals pages · /client portal · /verify-certificate (public)
- **Custom app: inspection:** 99 DocTypes (44 child tables) · Python controllers and JavaScript · 14 workflows · 13 reports · 3 pages · 3 print formats · daily and hourly jobs
- **Extensions of standard DocTypes:** Custom fields in inspection/custom/*.json · hooks in doctype_triggers/
- **ERPNext and Frappe HR:** Customer, Quotation, Sales Order, Sales Invoice, Asset, Supplier, Material Request, Purchase Order · Employee, Training, Leave, Appraisal
- **Frappe Framework:** Users and roles · permissions · workflow engine · scheduler · print · e-mail · MariaDB and Redis


**أ. هتقول إيه**

النظام طبقات. تحت خالص Frappe وهو الإطار، وفوقه ERPNext وHR، وفوقهم التطبيق بتاعنا. ما غيرناش سطر في كود ERPNext.


**ب. محتاج تفهم**

أربع طرق ضفنا بيها: (1) DocTypes جديدة في inspection/inspection/doctype. (2) Custom Fields على شاشات ERPNext في inspection/custom، وبتتزامن مع migrate. (3) Hooks في hooks.py تحت doc_events بتنادي كود في doctype_triggers. (4) install.py بيعمل الأدوار والـ workflows بعد كل migrate من غير ما يدوس على تعديلات المستخدم.


**ج. هتعرض إيه**

لو حبيت توري الكود للمهندسين: افتح apps/inspection/inspection/hooks.py.


**هـ. أسئلة محتملة**

- س: لو ERPNext اتحدث، الشغل يضيع؟
  ج: لأ، لأن كله في app منفصل. لكن لازم نختبر بعد أي تحديث كبير، وعندنا اختبارات آلية لده.
- س: إيه عدد الـ DocTypes ده؟ كتير
  ج: منهم 44 child table (جداول جوه شاشات). الشاشات المستقلة حوالي 55.

### Slide 7: Five terms used in this presentation

| Term | Plain meaning | Example in this system |
|---|---|---|
| DocType | A kind of record: its fields, screen and database table | Inspection Request, Client Equipment |
| Controller | Python code of a DocType that runs on save or submit | inspection_work_order.py refuses an unauthorized inspector |
| Hook | Our code attached to a standard document, without editing it | Sales Order submit marks the request Ordered |
| Workflow | States, allowed actions and who may take them | Draft → Inspected → Reviewed → Approved |
| Scheduled job | Code the server runs daily or hourly by itself | Expire certificates; flag late reports |


**أ. هتقول إيه**

قبل ما نبدأ، خمس كلمات هتتكرر. DocType يعني نوع مستند. Controller هو العقل بتاعه. Hook طريقة نربط بيها كودنا بشاشة من ERPNext. Workflow خطوات الاعتماد. وScheduled job شغل السيستم بيعمله لوحده.


**ب. محتاج تفهم**

Controller: كلاس Python بيورث Document. أشهر الأحداث: validate (كل حفظ)، before_submit (قبل الاعتماد)، on_submit (بعده)، on_cancel. Submit معناها المستند اتقفل (docstatus=1) وما يتعدلش؛ التصحيح بـ Cancel ثم Amend. Whitelisted method يعني دالة ينفع المتصفح يناديها (@frappe.whitelist).


**ج. هتعرض إيه**

مفيش.


**هـ. أسئلة محتملة**

- س: ليه Hook ومش تعديل في ERPNext؟
  ج: عشان أي تحديث لـ ERPNext ما يمسحش شغلنا، وعشان منطقنا يبقى في مكان واحد نقدر نختبره.

### Slide 8: Roles and the demo users on the test site

| Role | Does | Demo user (test data) |
|---|---|---|
| Sales User | Requests, quotations, client acceptance | omar.haddad |
| Technical Manager | Scope, scheduling, approval, calibration | khaled.mansour |
| Senior Inspection Engineer | Writes checklists; reviews records | rania.fawzi |
| Inspector | Site work from the phone | karim.adel, yousef.nabil |
| Quality Manager | Documents, complaints, audits, risk | dina.farouk |
| General Manager | Authorizations, plans, purchases | mahmoud.saleh |
| Accounts / HR / Purchasing | Invoices; people; suppliers | hala.mostafa, salma.hussein, tamer.adel |
| Inspection Client (portal) | Sees only their own data | procurement@alnoor-cement.example |

Staff e-mail addresses end in @nds-inspection.example. These are test accounts, not real people’s mailboxes.


**أ. هتقول إيه**

كل واحد ليه دور، والدور بيحدد يشوف إيه ويعمل إيه. وأهم قاعدة: اللي فحص، واللي راجع، واللي اعتمد تلات أشخاص مختلفين.


**ب. محتاج تفهم**

الأدوار بيعملها install.py (ROLES): General Manager, Technical Manager, Quality Manager, Senior Inspection Engineer, Inspector, Admin Officer, Internal Auditor, Inspection Client, Subcontractor. أدوار المبيعات والحسابات والمشتريات والـ HR جاية من ERPNext وHRMS. الصلاحيات في JSON كل DocType، والانتقالات في الـ Workflow.


**ج. هتعرض إيه**

للدخول بأي user من غير باسورد: وإنت داخل Administrator افتح User ثم Impersonate. أو من التيرمنال: bench --site inspection.erpnext.cloud browse --user <email> (شغال لأن developer_mode مفتوح).


**د. النتيجة المتوقعة**

كل متصفح/بروفايل فاتح بدور مختلف.


**هـ. أسئلة محتملة**

- س: مين يقدر يضيف مستخدم أو يغير دور؟
  ج: System Manager.

### Slide 9: Recording plan and prerequisites

| Before recording | Why |
|---|---|
| bench is running (web, workers, Redis) | E-mails and background jobs need the workers |
| One browser profile per role, language English | No logging out on camera |
| Inspection Settings: Minimum Scheduling Lead = 0 (restore to 1 after) | Inspector Today offers Start only for jobs dated today or earlier |
| Holiday List in Inspection Settings (set on the test site) | Fridays and Saturdays only: add the public holidays |
| Upload signature images for the reviewer and approver | Certificates print an empty signature column now |
| Contact Email on the demo request = a mailbox you control | Approval sends a real e-mail |
| Do not open: procedures “ssss”, customer “Tony Stark”, gs-* users | Old trial data, not for a client |


**أ. هتقول إيه**

السلايد ده ليك إنت مش للعميل. اعمله Hide لو هتعرض الملف نفسه.


**ب. محتاج تفهم**

السبب في تغيير Lead: get_schedule_defaults بيقترح بكرة، وinspector_today.js بيدي الأزرار بس للشغل اللي تاريخه النهارده (is_today). والبديل لو مش عايز تغير الإعداد: سجّل فيديو الفحص يوم 15 ديسمبر أو بعده على أمر الشغل الموجود JO-2026-00004 (Karim).


**ج. هتعرض إيه**

نفّذ الجدول قبل ما تدوس Record. أي تغيير في الإعدادات ارجّعه بعد التسجيل.


**د. النتيجة المتوقعة**

ديمو من غير مفاجآت.


**هـ. أسئلة محتملة**

- س: ليه الإيميل هيتبعت بجد؟
  ج: لأن Email Account «Inspection Certificates» شغال على Gmail شخصي. العناوين .example وهمية وهترجع bounce.

---

## Phase 0 · Foundations

### Slide 10: Phase 0 — Foundations

- Purpose: The rules every screen follows: who does what, who signs, and how paper looks.
- Problem: Paper signatures are slow, it is hard to prove who approved and when, and work stops when a manager is away.
- Connects: Gives Phase 1 its sign-off for procedures, checklists and authorizations.


**أ. هتقول إيه**

أول مرحلة هي الأساس: الأدوار، والترقيم، ودورة الاعتماد، والتوقيعات، والتفويض، والطباعة.


**ب. محتاج تفهم**

القواعد دي اتعملت مرة واحدة بطريقة generic، وأي DocType فيه جدول Approval Signature وعليه Workflow بياخدها تلقائي.


**ج. هتعرض إيه**

مفيش.

### Slide 11: Draft → Preparation → Review → Approval

1. **Draft**: Author writes and edits
2. **Prepared**: Author signs (first signature)
3. **Reviewed**: A second person signs
4. **Approved**: A third person signs; record is locked

- No step can be skipped
- Signed content is locked; “Send Back” returns it to Draft and voids the signatures
- After approval, a correction is a formal Amend or a new version
- Each document type has its own actions, roles and state names


**أ. هتقول إيه**

أي مستند مهم بيمشي في خطوات، وكل خطوة حد معين يقدر يعملها. لو حد حاول ينط خطوة السيستم بيرفض.


**ب. محتاج تفهم**

الـ Workflow بيحدد الحالات والانتقالات، بس إحنا ضفنا طبقة حماية في approval_signature.py (دالة stamp على كل المستندات بـ hook "*"): بتمنع submit أو تغيير state من غير action، وبتقفل المحتوى بعد أول توقيع، وبتمسح أي صفوف توقيع جاية من المتصفح وتكتب الصف بنفسها.


**ج. هتعرض إيه**

هنوريه في الديمو.


**هـ. أسئلة محتملة**

- س: ممكن Administrator يعدل توقيع؟
  ج: من الشاشة لأ: صفوف التوقيع السيرفر بس اللي بيكتبها. أي حد معاه صلاحية على قاعدة البيانات نفسها ده موضوع أمن سيرفر مش تطبيق.

### Slide 12: How it is implemented

| Feature | Where | What it does |
|---|---|---|
| Roles and numbering | install.py · autoname in each DocType | Creates roles; numbers cannot be typed |
| Signatures | doctype/approval_signature/approval_signature.py | One server-written row per transition |
| Signature image | User.signature_image · doctype_triggers/core/user/user.py | Removes white background and crops |
| Delegation | doctype/approval_delegation/ | Lends an approver role for set dates; signs “on behalf of” |
| Bilingual print | print_format/ · templates/print/control_box.html | Form code, issue / revision, page number |
| Audit trail | Frappe track changes (Activity on the form) | Who changed what and when |


**أ. هتقول إيه**

ده اللي ورا الكواليس. الجزء اللي كتبناه بنفسنا هو التوقيع والتفويض والطباعة، والباقي من إمكانيات Frappe.


**ب. محتاج تفهم**

stamp(): (1) بيدور على Table field من نوع Approval Signature. (2) بيرجع الصفوف القديمة. (3) لو الحالة اتغيرت، _authorise بيلاقي Transition مسموح للـ role، ويمنع self approval، ولو الدور متفوض بيتأكد من المدة ونوع المستند. (4) بيكتب الاسم والوظيفة والوقت وصورة التوقيع. التفويض نفسه بيدي الـ role للنائب وبيشيله بعد المدة بـ scheduled job اسمه sync_all_delegations.


**ج. هتعرض إيه**

مفيش.


**هـ. أسئلة محتملة**

- س: التوقيع ده إلكتروني قانوني؟
  ج: ده توقيع داخلي (مين ومتى)، مش توقيع رقمي معتمد. القرار إنه كفاية حالياً.

### Slide 13: Printed output: controlled, bilingual and signed

_Screenshot: cert_print_

- Control box: form code, issue / revision, date, page
- Arabic and English on the same sheet
- QR code for public verification
- Signature table: step, name, designation, date and time
- Signature images appear once each signer uploads one


**أ. هتقول إيه**

ده شكل الورقة المطبوعة. فوق صندوق التحكم بالكود والإصدار، وتحت جدول التوقيعات بأسماء اللي فحص وراجع واعتمد.


**ب. محتاج تفهم**

الـ Print Format اسمه Inspection Certificate وبيستخدم control_box.html. PDF بيتولد بـ Chromium (pdf_generator = chrome) عشان العربي. رقم الصفحة بيبان في الـ PDF مش في معاينة المتصفح.


**ج. هتعرض إيه**

افتح CERT-2026-00001 ثم Print ثم PDF.


**د. النتيجة المتوقعة**

PDF عربي وإنجليزي بصندوق التحكم.


**هـ. أسئلة محتملة**

- س: نقدر نغير شكل الشهادة؟
  ج: أيوه، ده Print Format ويتعدل من غير ما يأثر على البيانات.

### Slide 14: LIVE DEMO: signatures, locking and printing

**LIVE DEMO** · READ ONLY

- **الدور:** Technical Manager (khaled.mansour)
- **المسار:** Inspection › Behind the Scenes › Inspection Record › INR-2026-00001
- **المتطلبات:** Existing approved record; nothing is created

| # | Action | Expected |
|---|---|---|
| 1 | Open INR-2026-00001 | Status Approved; fields are read only |
| 2 | Open the Approvals table | Inspected, Reviewed, Approved: three different names with times |
| 3 | Open the Actions menu | Only the actions this role may still take (Withdraw) |
| 4 | Scroll to Activity | History of changes by user |
| 5 | Behind the Scenes › Approval Delegation | Delegator, delegate, role, from and to dates |
| 6 | Open CERT-2026-00001 › Print | Bilingual certificate with control box |

- **Result:** Approval is provable and the signed content cannot be edited.
- **Watch for:** Three different signers. Do not press Withdraw.


**أ. هتقول إيه**

هنفتح سجل فحص معتمد ونشوف مين وقّع، وإن المستند مقفول، وإزاي بيتطبع.


**ب. محتاج تفهم**

الحقول read only لأن docstatus = 1. زرار Withdraw هو Cancel للسجل، وبيخلي الشهادة Withdrawn (on_cancel في inspection_record.py). عشان كده ما تدوسش عليه.


**ج. هتعرض إيه**

الخطوات اللي في الجدول. لو عايز توري رفض انتقال، استنى الديمو الرئيسي: بعد ما Rania تعمل Review مش هيظهر لها Approve.


**د. النتيجة المتوقعة**

مفيش أي حفظ.


**هـ. أسئلة محتملة**

- س: لو المدير الفني مسافر؟
  ج: المدير الفني نفسه بيعمل Approval Delegation لمدة محددة، والتوقيع يتكتب فيه نيابة عنه.
- س: النائب يقدر يعتمد شغل كتبه المفوِّض؟
  ج: لأ، ممنوع.

### Slide 15: What the system permits and refuses

**Permits**
- Move one step at a time, by the role that owns the step
- Send back to Draft to correct before approval
- Lend an approver role for a fixed period
- Show the delegator on the signature

**Refuses**
- Approving before review, or changing state by plain save
- Editing content after it has been signed
- Approving your own document
- Delegating administrative roles, or delegating from Administrator

Next: the master data that a job picks from. Procedures and checklists use this same sign-off.


**أ. هتقول إيه**

خلاصة المرحلة: السيستم هو اللي بيحرس خط الاعتماد، مش الأشخاص.


**ب. محتاج تفهم**

كل قاعدة ليها test في tests/test_phase0.py، مثلاً wrong_order_and_wrong_role_are_refused وsigned_content_is_locked.


**ج. هتعرض إيه**

مفيش.


**هـ. أسئلة محتملة**

- س: إزاي أثبت للمراجع إن القاعدة شغالة؟
  ج: بالديمو، وبالاختبارات الآلية، وبسجل الـ Activity على المستند.

---

## Phase 1 · Master data

### Slide 16: Phase 1 — Inspection Master Data

- Purpose: Every list a job order picks from, so a new equipment type needs no programmer.
- Problem: Inspectors used different checklists, client equipment data was scattered, and it was unclear who may inspect what.
- Connects: Phase 2 reads these records to build quotations, job orders and checklists.


**أ. هتقول إيه**

المرحلة دي هي قاموس الشغل: أنواع المعدات، الطرق، المعايير، قوائم الفحص، معدات العملاء، أجهزتنا، وتصاريح المفتشين.


**ب. محتاج تفهم**

لو البيانات دي غلط، كل اللي بعدها غلط. عشان كده قوائم الفحص والإجراءات ليها اعتماد وإصدارات.


**ج. هتعرض إيه**

مفيش.

### Slide 17: How the records relate

1. **Equipment Type**: Category, attributes, service item, certificate period
2. **Reference Standard**: Acceptance criteria: min, max, unit
3. **Inspection Method**: Standard, equipment types, instrument category
4. **Checklist Template**: Items and limits; approved and versioned
5. **Client Equipment**: Serial, site, history
6. **Inspector Authorization**: Who may inspect which type, until when

- Picking client equipment brings its type; the type brings the service item and the current approved checklist
- Measured items copy their limits from the standard into the template
- The inspection method is filled from the checklist of the equipment type and can be changed


**أ. هتقول إيه**

الفكرة إنك بتعرّف نوع المعدة مرة، وبعد كده النظام يعرف قائمة الفحص والحدود والخدمة المحاسبية لوحده.


**ب. محتاج تفهم**

مهم جداً تبقى دقيق هنا: التلقائي فعلاً هو equipment_type من Client Equipment، وservice_item من Equipment Type، وقائمة الفحص المعتمدة الحالية (get_current_template)، وحدود القياس (fill_limits في القالب). وكمان طريقة الفحص (inspection_method) بتتملى من قالب قائمة الفحص المعتمد (template_method) ولو اخترت غيرها بإيدك بتفضل زي ما هي. والمعيار بييجي من خلال بنود القالب.


**ج. هتعرض إيه**

في الديمو: اختار معدة في طلب وشوف النوع بيتملى.


**هـ. أسئلة محتملة**

- س: يعني لازم أختار طريقة الفحص بإيدي؟
  ج: لأ، بتتملى من قالب الفحص بتاع نوع المعدة لو القالب فيه طريقة، وتقدر تغيرها.

### Slide 18: Main records and what controls them

| DocType | Key fields | Rule in code |
|---|---|---|
| Customer (standard) | Projects table (custom field) | Project code unique across customers |
| Address (standard) | Type Site, projects | Only the customer’s active projects |
| Client Equipment | customer, type, serial, next inspection | Serial unique per customer |
| Inspection Checklist Template | items, version, is_current | Approved current version only; limits checked |
| Inspector Competency | accreditation body, expiry, type | Basis of an authorization |
| Inspector Authorization | scope rows, valid from / to | Cannot outlast the competency |
| Asset (standard) | service and calibration status | Status computed from the expiry date |


**أ. هتقول إيه**

دول أهم الشاشات. لاحظ إن العميل والعنوان والأصل شاشات ERPNext الأصلية، وإحنا ضفنا عليها حقول.


**ب. محتاج تفهم**

Custom fields في inspection/custom/customer.json وaddress.json وasset.json. الكود في doctype_triggers/selling/customer وcontacts/address وassets/asset. versioning.py مسؤول عن الإصدارات: set_version وmake_current وrequire_approved.


**ج. هتعرض إيه**

مفيش.


**هـ. أسئلة محتملة**

- س: ليه Asset مش DocType جديد للأجهزة؟
  ج: عشان نستفيد من دورة الأصول والمحاسبة في ERPNext وما نسجلش الجهاز مرتين.

### Slide 19: Standard and method: where limits come from

_Screenshot: standard, method_

- Reference Standard holds acceptance criteria (BS-7121: hook throat opening 0–5 %, wire rope 0–10 %)
- Inspection Method VPL links the standard and the equipment types
- “Required test equipment” is enforced: no job order without an instrument of each listed category


**أ. هتقول إيه**

المعيار المرجعي فيه حدود القبول. الونش لو فتحة الخطاف زادت عن 5% يبقى غير آمن، والرقم ده جاي من هنا.


**ب. محتاج تفهم**

Reference Standard فيه child table اسمه Acceptance Criterion. Inspection Method فيه equipment_types وtest_equipment_categories. الحقل الأخير إلزامي: validate_required_equipment في أمر الشغل بيرفض الاعتماد لو مفيش جهاز من كل فئة مكتوبة في الطريقة (مثلاً VLT محتاجة Load Cell).


**ج. هتعرض إيه**

Setup › Reference Standard › BS-7121، وبعدين Inspection Method › VPL.


**د. النتيجة المتوقعة**

يظهر جدول الحدود.


**هـ. أسئلة محتملة**

- س: لو المعيار اتغير، الشهادات القديمة تتغير؟
  ج: لأ. الحدود اتنسخت في القالب ثم في سجل الفحص وقت إنشائه.

### Slide 20: Checklist template: approved and versioned

_Screenshot: template_

- Four result types: Pass/Fail/N/A, Measured Value, Condition A–D, Text
- Mandatory and “requires photo” per item
- Approved version is locked; “New Version” makes v2
- A scheduled job keeps the version it was given


**أ. هتقول إيه**

دي قائمة الفحص اللي المفتش هيشوفها على الموبايل. كل بند له نوع نتيجة، وممكن يكون إجباري أو محتاج صورة.


**ب. محتاج تفهم**

أمر الشغل بيربط checklist_template لكل صف في set_templates أثناء الحفظ كمسودة، وبيتثبت مع الـ Submit. السجل بينسخ البنود من القالب (load_template)، فحتى لو صدر إصدار 2 بعدين، الشغل القديم فاضل على إصدار 1.


**ج. هتعرض إيه**

Setup › Inspection Checklist Template › CL-EOT-v1. ورّي زرار New Version من غير ما تدوس.


**د. النتيجة المتوقعة**

القالب Approved وغير قابل للتعديل.


**هـ. أسئلة محتملة**

- س: ليه مش بنعدل القالب على طول؟
  ج: عشان أي شهادة قديمة تفضل مربوطة بالبنود اللي اتفحصت بيها فعلاً.

### Slide 21: LIVE DEMO: from equipment type to authorization

**LIVE DEMO** · READ ONLY

- **الدور:** Technical Manager (khaled.mansour)
- **المسار:** Inspection › Setup, then Customers and Equipment
- **المتطلبات:** Existing records EOT, BS-7121, CL-EOT-v1, CEQ-00003

| # | Action | Expected |
|---|---|---|
| 1 | Equipment Type › EOT | Attributes, service item SVC-CRANE-INSP, 12 months |
| 2 | Reference Standard › BS-7121 | Limits for the measured checks |
| 3 | Checklist Template › CL-EOT-v1 | Six checks, one needs a photo |
| 4 | Client Equipment › CEQ-00003 | EOT-02, serial DEM-2019-4472, last inspection, who worked on it |
| 5 | Inspector Authorization › IAUTH-2026-00004 | Scope, validity, two signatures |
| 6 | People › Competency Matrix | A = authorized per inspector and type |

- **Result:** Selecting this crane in a request is enough to find its service, checklist and eligible inspectors.
- **Watch for:** A new equipment type is data only, no code.


**أ. هتقول إيه**

هنمشي من نوع المعدة لحد المفتش المصرح له. ده نفس المسار اللي السيستم بيمشيه لوحده وقت الجدولة.


**ب. محتاج تفهم**

تقارير Competency Matrix وQualified Inspectors بتعرض كل المفتشين للمدير الفني والمدير العام ومدير الجودة (عمود الموظف نص عادي، فصلاحيات الموظف من HRMS ما بتخفيش صفوف).


**ج. هتعرض إيه**

الخطوات في الجدول. وريه جدول Who Worked On It في المعدة لأنه أساس قاعدة النوع C.


**د. النتيجة المتوقعة**

كل الشاشات بتفتح ببياناتها.


**هـ. أسئلة محتملة**

- س: لو ضفنا نوع جديد زي وعاء ضغط؟
  ج: Equipment Type ثم Standard ثم Method ثم Procedure ثم Checklist Template باعتماده. كله من الشاشات.

### Slide 22: Version control and master data rules

**Permits**
- Add equipment types, attributes, standards and checklists from the screens
- Make a new version of a procedure or checklist
- Rename a code; linked records follow

**Refuses**
- Using a procedure or checklist that is not approved
- Duplicate check items, or a measured item without limits
- An authorization that outlasts its competency
- A second equipment with the same serial for one customer

Next: the request-to-certificate cycle that consumes all of this.


**أ. هتقول إيه**

أهم نقطة هنا: أمر الشغل بيفضل على نسخة القائمة اللي بدأ بيها.


**ب. محتاج تفهم**

الاختبارات: only_the_approved_current_version_is_used وtemplate_refuses_wrong_entries وauthorization_cannot_outlast_the_competency في test_phase1.py.


**ج. هتعرض إيه**

مفيش.


**هـ. أسئلة محتملة**

- س: مين يقدر يعدل البيانات الأساسية؟
  ج: المدير الفني ومدير الجودة ومدير النظام. المفتش قراءة بس.

---

## Phase 2 · Request to certificate

### Slide 23: Phase 2 — Request to Certificate

- Purpose: The core of the business: from the client’s call to the certificate and the invoice.
- Problem: Requests got lost between sales and technical, certificates were late, inspectors were double-booked and instruments could be out of calibration.
- Connects: Phase 2b then puts the daily work of this cycle on three screens.


**أ. هتقول إيه**

دي أهم مرحلة: دي اللي بتجيب الفلوس. هنشرحها الأول، وبعدين ننفذها كلها live على طلب واحد.


**ب. محتاج تفهم**

ثلاثة DocTypes أساسية: Inspection Request (الطلب)، Inspection Work Order (أمر الشغل، وظاهر للمستخدم باسم Job Order)، Inspection Record (قائمة الفحص المملوءة)، والنتيجة Inspection Certificate. ومعاهم Quotation وSales Order وSales Invoice من ERPNext.


**ج. هتعرض إيه**

مفيش.

### Slide 24: The business cycle

1. **Request**: Sales
2. **Scope**: Technical Manager
3. **Quotation**: Sales
4. **LPO → Sales Order**: Sales
5. **Job Order**: Technical Manager
6. **Inspection Record**: Inspector
7. **Review → Approve**: Senior Eng. → Tech. Manager
8. **Certificate / Report**: System + e-mail
9. **Invoice**: Accounts

- Request statuses: Draft → Technical Review → Service Order → Quoted → Ordered → Scheduled → Certified → Invoiced
- No job order without the client’s LPO; no invoice before every record is approved


**أ. هتقول إيه**

تسع خطوات، وكل خطوة ليها صاحب. الطلب نفسه حالته بتتحرك لوحدها مع كل خطوة.


**ب. محتاج تفهم**

في الطلب حقلين شكلهم متشابه: workflow_state (آخره Service Order لأن الـ workflow بيقف عنده) وstatus (بيكمل لحد Invoiced). عشان كده هتلاقي البادج فوق مكتوب Service Order والشريط واصل Invoiced. الـ hooks اللي بتحدث status: quotation.on_submit وsales_order.on_submit وsales_invoice.on_submit، وكمان on_submit لأمر الشغل وupdate_reported.


**ج. هتعرض إيه**

مفيش.


**هـ. أسئلة محتملة**

- س: ليه البادج مكتوب Service Order والطلب متفوتر؟
  ج: دي حالة دورة الاعتماد. مرحلة الشغل الفعلية في حقل Status وشريط Progress.

### Slide 25: Inspector, reviewer, approver: three different people

The separation is enforced on the server, not by convention.

- **Inspector:** Must be on the job order team. Fills the checklist, photos and findings, then “Send for Review”.
- **Reviewer:** Senior Inspection Engineer or Technical Manager. Cannot be the inspector.
- **Approver:** Technical Manager or General Manager. Cannot be the inspector or the reviewer.


**أ. هتقول إيه**

القاعدة دي من صميم الأيزو: محدش يعتمد شغل نفسه. حتى المدير الفني لو راجع، ما يقدرش يعتمد نفس السجل.


**ب. محتاج تفهم**

check_signers() بتشتغل وقت تغيير الحالة لـ Reviewed أو Approved: بتقارن المستخدم الحالي بـ user_id بتاع الموظف المفتش، وبتقارن المعتمد بأسماء اللي عملوا خطوة Reviewed في جدول التوقيعات (اللي مش ملغية). ودي فوق صلاحيات الـ workflow.


**ج. هتعرض إيه**

في الديمو: Rania تعمل Review ومش هيبقى عندها Approve.


**هـ. أسئلة محتملة**

- س: لو شركة صغيرة ومفيش تلاتة؟
  ج: لازم تلاتة. ده قرار متاخد (BR-P2) ومتنفذ.

### Slide 26: Request, technical scope, quotation, LPO

**Request and scope**
- Sales records customer, site and equipment rows
- Each row: client equipment or a type with quantity
- Technical Manager must set the inspection type on every row
- Capability review is checked at “Approve Scope”
- After approval the request is a locked service order

**Quotation and order**
- Generated from the service order: one line per row
- Validity from Inspection Settings; VAT template is mandatory
- New versions by Amend
- “Client Accepted” takes LPO number, date and copy
- Sales Order is created and submitted automatically


**أ. هتقول إيه**

المبيعات بتسجل، والمدير الفني بيحدد النطاق، وبعدين العرض بيطلع لوحده من غير ما حد يكتب البنود تاني.


**ب. محتاج تفهم**

make_quotation في inspection_request.py بيبني Quotation من صفوف الطلب، وبياخد valid_till من quotation_validity_days والضريبة من vat_template. hook في doctype_triggers/selling/quotation بيرفض عرض من غير صلاحية أو ضريبة. accept_quotation بيستخدم make_sales_order الأصلي بتاع ERPNext، وبيملا po_no وpo_date، وhook الـ Sales Order بيرفض من غيرهم.


**ج. هتعرض إيه**

في الديمو A.


**هـ. أسئلة محتملة**

- س: السعر بييجي منين؟
  ج: من صف الطلب (rate). طلبات البوابة بتيجي من غير سعر، فالمبيعات لازم تكتبه قبل العرض.
- س: الضريبة 15% ثابتة؟
  ج: من قالب الضريبة في Inspection Settings.

### Slide 27: Scheduling: what is checked before a job order exists

| Check | Refused when | Comes from |
|---|---|---|
| Commercial | Request not approved or no Sales Order | Phase 2 |
| Lead time | Start is earlier than the minimum days | Settings |
| Availability | Left, relieved or on approved leave | Phase 5 |
| Impartiality | Declared relationship with the client; others are suggested | Phase 7 |
| Authorization | No valid authorization for type / method on that date | Phases 1, 5 |
| Independence (type C) | Inspector repaired, maintained or sold this equipment | Phase 4 |
| Double booking | Overlapping scheduled or running job | Phase 2 |
| Instruments | Out of service, calibration ends before the job, restricted, or a category the method requires is missing | Phases 1, 4 |

inspection_work_order.py › before_submit(). The pick list already hides ineligible inspectors.


**أ. هتقول إيه**

دي أقوى نقطة في النظام. قبل ما يتعمل أمر شغل، السيستم بيعمل تمن فحوصات. لو واحد فشل، مفيش حاجة بتتحفظ.


**ب. محتاج تفهم**

before_submit بينادي validate_inspectors وvalidate_test_equipment. schedule_jobs بيجمع الصفوف اللي ليها نفس المفتش والمساعد والميعاد في أمر شغل واحد، ولو أي واحد اترفض الـ request كله بيعمل rollback. is_authorized بيتأكد من التصريح المعتمد + كفاءة سارية. ولو الطريقة طالبة فئة أجهزة (مثلاً Load Cell) لازم جهاز منها يتحدد، وإلا الأمر يترفض.


**ج. هتعرض إيه**

في الديمو B.


**هـ. أسئلة محتملة**

- س: ينفع المدير العام يتخطى الرفض؟
  ج: لأ، مفيش override. لازم تتصلح البيانات (تصريح، معايرة...).
- س: المفتش المساعد بيتفحص برضه؟
  ج: أيوه، كل الفريق.

### Slide 28: Checklist execution and the Safe / Unsafe result

**Computed from the checks**
- Measurement outside limits → Unsafe
- Any “Fail” or condition “D” → Unsafe
- Otherwise Safe
- Mandatory items and required photos block “Send for Review”

**Override by the Technical Manager**
- Only the Technical Manager can change the computed result
- A written reason is required
- Both values are stored: computed_result and result
- Counted in Inspector Performance as “Results Changed by TM”


**أ. هتقول إيه**

المفتش ما بيختارش آمن أو غير آمن. السيستم بيحسبها من البنود. والمدير الفني بس يقدر يغيرها وبسبب مكتوب.


**ب. محتاج تفهم**

inspection_record.py: check_items بيعلم out_of_limits، وset_result بيحسب computed_result. FAILING = {"Fail","D"}. لو result مختلفة عن computed: لازم الدور Technical Manager (أو Administrator) وoverride_reason. الحساب على السيرفر، فالصفحة بتاعة الموبايل ما تقدرش تتلاعب.


**ج. هتعرض إيه**

في الديمو B: اكتب قياس داخل الحدود. ولو عايز توري Unsafe افتح INR-2026-00002.


**هـ. أسئلة محتملة**

- س: لو القياس على الحد بالظبط؟
  ج: داخل الحدود. الرفض لما يبقى أقل من الأدنى أو أكبر من الأقصى.

### Slide 29: Certificate or report, QR and e-mail

**Issued by approval only**
- Safe → CERT-YYYY-##### with validity 1, 3, 6 or 12 months
- Unsafe → RPT-YYYY-##### with no validity
- Nobody can create or edit one by hand
- Updates the client equipment: last, next, current certificate

**After issue**
- PDF e-mailed to the request’s contact (else customer e-mail)
- QR opens /verify-certificate with a random key
- Correction: Withdraw the record, Amend, re-approve; the old one becomes Superseded
- Daily job marks past-date certificates Expired


**أ. هتقول إيه**

أول ما المعتمد يدوس Approve، الشهادة بتتولد وتتبعت للعميل ومعدة العميل بتتحدث، من غير أي خطوة يدوية.


**ب. محتاج تفهم**

InspectionRecord.on_submit ينادي issue() في inspection_certificate.py. validate بترفض أي إنشاء من غير flags.issuing. الإيميل بيتعمل enqueue (محتاج workers)، ولو مفيش حساب إيميل بيكتب comment على الشهادة والاعتماد ما يقفش. verification_key = generate_hash(20).


**ج. هتعرض إيه**

في الديمو C وD.


**هـ. أسئلة محتملة**

- س: لو غلطنا في شهادة صدرت؟
  ج: Withdraw للسجل، Amend، اعتماد من جديد. القديمة تفضل موجودة ومكتوب إنها Superseded.
- س: QR ممكن يتزور؟
  ج: المفتاح عشوائي ومربوط بالسيرفر. اللي يمسح الكود يشوف الحالة الحقيقية من النظام.

### Slide 30: 48 working hours and invoicing

**Report deadline**
- Starts at “Complete Site Visit”
- Counts working hours between the day start and end, skipping holidays
- Hourly job marks late jobs and alerts the Technical Manager
- Report Status: On Time or Late

**Invoice**
- Only after every record on the request is approved
- Built from the Sales Order (ERPNext invoice)
- On submit the request becomes Invoiced
- Cost and profit are stored on the invoice (Phase 8)


**أ. هتقول إيه**

مهلة التقرير النهائي 48 ساعة شغل من ساعة ما المفتش يقفل الزيارة. ولو اتأخر المدير الفني بيتنبه.


**ب. محتاج تفهم**

complete_job يحسب report_due_by بـ add_working_hours (working_hours.py). الإجازات من Holiday List في Inspection Settings أو الخاصة بالشركة. سيرفر الاختبار عليه قائمة Inspection Weekends 2026-2027 (جمعة وسبت بس، والأعياد لسه ما اتضافتش). flag_late_reports في scheduler_events hourly. hook الـ Sales Invoice بيرفض الفاتورة لو status مش Certified.


**ج. هتعرض إيه**

في الديمو C.


**هـ. أسئلة محتملة**

- س: 48 ساعة ولا يومين شغل؟
  ج: ساعات شغل: مع يوم 8 لـ5 يعني حوالي 5 أيام ونص شغل. لو المقصود يومين تقويم لازم نعدل الإعداد أو القاعدة. راجعها مع العميل.

### Slide 31: One record shows the whole job

_Screenshot: ir_invoiced_

- IR-2026-00001: two cranes, one Safe and one Unsafe
- Stage bar, quotation, order, LPO and invoice
- Per machine: job order, record, certificate or report


**أ. هتقول إيه**

من شاشة واحدة تعرف الشغلانة وصلت فين: العرض، أمر البيع، رقم الـ LPO، الفاتورة، ولكل معدة أمر شغلها وسجلها وشهادتها.


**ب. محتاج تفهم**

get_progress() بيجمع البيانات دي، وrender_hub في inspection_request.js بيرسمها. اسم المفتش الرئيسي بيتملى من الموظف في set_lead_inspector، والأوامر القديمة اتملت بـ patch.


**ج. هتعرض إيه**

افتح IR-2026-00001 وورّي الجدول ودوس على لينك الشهادة.

### Slide 32: An unsafe result, as printed

_Screenshot: rpt_print_

- RPT-2026-00001 for crane EOT-02
- Hook throat opening 7.2 % against a limit of 0–5 %
- The failed row is printed in red
- This is the crane we re-inspect in the live demo


**أ. هتقول إيه**

ده تقرير غير آمن حقيقي من بيانات الاختبار: الخطاف فتحته زادت 7.2% والحد 5%. قصتنا في الديمو: العميل غيّر الخطاف وطالب إعادة فحص.


**ب. محتاج تفهم**

نفس الـ Print Format، والفرق في document_type = Report وstatus = Unsafe ومفيش valid_until.


**ج. هتعرض إيه**

افتح RPT-2026-00001 › Print.


**د. النتيجة المتوقعة**

تقرير غير آمن بالبند الأحمر.

---

## Phase 2b · Simplified daily work

### Slide 33: Phase 2b — Simplified Daily Workflow

- Purpose: Run a normal job on three screens: Inspection Request, Inspector Today, My Approvals.
- Problem: One job passed through seven documents, each opened, filled and saved by hand, with the same data typed more than once.
- Connects: Same business rules as Phase 2; only the way of reaching them changed.


**أ. هتقول إيه**

بعد ما خلصنا مرحلة 2 لقينا الموظف بيتنقل بين سبع شاشات. 2ب لمّت الشغل في تلات شاشات من غير ما تشيل أي قاعدة.


**ب. محتاج تفهم**

ولا قاعدة اتغيرت: schedule_jobs بيعمل insert وsubmit عادي، وInspector Today بيستخدم نفس apply_workflow ونفس controllers.


**ج. هتعرض إيه**

مفيش.

### Slide 34: Three screens and what happens behind them

The full forms still exist under “Behind the Scenes”

- **Inspection Request:** “Next” button shows only the step your role can take; linked documents and each machine’s progress (Sales, Technical Manager, Accounts)
- **Inspector Today:** Own jobs on a phone; Start Job, checklist, photo, Send for Review, Complete Site Visit; no prices (Inspector)
- **My Approvals:** A card per record with failed checks and photos; Preview PDF; Review, Approve or Send Back (Reviewer, Approver)
- **Client Accepted:** Creates and submits the Sales Order (One dialog)
- **Schedule:** All machines at once; one job order per team and time (One dialog)
- **Create Invoice:** Invoice from the Sales Order (One button)


**أ. هتقول إيه**

المبيعات والمدير الفني على الطلب، المفتش على شغل النهارده من الموبايل، والمراجع والمعتمد على اعتماداتي.


**ب. محتاج تفهم**

الملفات: inspection_request.js (add_next_step وaccept_dialog وschedule_dialog)، page/inspector_today، page/inspection_approvals. get_pending بيستبعد السجلات اللي المستخدم هو مفتشها. و"شغلي بس" مطبقة كمان على قوائم أمر الشغل وسجل الفحص والتقويم (permission_query_conditions وhas_permission) لأي مستخدم دوره مفتش بس.


**ج. هتعرض إيه**

الديمو الجاي.


**هـ. أسئلة محتملة**

- س: المفتش يقدر يشوف شغل غيره؟
  ج: لأ. المفتش بيشوف أوامر الشغل اللي هو في فريقها وسجلاتها بس. المديرين والمبيعات والحسابات بيشوفوا الكل.

### Slide 35: The live scenario: re-inspecting an unsafe crane

1. **Client portal**: Sees RPT-2026-00001 and the re-inspection request
2. **A · Order**: Scope, quotation, LPO
3. **B · Field**: Schedule and inspect
4. **C · Issue**: Review, approve, invoice
5. **D · Proof**: QR, portal, equipment history

- Uses the existing draft request IR-2026-00003 (crane EOT-02, Al Noor Cement), so no extra request is created
- This demo does create records and cannot be undone: rehearse the order, then record once
- If IR-2026-00003 has already been used, raise a new Re-inspection from the portal


**أ. هتقول إيه**

هنمشي قصة واحدة كاملة: ونش طلع غير آمن، العميل أصلحه وطلب إعادة فحص من البوابة، ولحد ما ياخد الشهادة والفاتورة.


**ب. محتاج تفهم**

IR-2026-00003 طلب Re-inspection من البوابة، Draft، فيه CEQ-00003، من غير سعر وemail العميل وهمي. عدّل الاتنين قبل الإرسال.


**ج. هتعرض إيه**

ابدأ من متصفح العميل: Certificates وشاور على RPT، وبعدين Requests وشاور على IR-2026-00003.


**هـ. أسئلة محتملة**

- س: لو حاجة فشلت أثناء التسجيل؟
  ج: الرسالة نفسها هي الشرح: اقراها بصوت وقول دي قاعدة شغل، وصلّحها وكمل.

### Slide 36: LIVE DEMO A: request to Sales Order

**LIVE DEMO** · CREATES RECORDS

- **الدور:** Sales (omar) → Technical Manager (khaled) → Sales
- **المسار:** Inspection › Daily Work › Inspection Request › IR-2026-00003
- **المتطلبات:** Draft re-inspection request; a mailbox you control

| # | Action | Expected |
|---|---|---|
| 1 | Sales: set Contact Email, set Rate (e.g. 1,850), Save | Request still Draft |
| 2 | Sales: Next: Send to Technical | Status Technical Review |
| 3 | Technical Manager: set Inspection Type PER on the row, Save | Method is filled from the checklist (VPL) |
| 4 | Technical Manager: Next: Approve Scope | Service Order; request locked |
| 5 | Sales: Next: Create Quotation › Save › Submit | One line, VAT 15 %, validity date |
| 6 | Sales: Next: Client Accepted (LPO no., date) | Sales Order created; status Ordered |

- **Result:** Status Ordered; quotation and Sales Order appear under Progress.
- **Watch for:** Nothing is typed twice. Sales gets no “Schedule” button.


**أ. هتقول إيه**

المبيعات بتكمل الطلب وتبعته للفني، الفني يحدد نوع الفحص ويعتمد، المبيعات تطلع العرض، ولما العميل يوافق بنكتب رقم أمر الشراء وأمر البيع بيتعمل لوحده.


**ب. محتاج تفهم**

الزرار بيتغير حسب الحالة والدور (add_next_step). الأزرار دي للعرض بس؛ الصلاحية الحقيقية على السيرفر. LPO ممكن تكتبه NCC-PO-DEMO-01.


**ج. هتعرض إيه**

الجدول. بعد كل خطوة ارجع للطلب وورّي شريط Progress اتحرك.


**د. النتيجة المتوقعة**

Sales Order مربوط بالطلب وStatus = Ordered.


**هـ. أسئلة محتملة**

- س: لو العميل غير رأيه بعد الموافقة؟
  ج: Inspection Change Request: المبيعات ترسل والمدير الفني يعتمد، ولو فيه فرق سعر لازم عرض معدل.
- س: لو المبيعات حاولت تجدول؟
  ج: الزرار مش ظاهر، والسيرفر بيطلب صلاحية submit على أمر الشغل.

### Slide 37: LIVE DEMO B: schedule and inspect

**LIVE DEMO** · CREATES RECORDS

- **الدور:** Technical Manager → Inspector (karim.adel)
- **المسار:** Request › Next: Schedule, then Daily Work › Inspector Today
- **المتطلبات:** Lead time set to 0; load cell LC-25-017; a photo on the phone

| # | Action | Expected |
|---|---|---|
| 1 | Next: Schedule; open the Lead Inspector list | Only authorized, available, unconflicted inspectors |
| 2 | Karim, start today (later than now), end, load cell › Schedule | Job order JO-… ; status Scheduled |
| 3 | Inspector: open Inspector Today | The job under “Today”, no prices |
| 4 | Start Job, then Start checklist | Six checks from CL-EOT-v1 |
| 5 | Hook 2.0 with photo, rope 4.0, A, Pass…, Save | Result so far: Safe |
| 6 | Send for Review, then Complete Site Visit | Record Inspected; 48 h deadline set |

- **Result:** Record “Inspected” and locked for the inspector; report due time recorded.
- **Watch for:** The photo rule: try “Send for Review” without it first.


**أ. هتقول إيه**

المدير الفني يجدول من نافذة واحدة، والمفتش يشتغل من الموبايل: يبدأ الشغل، يملا القائمة، يصور، ويبعت للمراجعة.


**ب. محتاج تفهم**

صغّر نافذة المتصفح لمقاس موبايل أو F12 › device toolbar. Send for Review من غير صورة هيترفض برسالة Check 1 needs a photo، وده رفض آمن (مفيش حفظ للحالة). لو الإعداد Lead = 1 الشغل هيبقى بكرة وهيظهر تحت Coming up من غير أزرار.


**ج. هتعرض إيه**

الجدول. ورّي رسالة الصورة الإجبارية قبل ما ترفعها.


**د. النتيجة المتوقعة**

Inspection Record جديد INR-… بحالة Inspected.


**هـ. أسئلة محتملة**

- س: لو مفيش نت في الموقع؟
  ج: النظام محتاج نت. التطبيق أوفلاين من بنود المرحلة 9 المتأجلة.
- س: ليه Karim؟
  ج: معاه تصريح ساري على EOT وما اشتغلش على المعدة دي.

### Slide 38: Inspector Today and My Approvals

_Screenshot: today, approvals_

- Left: upcoming job for Karim (JO-2026-00004), before its date: no action buttons
- Right: My Approvals with nothing pending
- During the demo both pages fill with the new job and record


**أ. هتقول إيه**

الشاشتين دول هما اللي هتشتغل عليهم في الديمو. قبل ميعاد الشغل المفتش بيشوفه بس من غير أزرار.


**ب. محتاج تفهم**

get_jobs بيرجع المفتوح لحد أسبوع قدام، والأزرار بس لـ is_today.


**ج. هتعرض إيه**

لو التسجيل يوم 15 ديسمبر أو بعده، JO-2026-00004 هيبقى بديل جاهز لديمو الموبايل.

### Slide 39: LIVE DEMO C: review, approve, invoice

**LIVE DEMO** · IRREVERSIBLE: issues a certificate, sends e-mail, books an invoice

- **الدور:** Senior Engineer (rania) → Technical Manager (khaled) → Accounts (hala)
- **المسار:** Daily Work › My Approvals, then the request
- **المتطلبات:** The record from demo B; signature images uploaded

| # | Action | Expected |
|---|---|---|
| 1 | Rania: My Approvals › Preview | The record as it will print |
| 2 | Rania: Review | Reviewed; she is offered no Approve |
| 3 | Khaled: My Approvals › Approve | CERT-… issued; request Certified |
| 4 | Check the mailbox and the certificate’s “Emailed On” | PDF attached |
| 5 | Accounts: request › Next: Create Invoice › Save › Submit | Request Invoiced; all stages complete |
| 6 | Open the invoice | Inspection Cost and Inspection Profit filled |

- **Result:** Certificate Valid for 12 months; invoice submitted; request Invoiced.
- **Watch for:** Three different names on the printed certificate.


**أ. هتقول إيه**

المراجع يشوف ويراجع، المعتمد يعتمد، والشهادة تطلع وتتبعت لوحدها. وبعدين الحسابات تعمل الفاتورة بزرار.


**ب. محتاج تفهم**

My Approvals بينادي act() اللي بيعمل apply_workflow، فنفس check_signers ونفس on_submit. لو الإيميل ما وصلش: شوف Email Queue، وإن الـ worker شغال.


**ج. هتعرض إيه**

الجدول. قول للعميل إن Approve خطوة ما بترجعش؛ التصحيح بإصدار جديد.


**د. النتيجة المتوقعة**

CERT جديدة + فاتورة.


**هـ. أسئلة محتملة**

- س: لو المعتمد رفض؟
  ج: Send Back مع سبب: السجل يرجع Draft للمفتش والتوقيعات تتلغي.

### Slide 40: LIVE DEMO D: proof for the client

**LIVE DEMO** · READ ONLY

- **الدور:** Anyone, then the client (portal), then Technical Manager
- **المسار:** QR on the PDF → /client → Client Equipment › CEQ-00003
- **المتطلبات:** Certificate from demo C

| # | Action | Expected |
|---|---|---|
| 1 | Scan the QR (or /verify-certificate with number + serial) | Status Valid, dates, type, serial only |
| 2 | Portal: Certificates | New certificate at the top; download PDF |
| 3 | Portal: Requests | The request shows as Invoiced |
| 4 | Client Equipment › CEQ-00003 | Last inspection, next date, current certificate |
| 5 | Portal: History on EOT-02 | The old unsafe report and the new certificate |

- **Result:** The crane’s history moved from Unsafe to Safe and everyone sees the same truth.
- **Watch for:** No client name or findings on the public page.


**أ. هتقول إيه**

دلوقتي الإثبات: أي حد يمسح الكود يتأكد، والعميل يلاقي الشهادة في البوابة، وتاريخ المعدة اتحدث.


**ب. محتاج تفهم**

QR على سيرفر الاختبار بيشاور على عنوان الموقع المحلي، فالمسح من موبايل محتاج الموبايل يوصل للسيرفر. البديل: افتح اللينك في المتصفح أو اكتب الرقم والسيريال DEM-2019-4472.


**ج. هتعرض إيه**

الجدول.


**د. النتيجة المتوقعة**

صفحة التحقق خضرا، وCEQ-00003 عليها الشهادة الجديدة.


**هـ. أسئلة محتملة**

- س: التقرير الغير آمن القديم بيتمسح؟
  ج: لأ، بيفضل في التاريخ.

---

## Phase 3 · Client portal

### Slide 41: Phase 3 — Client Portal

- Purpose: Clients get their certificates, reports and new requests without calling.
- Problem: Time is lost re-sending certificates, and clients forget renewal dates.
- Connects: Portal requests enter Phase 2 as drafts for Sales.


**أ. هتقول إيه**

العميل يدخل بنفسه: يشوف شهاداته، ينزلها، يطلب فحص، ويتابع.


**ب. محتاج تفهم**

صفحة ويب (www/client.py وclient.html) مش Desk. منطقها في portal.py.


**ج. هتعرض إيه**

مفيش.

### Slide 42: Security: the customer comes from the login, never from the browser

1. **Sign in**: Website user with role Inspection Client
2. **customer_of(user)**: Customer › Portal Users table
3. **Every query**: Filtered by that customer
4. **Downloads**: Ownership re-checked per certificate

- Changing a number in the address bar cannot reach another client’s document
- Access is given from the Customer form: “Add Portal User”; a staff account is refused
- Public verification: number + serial or QR key, at most 30 lookups an hour per address


**أ. هتقول إيه**

أهم سؤال من أي عميل: حد تاني يقدر يشوف شهاداتي؟ الإجابة: لأ، لأن هوية العميل بتيجي من تسجيل الدخول مش من أي قيمة في المتصفح.


**ب. محتاج تفهم**

require_customer بيدور في Portal User بالـ session user. _own_certificate بيقارن customer الشهادة. submit_request بيتأكد إن المعدة والموقع بتوع نفس العميل. too_many_lookups بيستخدم cache incr لكل IP.


**ج. هتعرض إيه**

في الديمو: غير اسم الشهادة في لينك التحميل لشهادة Gulf Coast (CERT-2026-00003) وورّي الرفض.


**هـ. أسئلة محتملة**

- س: لو موظف عند العميل ساب الشغل؟
  ج: نشيل صفه من Portal Users أو نقفل المستخدم.
- س: ينفع العميل يبقى له أكتر من مستخدم؟
  ج: أيوه، كلهم مربوطين بنفس العميل.

### Slide 43: Certificates with colour-coded expiry

_Screenshot: portal_

- Counters: valid, 60 days, 30 days, unsafe, expired
- Red: 30 days or less; amber: 60
- PDF per certificate, merged PDF of selected, Excel


**أ. هتقول إيه**

دي أول صفحة للعميل. فوق العدادات، والأحمر يعني باقي أقل من 30 يوم.


**ب. محتاج تفهم**

portal.certificates بيحسب days_left وflag من first_reminder_days وsecond_reminder_days. download_certificates بيدمج بـ pypdf لحد 100 شهادة.


**ج. هتعرض إيه**

ادخل بـ procurement@alnoor-cement.example.

### Slide 44: Reports and requests

_Screenshot: portal_reports, portal_requests_

- Reports: project follow-up, defective equipment, inspections due, equipment history (Excel)
- Requests: every request with its stage
- New inspection or re-inspection reaches Sales as a draft with a notification
- Documents: shared with one client or all


**أ. هتقول إيه**

العميل عنده تقارير جاهزة، ومتابعة لطلباته مرحلة بمرحلة.


**ب. محتاج تفهم**

REPORTS في portal.py أربعة. project_followup نفسه متاح للموظفين كتقرير Project Follow-up. إيميل التذكير بيتبعت مرة عند 60 ومرة عند 30 يوم (send_expiry_reminders يومياً).


**ج. هتعرض إيه**

Tabs: Reports ثم Requests ثم Documents.

### Slide 45: LIVE DEMO: the client’s view

**LIVE DEMO** · READ ONLY (do not send a request)

- **الدور:** Client (procurement@alnoor-cement.example)
- **المسار:** /client
- **المتطلبات:** Separate browser profile; Gulf Coast certificate number CERT-2026-00003

| # | Action | Expected |
|---|---|---|
| 1 | Certificates: search the serial DEM-2019-4471 | One certificate |
| 2 | Select two › PDF of selected; then Excel | One merged PDF; a spreadsheet |
| 3 | Equipment › History | All documents of that crane |
| 4 | Reports › Project follow-up, then Defective | One line per equipment with its status |
| 5 | Request Inspection tab | Form for new or re-inspection (show only) |
| 6 | Change a download link to CERT-2026-00003 | Refused: not found |

- **Result:** The client sees everything of theirs and nothing of others.
- **Watch for:** The refusal in the last step.


**أ. هتقول إيه**

هنشوف السيستم بعين العميل، وفي الآخر هنحاول نوصل لشهادة عميل تاني ونترفض.


**ب. محتاج تفهم**

لينك التحميل: /api/method/inspection.portal.download_certificate?name=CERT-2026-00003 وإنت داخل بحساب Al Noor. الرسالة: Certificate ... was not found.


**ج. هتعرض إيه**

الجدول. ما تبعتش طلب جديد؛ الديمو الرئيسي بيستخدم طلب موجود.


**د. النتيجة المتوقعة**

PermissionError في آخر خطوة.


**هـ. أسئلة محتملة**

- س: البوابة عربي؟
  ج: العناوين فيها بالعربي والإنجليزي مع بعض.

### Slide 46: Portal rules

**Permits**
- View and download own certificates and reports
- Request a new inspection or a re-inspection
- Read documents shared with them
- Verify any certificate by QR, or number plus serial

**Refuses**
- Reading another client’s records
- Requesting on another client’s equipment or site
- Guessing numbers: serial must match and lookups are limited
- Showing client name or findings on the public page

Next: the company’s own instruments, suppliers and capability.


**أ. هتقول إيه**

البوابة للقراءة والطلب بس. أي اعتماد أو سعر فاضل عندنا.


**ب. محتاج تفهم**

الاختبارات في test_phase3.py: client_sees_only_own_certificates وanother_clients_certificate_cannot_be_reached وverification_is_rate_limited.


**ج. هتعرض إيه**

مفيش.

---

## Phase 4 · Equipment, suppliers, purchasing

### Slide 47: Phase 4 — Equipment, Suppliers and Purchasing

- Purpose: Instruments are calibrated, suppliers are approved, and work is only sold when it can be delivered.
- Problem: Calibration expired unnoticed, purchases went to unevaluated suppliers, and work was accepted without the means to do it.
- Connects: These records gate the scheduling and scope approval of Phase 2.


**أ. هتقول إيه**

المرحلة دي بتحمي جودة الفحص نفسه: لو الجهاز مش معاير، القياس مالوش قيمة.


**ب. محتاج تفهم**

الجهاز هو Asset بتاع ERPNext + حقول. السجلات: Calibration Record وEquipment Service Log وAccess Authorization وLab Software وBackup Log وStorage Condition Log.


**ج. هتعرض إيه**

مفيش.

### Slide 48: Life of a test instrument

1. **Register**: Asset with calibration settings
2. **Calibrate**: Record reviewed, approved lab only
3. **Due**: Alert 3 months before expiry
4. **Out of service**: Fault, failed check or notice
5. **Return**: Technical Manager, after an OK check

- Calibration status (Valid / Due / Expired) is computed from the expiry date and refreshed daily
- Accepted calibration updates the asset; a rejected one changes nothing
- Preventive maintenance, site check-out / check-in and faults are Equipment Service Log entries


**أ. هتقول إيه**

الجهاز له دورة حياة، والسيستم متابعها. ولو خرج من الخدمة مش هيتختار في أي أمر شغل.


**ب. محتاج تفهم**

doctype_triggers/assets/asset/asset.py: set_calibration_status على validate، وrefresh_calibration_status يومياً. calibration_record.on_submit بيحدث الـ Asset لو Accepted، وبيرفض لو المعمل مش Supplier معتمد. equipment_service_log.on_submit بيغير service_status.


**ج. هتعرض إيه**

في الديمو.


**هـ. أسئلة محتملة**

- س: لو شهادة المعايرة جت والنتائج برا الحدود؟
  ج: Rejected بسبب مكتوب، والجهاز يفضل على معايرته القديمة.

### Slide 49: Controlled purchasing

1. **Supplier Evaluation**: ≥80 Approved · 65–79 Conditional · <65 Not Approved
2. **Material Request**: Purchase User
3. **Technical Review**: Technical Manager
4. **GM Approval**: General Manager
5. **Quotations**: Comparison report
6. **Purchase Order**: Approved supplier + approved request
7. **Receipt**: Evaluated before submit

- Standard ERPNext buying screens; the app adds the approval workflow, the supplier gate and the receipt evaluation
- Supplier approval status can only come from a submitted evaluation


**أ. هتقول إيه**

مفيش أمر شراء لمورد مش متقيم، ومفيش استلام من غير تقييم.


**ب. محتاج تفهم**

Workflow «Purchase Request Approval» على Material Request (install.py make_phase4_records). hooks: purchase_order.validate وpurchase_receipt.before_submit. supplier_evaluation.on_submit بيكتب approval_status وlast_score وnext_evaluation_date على المورد.


**ج. هتعرض إيه**

في الديمو.


**هـ. أسئلة محتملة**

- س: المورد المشروط نشتري منه؟
  ج: أيوه، Conditional يعتبر معتمد تحت المتابعة.

### Slide 50: Capability and independence

**Quarterly capability review**
- Each inspection activity: personnel, equipment, procedure
- Submitted by the General Manager, valid three months
- Unavailable activity: request refused unless an approved subcontractor or a GM exception

**Type C independence**
- “Who Worked On It” table on the client equipment
- Repair, maintenance or sale by an employee is recorded
- That employee is refused on that equipment
- Type A is the conflict register of Phase 7


**أ. هتقول إيه**

قبل ما نبيع، نتأكد إننا نقدر ننفذ. ومن صلّح المعدة ما يفحصهاش.


**ب. محتاج تفهم**

check_request في capability_review.py بيتنادى من InspectionRequest.before_submit (Approve Scope). worked_on في inspection_work_order.py بيقرا Client Equipment Work Record.


**ج. هتعرض إيه**

في الديمو: افتح CAP-2026-00001.


**هـ. أسئلة محتملة**

- س: إيه نوع A وB وC؟
  ج: تصنيف الأيزو لاستقلالية جهة التفتيش. A مستقلة تماماً، وC ممكن تكون ليها أنشطة تانية على المعدات، فلازم نفصل الأشخاص.

### Slide 51: Supplier evaluations and capability review

_Screenshot: supplier_eval, capability_

- Precision Calibration Lab 90.4 % Approved
- Arabian Lifting Services 74.2 % Conditional
- Al Waha General Trading 58 % Not Approved
- Capability: one activity not available, with a subcontractor named


**أ. هتقول إيه**

ده ديمو جاهز في بيانات الاختبار: تلات موردين بتلات نتايج.


**ب. محتاج تفهم**

Capability Review CAP-2026-00001 فيه نشاط الأحمال الثقيلة غير متاح ومقاول باطن Arabian Lifting Services.


**ج. هتعرض إيه**

Suppliers and Purchasing › Supplier Evaluation، وCapability › Capability Review.

### Slide 52: Calibration record and service log

_Screenshot: calibration, servicelog_

- CAL-2026-00001: lab, certificate, tolerance and traceability checks, reviewer and date
- Service log: check-out, check-in, fault, intermediate check, maintenance
- Dynamometer DYN-02: calibration expired, out of service


**أ. هتقول إيه**

سجل المعايرة بيتراجع من المدير الفني قبل ما يتقبل، وسجل الخدمة هو تاريخ الجهاز.


**ب. محتاج تفهم**

الأجهزة: LC-25-017 Valid، UTG-04 Due، DYN-02 Expired وOut of Service.


**ج. هتعرض إيه**

Test Equipment › Calibration Record ثم Equipment Service Log.

### Slide 53: LIVE DEMO: equipment and purchasing controls

**LIVE DEMO** · READ ONLY + one refusal (nothing saved)

- **الدور:** Technical Manager, then Purchase User (tamer.adel)
- **المسار:** Test Equipment and Suppliers and Purchasing sections
- **المتطلبات:** DYN-02, CAL-2026-00001, MAT-MR-2026-00001

| # | Action | Expected |
|---|---|---|
| 1 | Asset › DYN-02 › Test Equipment section | Expired, Out of Service |
| 2 | New Job Order › Test equipment list (do not save) | DYN-02 is not offered |
| 3 | Calibration Record CAL-2026-00001 | Review checks and reviewer |
| 4 | Material Request MAT-MR-2026-00001 | Approved after technical and GM steps |
| 5 | New Purchase Order for Al Waha General Trading › Save | Refused: supplier not approved |
| 6 | Capability Review CAP-2026-00001 | One unavailable activity |

- **Result:** Bad instruments and suppliers are blocked before they reach a job or an order.
- **Watch for:** The refusal message; discard the unsaved order.


**أ. هتقول إيه**

هنشوف جهاز منتهي ما بيظهرش للجدولة، ومورد غير معتمد ما ينفعش يتعمله أمر شراء.


**ب. محتاج تفهم**

في أمر الشراء لازم تملا صنف وكمية عشان الحفظ يوصل للـ validate. الرسالة هتيجي من purchase_order.py. لو ما اتحفظش مفيش أي سجل. المدير الفني Khaled عنده قراءة بس على Purchase Order، فاعملها بـ tamer.


**ج. هتعرض إيه**

الجدول.


**د. النتيجة المتوقعة**

رسالة رفض حمرا.


**هـ. أسئلة محتملة**

- س: كلمات سر الأجهزة محفوظة إزاي؟
  ج: حقل Password مشفر، يشوفه المدير الفني ومدير النظام بس، وكل مرة بتتسجل.

### Slide 54: Phase 4 rules

**Permits**
- Evaluate suppliers and buy from approved or conditional ones
- Return an instrument to service after an OK check
- Accept unavailable work with a subcontractor or GM exception

**Refuses**
- Scheduling with an expired or out-of-service instrument
- Purchase Order without approved supplier and request
- Submitting a receipt without evaluation
- Calibration from a body that is not an approved supplier

Next: making sure the people are qualified as well as the instruments.


**أ. هتقول إيه**

زي ما الأجهزة لازم تبقى معايرة، الناس لازم تبقى مؤهلة.


**ب. محتاج تفهم**

الاختبارات في test_phase4.py (19 اختبار).


**ج. هتعرض إيه**

مفيش.

---

## Phase 5 · People and competence

### Slide 55: Phase 5 — People and Competence

- Purpose: Nobody inspects unless qualified and authorized, and the employee’s whole cycle is on record.
- Problem: Hard to prove an inspector is competent; authorization and training dates were missed.
- Connects: Feeds the pick list and the checks at scheduling.


**أ. هتقول إيه**

المرحلة دي مبنية على Frappe HR زي ما هو، وزودنا عليه الحتة الخاصة بالمفتشين.


**ب. محتاج تفهم**

شاشات HRMS: Job Opening, Job Applicant, Interview, Job Offer, Training Event, Appraisal, Leave Application, Employee Separation, Employee Checkin. الجديد بتاعنا: Training Plan, Training Request, Training Effectiveness, Inspector Qualification.


**ج. هتعرض إيه**

مفيش.

### Slide 56: From applicant to scheduled inspector

1. **Hire**: Opening → Applicant → Interview → Offer → Employee
2. **Train**: Request → Event → Feedback → Effectiveness
3. **Qualify**: Orientation + supervised jobs ≥ 76 %
4. **Competency**: Accreditation certificate
5. **Authorize**: TM prepares, GM approves
6. **Schedule**: Appears in the inspector list

- Training Plan lines turn Scheduled / Done when a matching Training Event is created
- Approved leave, separation or an expired authorization removes the inspector from the list
- Technical Manager is alerted 30 days before an authorization or competency expires


**أ. هتقول إيه**

القصة: متقدم يتعين، يتدرب، يشتغل تحت إشراف، يتأهل، يتصرح له، وساعتها بس يظهر في الجدولة.


**ب. محتاج تفهم**

في بيانات الاختبار Karim Adel عدى المسار ده كله (live_cycle.run_phase5). pass_score من Inspection Settings (76%).


**ج. هتعرض إيه**

في الديمو.


**هـ. أسئلة محتملة**

- س: لازم أعدي بالتعيين من النظام؟
  ج: لأ. الموظف الموجود بيتعمل له Qualification مباشرة، بس التدريب التعريفي لازم يكون Training Event حضره.

### Slide 57: Qualified is not the same as authorized

Three records answer three different questions.

- **Inspector Qualification:** Has this person completed our training and supervised work? Internal, scored, with a recommendation.
- **Inspector Competency:** What external evidence do we hold? Accreditation body, certificate number, expiry date, equipment type.
- **Inspector Authorization:** What may this person inspect today? Scope rows and validity, signed by the Technical and General Managers. Scheduling checks this.


**أ. هتقول إيه**

لو العميل سأل ليه تلات شاشات: التأهيل ده رأينا الداخلي، والكفاءة شهادة برّه، والتصريح هو القرار الرسمي إنه يشتغل.


**ب. محتاج تفهم**

inspector_authorization.py validate: find_qualification بنفس نوع المعدة وفئة مساوية أو أعلى، وfind_competency، وvalid_to ما يعديش expiry الكفاءة. is_authorized وقت الجدولة بيتأكد من التصريح + الكفاءة في تاريخ الشغل.


**ج. هتعرض إيه**

في الديمو.


**هـ. أسئلة محتملة**

- س: موظف مؤهل من غير تصريح، ينفع يتجدول؟
  ج: لأ.
- س: لو الكفاءة انتهت والتصريح لسه ساري؟
  ج: مش هيتقبل: الاتنين بيتفحصوا في تاريخ الشغل.

### Slide 58: Qualification file and qualified-inspector list

_Screenshot: qualification, qualified_

- Karim Adel: scope, orientation training, supervised jobs, category Senior
- “Issue Authorization” starts from the qualification
- Qualified Inspectors report: who, which equipment, until when


**أ. هتقول إيه**

ملف التأهيل فيه التدريب والأعمال تحت الإشراف بدرجاتها، ومنه زرار يصدر التصريح.


**ب. محتاج تفهم**

حقل Supervisor بيعرض اسم المشرف الصح (Rania Fawzi): ملف employee_link.js بيمنع ERPNext يلزق اسم موظف المستند على أي لينك موظف تاني.


**ج. هتعرض إيه**

People › Inspector Qualification › IQ-2026-00002.

### Slide 59: LIVE DEMO: how competence gates scheduling

**LIVE DEMO** · READ ONLY (close the dialog without scheduling)

- **الدور:** Technical Manager
- **المسار:** People section, then a request’s Schedule dialog
- **المتطلبات:** IQ-2026-00002, IAUTH-2026-00004, a request with Ordered status

| # | Action | Expected |
|---|---|---|
| 1 | Inspector Qualification IQ-2026-00002 | Training, supervised jobs, Qualified |
| 2 | Inspector Authorization IAUTH-2026-00004 | Forklift and EOT only, valid to 12-12-2027 |
| 3 | Competency Matrix | Karim has no Mobile Crane |
| 4 | Schedule dialog for an EOT request | Karim listed |
| 5 | Same list in a new Job Order with mobile-crane equipment | Karim not listed |
| 6 | Training Request TRQ-2026-00001 | Approved and Attended |

- **Result:** The pick list follows authorization, not the job title.
- **Watch for:** Close without saving.


**أ. هتقول إيه**

هنثبت إن القائمة بتتغير حسب المعدة: Karim يظهر للونش العلوي وما يظهرش للونش المتحرك.


**ب. محتاج تفهم**

محتاج طلب لسه ما اتجدولش (Ordered). أثناء الديمو الرئيسي تقدر تعمل الخطوة دي قبل ما تدوس Schedule. القائمة دي من inspector_query.


**ج. هتعرض إيه**

الجدول. الترتيب العملي: اعمل خطوات 4 و5 جوه ديمو B.


**د. النتيجة المتوقعة**

القائمة بتفلتر.


**هـ. أسئلة محتملة**

- س: لو المفتش في أجازة؟
  ج: ما يظهرش في القائمة، ولو اتكتب بالإيد أمر الشغل يرفضه.

### Slide 60: Phase 5 rules

**Permits**
- Use standard HRMS screens for the HR cycle
- Qualify with an average of 76 % or more (configurable)
- Mobile check-in that records location

**Refuses**
- Authorization without qualification and competency
- Qualifying yourself, or below the pass score
- Assigning an inspector on leave, separated or expired
- Judging training effectiveness for someone who did not attend

Next: the management system that keeps all of this under control.


**أ. هتقول إيه**

الخلاصة: الكفاءة مش ورقة محفوظة، دي شرط شغال في الجدولة.


**ب. محتاج تفهم**

الموبايل بيسجل الموقع بس ومفيش رفض بسبب المسافة. الحضور محتاج تطبيق Frappe HR، وما اتجربش على موبايل حقيقي في التحضير ده.


**ج. هتعرض إيه**

مفيش.

---

## Phase 6 · Quality I

### Slide 61: Phase 6 — Quality Management I

- Purpose: Controlled documents, records, complaints, satisfaction, nonconformities and corrective actions.
- Problem: People worked from old copies, complaints had no follow-up, and problems repeated.
- Connects: Audits and management review in Phase 7 read these records.


**أ. هتقول إيه**

دي أول مرحلة جودة: الورق المضبوط، والشكاوى، والإجراءات التصحيحية.


**ب. محتاج تفهم**

مهم: سيرفر الاختبار مفيهوش ولا سجل في المرحلتين 6 و7. يعني الديمو هنا بيتعمل live، أو تعرض PDF السيناريوهات GS-All-Phases.pdf كدليل.


**ج. هتعرض إيه**

مفيش.

### Slide 62: Controlled documents

1. **Draft**: Code given: e.g. QP-QA-001, 01/00
2. **Prepare → Review → Approve**: Three different people
3. **Current**: Copies issued; holders confirm receipt
4. **Change Request**: QM or GM approves; new version 01/01 or 02/00
5. **Superseded / Obsolete**: Copies withdrawn; archived 5 years

- Periodic review every 12 months by default, reminder 30 days ahead
- Document Master List report shows versions, copies out and copies not yet received
- Record Type register: 15 record kinds with custodian, retention and disposal


**أ. هتقول إيه**

الوثيقة بتاخد كودها لوحدها، وبتتعتمد من تلاتة، وبتتوزع، ولما تتغير القديمة بتتسحب.


**ب. محتاج تفهم**

quality_document.py: autoname = prefix + short code القسم + مسلسل. check_distinct_signers. ما ينفعش إصدار جديد من غير Document Change Request معتمد (make_new_version). retire بيسحب النسخ. review_reminders يومياً.


**ج. هتعرض إيه**

في الديمو.


**هـ. أسئلة محتملة**

- س: لو حد معاه نسخة ورق قديمة؟
  ج: النظام بيعلّمها مسحوبة وبيقول مين ماسكها، لكن سحب الورق نفسه مسؤولية إنسان.

### Slide 63: From complaint to verified corrective action

1. **Complaint**: Recorded; acknowledgement e-mailed
2. **Investigation**: Someone not involved
3. **Nonconformity Report**: If justified
4. **Corrective Action**: Root cause, plan, follow-ups
5. **Verification**: Not by the person responsible
6. **Response and close**: Client satisfied, NCR closed

- The job’s inspectors are added as concerned parties and cannot investigate
- An ineffective action opens a follow-on action; overdue actions are flagged daily
- A satisfaction survey below 60 % alerts the Quality Manager and can become a complaint


**أ. هتقول إيه**

ده المثال الكامل: شكوى، تحقيق من حد محايد، عدم مطابقة، إجراء، تحقق، وبعدين قفل.


**ب. محتاج تفهم**

complaint.py: add_job_inspectors وcheck_investigator وclose (بيرفض لو NCR مفتوح). corrective_action.py check_verification: verified_by != responsible، ولازم follow up حالته Completed. لما الإجراء يبقى Effective، الـ NCR بيتقفل لوحده (on_update).


**ج. هتعرض إيه**

في الديمو.


**هـ. أسئلة محتملة**

- س: ليه المسؤول ما يتحققش من شغله؟
  ج: لأن التحقق من الفاعلية لازم يكون حكم محايد، وده متطلب جودة أساسي. لو هو اللي يحكم، أي إجراء هيبقى ناجح.
- س: الفرق بين NCR وCAPA؟
  ج: NCR بيوصف المشكلة وتصحيحها الفوري؛ CAPA بيعالج السبب الجذري عشان ما تتكررش.

### Slide 64: Quality screens on the test site

_Screenshot: record_types, complaint_new_

- Record Type register: 15 kinds with retention periods (10 or 5 years)
- New complaint form: customer, e-mail, certificate or job order
- No documents or complaints exist yet on the test site


**أ. هتقول إيه**

سجل السجلات متعبي جاهز. أما الوثائق والشكاوى فالسيرفر لسه فاضي وهنعملها live.


**ب. محتاج تفهم**

RECORD_TYPES في install.py. مدير الجودة يعدلها، والـ migrate بيضيف الناقص بس وما يدوسش على التعديل.


**ج. هتعرض إيه**

Quality › Record Type.

### Slide 65: LIVE DEMO: a document through its life

**LIVE DEMO** · CREATES test records

- **الدور:** Technical Manager → Quality Manager (dina) → General Manager (mahmoud)
- **المسار:** Quality › Quality Document
- **المتطلبات:** A department with a Short Code; choose two staff as copy holders

| # | Action | Expected |
|---|---|---|
| 1 | Khaled: new Procedure “Demo – handling complaints” › Save › Prepare | Code QP-…-001, issue 01/00 |
| 2 | Dina: Review | Second signature |
| 3 | Mahmoud: Approve | Current; next review date set |
| 4 | Dina: Copies Issued, add two holders | Controlled copies listed |
| 5 | Holder: Confirm Receipt | Date beside the name |
| 6 | Dina: Document Master List | Version, copies out, not received |

- **Result:** An approved, distributed procedure with proof of receipt.
- **Watch for:** Try Review and Approve with the same user: refused.


**أ. هتقول إيه**

هنعمل وثيقة تجريبية من الصفر ونمشيها لحد التوزيع.


**ب. محتاج تفهم**

بعد الاعتماد تقدر تعمل Request a Change ثم Create New Version عشان توري 01/01 والقديمة Superseded. ما تختارش Document Type = Policy، لأن السياسة المعتمدة بتظهر popup لكل الموظفين.


**ج. هتعرض إيه**

الجدول.


**د. النتيجة المتوقعة**

وثيقة Current في الماستر ليست.


**هـ. أسئلة محتملة**

- س: الموظفين بيشوفوا المحتوى منين؟
  ج: من الوثيقة نفسها: حقل Content أو الملف المرفق.

### Slide 66: LIVE DEMO: complaint → NCR → corrective action

**LIVE DEMO** · CREATES test records and sends e-mails

- **الدور:** Quality Manager (dina); Technical Manager (khaled) investigates and verifies
- **المسار:** Quality › Complaint
- **المتطلبات:** Customer Al Noor, certificate CERT-2026-00001, a mailbox you control

| # | Action | Expected |
|---|---|---|
| 1 | Dina: new complaint on the certificate › Save › Acknowledge | CMP number; client e-mailed |
| 2 | Investigator = Khaled; Justified; findings, response › Raise Nonconformity | NCR linked |
| 3 | NCR › Create › Corrective Action; responsible = Rania | NCR “Action Raised” |
| 4 | Root cause, plan, follow-up “Completed” | Pending Verification |
| 5 | Verified By = Rania › Save | Refused |
| 6 | Verified By = Khaled, Effective, evidence; then Send Response, Satisfied, Close | CAPA, NCR and complaint closed |

- **Result:** A complaint closed with evidence at every step.
- **Watch for:** The refusal when the responsible person verifies.


**أ. هتقول إيه**

أهم ديمو في الجودة: نوري الرفض لما المسؤول يحاول يتحقق من إجرائه، وبعدين نكمله صح.


**ب. محتاج تفهم**

مفتشين أمر الشغل (Yousef وAhmed) بيتضافوا أطراف، فما ينفعش حد منهم يحقق. الزراير: acknowledge وraise_nonconformity وsend_response وclose كلها whitelisted methods في complaint.py.


**ج. هتعرض إيه**

الجدول. جربه مرة في البروفة قبل التسجيل، وافتكر إن السجلات هتفضل (قرارك إن بيانات الاختبار تتحفظ).


**د. النتيجة المتوقعة**

تلات مستندات مقفولة.


**هـ. أسئلة محتملة**

- س: لو العميل مش راضي؟
  ج: الشكوى تفضل مفتوحة.

### Slide 67: What Phase 6 refuses

**Permits**
- Any employee may ask for a document change
- The Quality Manager edits retention periods
- Turn a poor survey into a complaint

**Refuses**
- Same person preparing, reviewing and approving
- Distributing a superseded or obsolete version
- A concerned person investigating a complaint
- Closing before the client is satisfied and the NCR is closed
- The responsible person verifying their own action

Next: auditing ourselves and protecting impartiality.


**أ. هتقول إيه**

القواعد دي هي اللي المراجع بيدور عليها.


**ب. محتاج تفهم**

test_phase6.py: 9 اختبارات.


**ج. هتعرض إيه**

مفيش.

---

## Phase 7 · Quality II

### Slide 68: Phase 7 — Quality Management II

- Purpose: Audit ourselves, review performance, manage risk and protect impartiality and confidentiality.
- Problem: Audits and reviews were assembled by hand, and relationships with clients were not controlled.
- Connects: Declared relationships act directly on the scheduling of Phase 2.


**أ. هتقول إيه**

هنا الشركة بتراجع نفسها وبتحمي حيادها.


**ب. محتاج تفهم**

DocTypes: Internal Audit Plan, Internal Audit, ISO Standard/Clause, Management Review, Risk, Impartiality Declaration, Inspector Conflict of Interest, Surprise Visit, Impartiality Committee Meeting, Policy Acknowledgement, Company Registration.


**ج. هتعرض إيه**

مفيش.

### Slide 69: Internal audit and management review

**Internal audit**
- Yearly plan by the Quality Manager, approved by the GM
- Auditor and auditee are notified
- “Start Audit” builds the checklist from the chosen ISO/IEC 17020 clauses
- Each nonconformity raises an NCR on submit
- Nobody audits their own department or themselves

**Management review**
- Period starts after the previous review
- 15 agenda inputs of clause 8.5.2 filled from system data
- Decisions with owner and due date, followed after approval
- Alert 30 days before 12 months run out


**أ. هتقول إيه**

التدقيق بيطلع من الخطة، والملاحظة بتتحول لعدم مطابقة لوحدها. ومراجعة الإدارة أرقامها بتتجمع من النظام بدل ما حد يلمها يدوي.


**ب. محتاج تفهم**

internal_audit.on_submit بيعمل NCR لكل Nonconformity. management_review.collect_data / gather: قرارات سابقة، تدقيق، إجراءات، شكاوى، استبيانات، حجم شغل، موارد، مخاطر، زيارات مفاجئة، حياد... (15 بند). البنود الوصفية بيكتبها المدير.


**ج. هتعرض إيه**

في الديمو.


**هـ. أسئلة محتملة**

- س: الـ 15 بند كلهم بأرقام؟
  ج: اللي ليه بيانات في النظام بيتملى، والمناقشة والقرارات بتتكتب بإيد.

### Slide 70: Risk register and impartiality

**Risk and opportunity**
- Likelihood × impact, 1–3: score 1–9
- 1–2 Low · 3–4 Medium · 6–9 High
- High needs owner, date and plan; cannot just be accepted
- Quarterly indicator readings; Risk Matrix report

**Impartiality**
- Yearly declaration by each employee, prompted at login
- Declared ties enter the Relationships Register
- That inspector is hidden and refused for that client; alternatives suggested
- Surprise visits, committee minutes, quality-policy acknowledgement, company registration expiry


**أ. هتقول إيه**

لو مفتش قريب لحد عند العميل، النظام بيبعده عن شغله تلقائياً وبيقترح بديل.


**ب. محتاج تفهم**

impartiality_declaration.on_submit بيعمل صفوف Inspector Conflict of Interest. has_conflict بيتنادى في inspector_query وفي validate_inspectors، وsuggest_replacements بيقترح لحد 3. login_prompts.js + extend_bootinfo بيظهروا السياسة والإقرار بعد الدخول.


**ج. هتعرض إيه**

في الديمو.


**هـ. أسئلة محتملة**

- س: لو المفتش ما أقرش بالعلاقة؟
  ج: النظام ما يعرفهاش. ممكن المدير يسجلها بنفسه في Relationships Register.

### Slide 71: Audit plan and relationships register

_Screenshot: audit_new, coi_new_

- Audit plan rows: department, process, date, auditor, auditee
- Relationship: employee, client or subcontractor, reason, valid to
- No audits, risks or declarations exist yet on the test site


**أ. هتقول إيه**

الشاشتين فاضيين دلوقتي وهنملاهم في الديمو.


**ب. محتاج تفهم**

ISO 17020 clauses متسجلة جاهزة من install.py (ISO_17020_CLAUSES).


**ج. هتعرض إيه**

مفيش.

### Slide 72: LIVE DEMO: impartiality keeps an inspector off a client

**LIVE DEMO** · CREATES a test record

- **الدور:** Quality Manager (dina), then Technical Manager
- **المسار:** Audit, Risk and Impartiality › Relationships Register
- **المتطلبات:** Do this after demos A–C; use Gulf Coast Steel Works and Yousef

| # | Action | Expected |
|---|---|---|
| 1 | Dina: Relationships Register › New: Yousef × Gulf Coast, reason “family” | COI number |
| 2 | Khaled: new Job Order; request IR-2026-00005, equipment CEQ-00007 (do not save) | Customer Gulf Coast filled |
| 3 | Open the Inspector list in the row | Yousef is not listed |
| 4 | Close the form without saving | Nothing created |
| 5 | Dina: set “Valid To” = today on the record | Conflict ends; history kept |

- **Result:** Impartiality is enforced by the system, not by memory.
- **Watch for:** The same list before and after the relationship.


**أ. هتقول إيه**

هنسجل علاقة ونشوف السيستم بيعمل إيه في الجدولة.


**ب. محتاج تفهم**

لو اتجاهلت القائمة وكتبت Yousef بالإيد ثم Submit، السيرفر يرفض ويقترح «Available instead: …». ده بيحتاج Save الأول فهيسيب Job Order مسودة، عشان كده مش في الخطوات. الطريقة التانية لتسجيل العلاقة: المفتش نفسه يعمل Impartiality Declaration ويعمل Submit.


**ج. هتعرض إيه**

الجدول. ما تمسحش السجل؛ قفله بـ Valid To.


**د. النتيجة المتوقعة**

Yousef يختفي من القائمة.


**هـ. أسئلة محتملة**

- س: العلاقة لها مدة؟
  ج: أيوه Valid To. فاضي يعني مستمرة.

### Slide 73: LIVE DEMO: audit finding to nonconformity

**LIVE DEMO** · CREATES test records

- **الدور:** Quality Manager (dina) → General Manager (mahmoud)
- **المسار:** Audit, Risk and Impartiality › Internal Audit Plan
- **المتطلبات:** A department; auditor = Rania, auditee = Khaled; no plan for 2026 yet

| # | Action | Expected |
|---|---|---|
| 1 | Dina: plan 2026, one row, clauses 7.1 and 7.4 › Save › Prepare | IAP-2026 |
| 2 | Mahmoud: Approve | Auditor and auditee notified |
| 3 | Dina: Start Audit, pick the row | Checklist of the two clauses |
| 4 | One Conforming, one Nonconformity, conclusion › Submit | NCR created; row Done |
| 5 | New Management Review › Save | 15 inputs with figures |
| 6 | New Risk: likelihood 3, impact 2, owner, date, plan | Score 6 High; red on Risk Matrix |

- **Result:** Audit, NCR, review and risk connected in five minutes.
- **Watch for:** Figures in the review come from what we did today.


**أ. هتقول إيه**

لو عملت ديمو الشكوى قبلها، أرقام مراجعة الإدارة هتبين الشكوى والإجراء.


**ب. محتاج تفهم**

رفض سهل توريه: خلي auditor = auditee وهتطلع The auditor cannot audit themselves. التواريخ لازم جوه سنة الخطة (2026). موظفين الاختبار مالهمش Department، فقاعدة «ما يدققش قسمه» مش هتظهر إلا لو حطيت قسم للموظف.


**ج. هتعرض إيه**

الجدول.


**د. النتيجة المتوقعة**

NCR تلقائي ومصفوفة المخاطر.


**هـ. أسئلة محتملة**

- س: مين المدقق الداخلي؟
  ج: دور Internal Auditor؛ مفيش مستخدم اختبار بالدور ده، فدينا بتسجل وRania هي المسماة مدققة.

### Slide 74: What Phase 7 refuses

**Permits**
- Intervals and notice days are configurable
- Register relationships with clients and subcontractors

**Refuses**
- Auditing your own department or yourself
- Submitting an audit without a result per row and a conclusion
- Approving a review with no decisions
- A High risk without owner, date and plan
- Two declarations a year, or declaring for someone else
- An inspector visiting themselves

Next: planning the work and measuring it.


**أ. هتقول إيه**

مرحلة الحياد هي اللي بتميز جهة التفتيش.


**ب. محتاج تفهم**

test_phase7.py: 8 اختبارات. HR Manager ومدير الجودة بس يقدروا يعملوا إقرار لموظف.


**ج. هتعرض إيه**

مفيش.

---

## Phase 8 · Plans and performance

### Slide 75: Phase 8 — Plans, Performance and Sales Reports

- Purpose: Know where we stand against the plan and close the financial cycle.
- Problem: The annual plan was disconnected from daily work and sales figures were collected by hand.
- Connects: This is the last built phase; Phase 9 is on hold.


**أ. هتقول إيه**

آخر مرحلة: الخطة، واليومية، ومقارنة المخطط بالمنفذ، والمبيعات والربح.


**ب. محتاج تفهم**

DocTypes: Operational Plan وDaily Activity. تقارير: Plan Performance, Sales Target vs Actual, Inspection Sales Analysis.


**ج. هتعرض إيه**

مفيش.

### Slide 76: How a day’s work reaches the annual plan

1. **Annual plan**: Objectives, activities, targets; GM approves
2. **Break Down**: Quarters → months → halves or weeks
3. **Daily Activity**: Quantities against the current plan
4. **Manager approves**: Own manager or GM only
5. **Roll-up**: Added to every level up to the year

- Each activity is measured one of three ways: approved daily activities, invoiced amount, or certificates issued
- The last two are read from the system; nobody types them
- Cancelling an approved day removes its quantities again


**أ. هتقول إيه**

المفتش بيسجل زياراته، مديره يعتمد، والرقم يطلع في الأسبوع والشهر والربع والسنة.


**ب. محتاج تفهم**

operational_plan.py: break_down بيقسم المستهدف ويمنع التكرار؛ achieved وrefresh_plan وrefresh_all (يومياً). daily_activity.py on_submit بينادي refresh_plans. approver_of = Reports To أو General Manager.


**ج. هتعرض إيه**

في الديمو.


**هـ. أسئلة محتملة**

- س: لازم أقسم لأسابيع؟
  ج: لأ، التقسيم اختياري حسب المستوى اللي عايز تتابعه.

### Slide 77: Sales, cost and profit

**Sales reports**
- Sales Target vs Actual: plan targets against net submitted invoices
- Inspection Sales Analysis: by service, customer or month
- The total is checked against the invoices themselves
- Accounting and payroll stay standard ERPNext / HRMS

**Cost, with nothing typed by the inspector**
- Job hours (Start → Complete; else planned) × category hourly cost, per team member
- + travel cost per site, + equipment cost per service
- Stored on the invoice at submit; later rate changes do not rewrite it
- Profit = net invoice − this direct cost (not overheads)


**أ. هتقول إيه**

الربح هنا هو صافي الفاتورة ناقص تكلفة الفحص المباشرة. مش صافي ربح الشركة.


**ب. محتاج تفهم**

costing.py: job_hours لو الوقت المسجل أكتر من 3 أضعاف المخطط بياخد المخطط. job_cost = ساعات × مجموع Hourly Cost لفئات الفريق + travel_cost للعنوان. set_invoice_cost على submit. Hourly Cost permlevel 1 (الحسابات والمدير العام). الأسعار في بيانات الاختبار: Junior 55, Senior 85, Manager 120؛ ينبع 450 وباقي المواقع 250؛ ونش 180 وفوركليفت 60.


**ج. هتعرض إيه**

في الديمو.


**هـ. أسئلة محتملة**

- س: ليه التكلفة دي تقديرية؟
  ج: لأنها من سعر ساعة وتكلفة ثابتة، مش من المرتبات والمصاريف الفعلية. ده قرار متاخد.

### Slide 78: Annual plan and performance

_Screenshot: plan, plan_perf_

- Annual 2026: visits, crane sales, all sales, certificates, training
- Break Down, Refresh Progress and Plan Performance buttons
- Report: target, achieved, progress and deviation per level


**أ. هتقول إيه**

دي خطة 2026 التجريبية وتقرير الأداء.


**ب. محتاج تفهم**

OP-2026-004 معتمدة. النسب صغيرة لأن البيانات أيام قليلة.


**ج. هتعرض إيه**

Plans and Performance › Operational Plan › OP-2026-004.

### Slide 79: Inspection Sales Analysis

_Screenshot: sales_analysis_

- Net sales SAR 6,500 · matches the invoices: Yes · profit 5,199.98 · margin 80 %
- Ordered by profit: crane inspection, then forklift
- Open to the General Manager and Accounts


**أ. هتقول إيه**

المبيعات 6500 ومتطابقة مع الفواتير، والربح حوالي 5200.


**ب. محتاج تفهم**

التقرير ref_doctype = Sales Invoice، فالمدير العام اتاخد صلاحية قراءة وتقرير وطباعة وتصدير على فاتورة المبيعات (من غير إنشاء أو تعديل).


**ج. هتعرض إيه**

افتحه بـ mahmoud.saleh (المدير العام).

### Slide 80: LIVE DEMO: activity, plan and sales

**LIVE DEMO** · CREATES a daily activity (optional)

- **الدور:** Inspector (yousef) → Technical Manager → General Manager → Accounts
- **المسار:** Plans and Performance section
- **المتطلبات:** Plan OP-2026-004; yousef has no entry for the chosen date

| # | Action | Expected |
|---|---|---|
| 1 | GM: open OP-2026-004 | Targets and progress |
| 2 | Yousef: Daily Activity, current week plan, V01 quantity 1 › Send for Approval | Approver = Khaled |
| 3 | Khaled: Approve | Week, month, quarter, year move |
| 4 | GM: Plan Performance | Updated achieved and deviation |
| 5 | GM: Sales Target vs Actual | Invoiced amount includes demo C |
| 6 | Accounts: Inspection Sales Analysis, Order By Profit | Matches invoices: Yes |

- **Result:** One day’s entry and one invoice move the management figures.
- **Watch for:** Nobody can approve their own day.


**أ. هتقول إيه**

هنسجل نشاط ونعتمده ونشوف الأرقام بتتحرك، وبعدين الفاتورة بتاعة الديمو تظهر في المبيعات.


**ب. محتاج تفهم**

لو Yousef سجل النهارده خلاص (DA-2026-12-13-0017 معتمد) اختار تاريخ تاني سابق لسه ما اتسجلش وتغطيه خطة الأسبوع. Karim مالوش Reports To، فيومه بيروح للمدير العام.


**ج. هتعرض إيه**

الجدول.


**د. النتيجة المتوقعة**

Achieved يزيد 1 في كل المستويات.


**هـ. أسئلة محتملة**

- س: لو اليوم اتلغى؟
  ج: الأرقام ترجع.

### Slide 81: Phase 8 rules

**Permits**
- Write the reason for deviation after approval
- Log unplanned work with a description
- Keep past invoice profit when rates change

**Refuses**
- A sub-plan without an approved parent one level up
- Activities the parent does not have, or zero targets
- Logging a future day, or someone else’s day
- Approving your own day, or another team’s

Next: the whole story in one picture.


**أ. هتقول إيه**

كده خلصنا المراحل.


**ب. محتاج تفهم**

test_phase8.py: 6 اختبارات منهم اتنين للتكلفة.


**ج. هتعرض إيه**

مفيش.

---

## End to end

### Slide 82: Dashboard by role

_Screenshot: dashboard_

- Request pipeline with clickable stages
- My work and company overview for the chosen period
- Sections follow the user’s role
- Newest addition: page inspection-dashboard (not yet committed to Git)


**أ. هتقول إيه**

الداشبورد بيجمع الصورة: الطلبات في كل مرحلة، والمستني اعتمادي، والشهادات والإيرادات.


**ب. محتاج تفهم**

page/inspection_dashboard + dashboard/__init__.py get_dashboard(period). كل مستخدم بيشوف أقسام دوره. الشغل ده موجود في الـ working tree ولسه ما اتعملوش commit وقت التحضير.


**ج. هتعرض إيه**

Inspection › Dashboard بالمدير العام، ودوس على مرحلة في الـ pipeline.


**د. النتيجة المتوقعة**

تفتح القائمة المفلترة.

### Slide 83: One customer request, end to end

1. **1 Setup**: Type, standard, checklist, authorization, instrument
2. **2 Request**: Portal or phone
3. **3 Scope**: Technical Manager
4. **4 Quote**: Sales
5. **5 LPO + Order**: Client accepts
6. **6 Schedule**: Eight checks
7. **7 Inspect**: Mobile checklist
8. **8 Review + Approve**: Two more people
9. **9 Certificate**: CERT or RPT, e-mail
10. **10 Verify + Portal**: QR, client access
11. **11 Invoice**: Cost and profit
12. **12 History**: Equipment updated

- This is the core operational cycle: it is what earns revenue


**أ. هتقول إيه**

نلم الحكاية: من الإعداد لحد تاريخ المعدة، اتناشر خطوة، وأغلبها السيستم بيعملها لوحده.


**ب. محتاج تفهم**

لو عايز تقولها في دقيقة: المعدة هي المحور؛ الطلب بيشاور عليها، أمر الشغل بيتحقق من الناس والأجهزة، السجل بيحسب النتيجة، الاعتماد بيطلع الشهادة، والشهادة بتحدث المعدة.


**ج. هتعرض إيه**

ارجع لـ CEQ-00003 وورّي تاريخه.


**هـ. أسئلة محتملة**

- س: أكتر خطوة يدوية فين؟
  ج: ملء قائمة الفحص نفسها. الباقي اختيارات واعتمادات.

### Slide 84: Supporting management processes

| Process | How it touches the core cycle |
|---|---|
| Equipment and calibration (P4) | Blocks an invalid instrument at scheduling |
| Competence and authorization (P5) | Decides who appears in the inspector list |
| Documents and checklists (P1, P6) | Fix what is checked and keep the evidence |
| Complaints and CAPA (P6) | Start from a certificate or job order and correct the cause |
| Audit, review, risk (P7) | Test whether the cycle is followed |
| Impartiality (P7) | Removes conflicted inspectors from a client |
| Plans and reporting (P8) | Count certificates, invoices and daily activity |


**أ. هتقول إيه**

دي مش خطوات في دورة الطلب، دي الحراس والمرايات حواليها.


**ب. محتاج تفهم**

فرّق للعميل بين الدورة التشغيلية (بتجيب فلوس) والعمليات الداعمة (بتحمي الاعتماد).


**ج. هتعرض إيه**

مفيش.

---

## Status and open items

### Slide 85: Implementation evidence

- **9 of 10** phases built (0–8), plus 2b
- **157** automated tests, all passing (147 integration, 10 unit)
- **99** DocTypes, 44 of them child tables
- **13** reports, 3 pages, 3 print formats, 14 workflows

Counted and run on 13 December 2026, after the gap fixes.


**أ. هتقول إيه**

دي الأرقام من الكود نفسه النهارده.


**ب. محتاج تفهم**

الـ 157 اتشغلوا كلهم ونجحوا يوم 13 ديسمبر بعد إصلاح الفجوات (147 تكامل و10 unit). الأرقام الأقدم في الورق (138 و140) كانت قبل إضافة اختبارات بعدها. التعديلات الأخيرة لسه من غير commit، فلو الكود اتغير شغّل الاختبارات تاني قبل ما تقول الرقم.


**ج. هتعرض إيه**

مفيش.


**هـ. أسئلة محتملة**

- س: الاختبارات بتعمل إيه؟
  ج: كل اختبار بيعمل سيناريو ويتأكد من النتيجة أو الرفض، وبعدين يرجّع قاعدة البيانات (rollback).

### Slide 86: Gaps found while preparing: now closed

| Finding | What was done |
|---|---|
| Lead inspector name was empty on job orders | Filled on save; existing job orders updated |
| General Manager could not run Inspection Sales Analysis | Read and report access to Sales Invoice |
| Inspection method was not filled automatically | Filled from the checklist of the equipment type |
| Required instrument category was not enforced | Job order refused without it |
| No Holiday List on the test site | Fri / Sat list set; public holidays still to add |
| Inspectors could open others’ jobs and records | Inspectors see only the jobs they are on |
| Inspector Performance omitted the “To” day | The whole day is now included |
| Managers saw partial or refused inspector reports | All inspectors are listed for the managers |
| A supervisor link showed the wrong name | The correct name is shown |


**أ. هتقول إيه**

دي ملاحظات طلعت وإحنا بنراجع، واتقفلت كلها يوم 13 ديسمبر وليها اختبارات.


**ب. محتاج تفهم**

أماكنها: (1) set_lead_inspector وpatch lead_inspector_name. (2) make_phase8_records. (3) template_method. (4) validate_required_equipment. (5) Inspection Settings.holiday_list (إعداد بيانات، لازم يتعمل تاني على الإنتاج). (6) permission_query_conditions وhas_permission. (7) inspector_performance.py. (8) عمود الموظف Data وصلاحيات قراءة للمديرين. (9) public/js/employee_link.js. التعديلات لسه من غير commit.


**ج. هتعرض إيه**

مفيش.


**هـ. أسئلة محتملة**

- س: اتجربت؟
  ج: أيوه باختبارات آلية وعلى سيرفر الاختبار. التجربة النهائية بتاعتكم في اختبار القبول.

### Slide 87: Open items and limitations

| Item | Status |
|---|---|
| Phase 9 (advanced goals) | On hold, not built; each item needs its own study and approval |
| Outgoing e-mail | A personal Gmail account on the test site; move to a company mailbox |
| Source code | 6 local commits not pushed to GitHub; dashboard changes and gap fixes not yet committed |
| Production set-up | E-mail account, Inspection Settings, holiday list with public holidays, company VAT and CR numbers, users, signatures, master data |
| ZATCA / ETA e-invoicing | Excluded by decision. A ksa_compliance app is installed on the test site: confirm it is intended |
| Data migration from the old system | Dropped by decision |
| Inspection profit | Built and tested: direct cost only, no salaries or overheads |
| Checklist grading (A–D or Pass/Fail) | Both are supported; final choice still open |


**أ. هتقول إيه**

دي الحاجات المفتوحة والحدود بوضوح.


**ب. محتاج تفهم**

git: main متقدم 6 commits عن origin/main، وفيه تعديلات الداشبورد وإصلاحات الفجوات ومجلد docs/ai_context مش متعمل لهم commit (وقت التحضير 13 ديسمبر). شركة الاختبار من غير tax_id. تكلفة الفحص كانت «unresolved» واتقررت يوم 13 ديسمبر واتنفذت في costing.py.


**ج. هتعرض إيه**

قبل العرض: git status وراجع إن السطر ده لسه صحيح.


**هـ. أسئلة محتملة**

- س: ZATCA هنعملها إمتى؟
  ج: مش ضمن النطاق الحالي؛ تتدرس كتطبيق منفصل لو طلبتوها.

### Slide 88: Phase 9: on hold, not implemented

Listed for completeness only. Each item needs study, specification and approval.

- **Field:** Offline mobile app with photo annotation; maps and nearest inspector
- **Trust:** Certified e-signature; certificate tamper-proofing study
- **Intelligence and integration:** Risk and maintenance prediction; external systems; user-designed reports


**أ. هتقول إيه**

المرحلة 9 متأجلة. بنذكرها بس عشان الصورة تكون كاملة.


**ب. محتاج تفهم**

المصدر: BR-P9-Advanced.md. ما تتكلمش عنها كأنها وعد.


**ج. هتعرض إيه**

مفيش.


**هـ. أسئلة محتملة**

- س: ينفع نضيف بند منها دلوقتي؟
  ج: ندرسه لوحده بعد ما نتأكد إن الحالي مطابق ونقفله.

### Slide 89: Thank you

Questions and discussion

- Next step: acceptance testing with the client test guide (docs/client_testing)
- Then production set-up


**أ. هتقول إيه**

شكراً. الخطوة الجاية إنكم تجربوا بنفسكم بدليل اختبار القبول، ونسجل الملاحظات.


**ب. محتاج تفهم**

دليل الاختبار: docs/client_testing/Client-Test-Guide-Phases-0-8.pdf.


**ج. هتعرض إيه**

مفيش.


**هـ. أسئلة محتملة**

- س: ندخل الإنتاج إمتى؟
  ج: بعد الاختبار وقفل الملاحظات وإعداد سيرفر الإنتاج.
