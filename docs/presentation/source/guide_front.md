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
{{SEQUENCE}}

### ترتيب البروفة المقترح
1. **بروفة قراءة فقط** (مفيش أي تغيير): سلايدات {{slide:p0demo}} و{{slide:p1demo}} و{{slide:p3demo}} و{{slide:p4demo}} و{{slide:p5demo}}.
2. **بروفة الديمو الرئيسي** A→D (سلايدات {{slide:demoA}} إلى {{slide:demoD}}). بتستهلك IR-2026-00003، فللتسجيل الفعلي اطلب Re-inspection جديد من البوابة.
3. **المرحلة 6** (سلايدات {{slide:p6demo1}} و{{slide:p6demo2}}).
4. **المرحلة 7** (سلايد {{slide:p7demo2}} وبعده {{slide:p7demo1}}) عشان أرقام مراجعة الإدارة تبان.
5. **المرحلة 8** (سلايد {{slide:p8demo}}) في الآخر عشان الفاتورة والنشاط يظهروا.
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
