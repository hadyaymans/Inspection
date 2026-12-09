"""The story told for each step of the planned scenarios, in the same order as planned.SCENARIOS."""

STORIES = {
	"1": [
		"The company is about to start inspecting overhead cranes. The administrator teaches the system what a crane is: a category, a type, and the details every crane carries, such as capacity and span.",
		"An inspector needs to know where the line between safe and unsafe lies. The Technical Manager records the reference standard and the limit a measurement must stay within.",
		"With the standard in place, the Technical Manager defines how the crane will be examined and what kind of inspection it is.",
		"The Technical Manager then writes the questions the inspector will answer on site. Once approved, version 1 becomes the only form anyone can use.",
		"A client has a crane at one of their sites. The administrator records the site and the crane with its serial number, so its history has a home.",
		"The inspector will carry a measuring instrument to site. The administrator registers it and its calibration, so everyone can see until when its readings can be trusted.",
		"Finally, the Technical Manager records what the inspector is competent to do and authorizes them to inspect cranes. The stage is set for the first job.",
		"Someone notices the crane type was saved with the wrong code. Codes cannot be typed over, so the administrator renames the record instead, and the client crane that uses it follows the new code.",
	],
	"2": [
		'One morning a client calls: their crane is due for inspection. A sales officer writes the call down as an Inspection Request, so it cannot be forgotten, and passes it to the Technical Manager.',
		'The Technical Manager decides what the inspection must cover and approves the request as a Service Order. From now on nobody can change it quietly.',
		'Sales turns the service order into a quotation without retyping anything: one line per crane, 15% VAT and a validity date are added by the system.',
		'The client says yes and sends a purchase order (LPO). Sales records it and creates the Sales Order: the work is now committed. Without the LPO the system will not accept it.',
		'Before choosing, the Technical Manager sees that the system protects the company: a trainee without authorization and a load cell out of calibration are both turned away.',
		'The Technical Manager picks a day, the authorized inspector and a calibrated load cell, and issues the Job Order. The same inspector cannot be booked twice at the same time.',
		'On site the inspector starts the job and works through the checklist point by point, enters the measurements and attaches photos. Everything is within limits.',
		'Before leaving, the inspector writes the preliminary site report and closes the visit. From this moment the final report is due within 48 working hours.',
		'A senior engineer reads the checklist as a second pair of eyes and signs that it has been reviewed. The inspector may not review his own work.',
		'The Technical Manager, a third person, approves it. The system issues a Safe certificate valid for 12 months, with a QR code that proves it is genuine.',
		'The certificate goes to the client by email, and the system remembers when and to whom it was sent.',
		"Behind the scenes the crane's record is updated and the job is closed on time, so the system already knows when the crane must be inspected again.",
		'The accountant finds the finished job in the register and invoices it. The story that began with a phone call is complete.',
	],
	"M": [
		"The company is leaving its old system but not its history. The administrator first rehearses the move on the test site and collects every error.",
		"The administrator counts what arrived against what was there before: customers, equipment, certificates.",
		"The Technical Manager opens a handful of records and compares them field by field with the old system.",
		"Mistakes happen, so the import is run again to prove that it does not create a second copy of anything.",
		"A client holds a certificate printed long ago. They enter its number and serial, and the new system still recognises it.",
	],
	"3": [
		"A client wants their certificates without calling the office. They log in and see their own company's documents and nobody else's.",
		"They search for the crane they care about, open its certificate and download it.",
		"An auditor is visiting them tomorrow, so they download several certificates as one file and a list in Excel.",
		"One crane is coming up for inspection. They ask for it straight from the equipment list, and the request reaches sales already filled in.",
		"For equipment they have not noticed, the system sends an email before the certificate expires.",
		"On site, someone scans the QR code on the certificate and sees at once that it is valid, without seeing anything private.",
	],
	"4": [
		"The Technical Manager asks which instruments will need calibration soon, and the system answers three months ahead.",
		"A calibration laboratory is needed. Procurement registers it, and only after the General Manager approves it can it be used.",
		"Procurement asks for a price, compares the offers and places the order with the approved laboratory.",
		"The instrument comes back with its certificate. The Technical Manager checks it, and the new expiry date appears on the instrument.",
		"Procurement rates how the laboratory performed, which counts the next time a supplier is chosen.",
		"Each quarter the Technical Manager confirms the company has the people, tools and documents to do the work it sells.",
	],
	"5": [
		"The workload is growing. HR gets the staffing plan approved and advertises for an inspection engineer.",
		"A candidate reads the advertisement and applies.",
		"The Technical Manager interviews the candidate and scores them: qualified.",
		"HR makes an offer, the candidate accepts, and their first-day onboarding begins.",
		"The new engineer attends training and says how useful it was. Both are kept on their file.",
		"After watching them work, the Technical Manager confirms they are ready and authorizes them to inspect.",
		"A new job arrives, and for the first time the new inspector's name can be chosen for it.",
	],
	"6": [
		"The Quality Manager writes a new procedure, gets it approved and hands it to those who must follow it.",
		"Practice shows it can be better. A new revision replaces the old one, which is kept but no longer used.",
		"A client is unhappy. The Quality Manager registers the complaint, confirms it is valid and tells the client it is being handled.",
		"Someone not involved in the work investigates, finds the root cause and writes a nonconformity report.",
		"Corrective action is agreed, and it is followed up three times so it does not fade away.",
		"The fix works. The client confirms they are satisfied and the complaint is closed.",
		"Months later an assessor asks for the evidence. It is all listed in the Master List of Records.",
	],
	"7": [
		"The Quality Manager plans the year's internal audits and tells each department when to expect one.",
		"The auditor works through their checklist and finds one gap, which immediately becomes a nonconformity to fix.",
		"Management meets to review the year. The figures they need are already gathered, and they leave with agreed actions.",
		"A risk is spotted before it causes harm. It is scored, a treatment is chosen and its indicator is watched.",
		"An employee declares in writing that nothing will sway their judgement.",
		"At their next login the employee reads the quality policy and confirms they have understood it.",
	],
	"8": [
		"The General Manager sets the year's goals and breaks them into quarters, months and weeks.",
		"At the end of each day the inspector notes what was done. Once approved, it moves the annual plan forward.",
		"The General Manager compares what was planned with what was achieved and sees where they differ.",
		"The accountant invoices a completed job with 15% VAT, and the entries land in the right accounts.",
		"The invoice is sent to the ZATCA test environment and comes back accepted, with its QR code.",
		"Sales checks its target against reality, and the numbers agree with the invoices.",
	],
	"9": [
		"The inspector opens the day's job in the office, then drives to a site with no network.",
		"They complete the checklist and take photos as usual. Nothing is lost.",
		"Back in coverage, the work reaches the office once, complete and without copies.",
	],
	"ALL": [
		"Our story begins with a new colleague: hired, trained and authorized to inspect.",
		"Before their first visit, the instrument they will carry is calibrated.",
		"A client calls. The request travels through quotation, order, site visit and review until a certificate is issued.",
		"The client finds the certificate in the portal and checks that it is genuine.",
		"Later the client raises a complaint. It is investigated, corrected and closed.",
		"The complaint is not forgotten: it is on the table at the audit and the management review.",
		"At year end the General Manager sees all of this work reflected in the plans and sales reports.",
	],
}

# Arabic version of each story, in the same order.
STORIES_AR = {
	"1": [
		"الشركة على وشك البدء في فحص الرافعات العلوية. يعرّف مدير النظام ما هي الرافعة: فئة ونوع والبيانات التي تحملها كل رافعة، مثل الحمولة والباع.",
		"يحتاج المفتش إلى معرفة الحد الفاصل بين الآمن وغير الآمن. يسجل المدير الفني المعيار المرجعي والحد الذي يجب أن تبقى القياسات ضمنه.",
		"بعد تسجيل المعيار، يحدد المدير الفني طريقة فحص الرافعة ونوع الفحص.",
		"ثم يكتب المدير الفني الأسئلة التي سيجيب عنها المفتش في الموقع. بعد اعتمادها يصبح الإصدار 1 هو النموذج الوحيد المسموح باستخدامه.",
		"لدى أحد العملاء رافعة في أحد مواقعه. يسجل مدير النظام الموقع والرافعة برقمها التسلسلي ليكون لتاريخها مكان.",
		"سيحمل المفتش جهاز قياس إلى الموقع. يسجله مدير النظام مع معايرته ليعرف الجميع إلى متى يمكن الوثوق بقراءاته.",
		"أخيرًا يسجل المدير الفني كفاءة المفتش ويفوضه بفحص الرافعات. أصبح كل شيء جاهزًا لأول مهمة.",
		"يلاحظ أحدهم أن نوع الرافعة حُفظ برمز خاطئ. لا يمكن الكتابة فوق الرمز، فيعيد مدير النظام تسمية السجل، وتتبع رافعة العميل التي تستخدمه الرمز الجديد.",
	],
	"2": [
		'ذات صباح يتصل عميل: حان موعد فحص رافعته. يدوّن موظف المبيعات المكالمة طلبَ فحص حتى لا تُنسى، ويحيله إلى المدير الفني.',
		'يحدد المدير الفني نطاق الفحص ويعتمد الطلب أمرَ خدمة، فلا يمكن لأحد تعديله بعد ذلك دون أثر.',
		'تحوّل المبيعات أمر الخدمة إلى عرض سعر دون إعادة إدخال أي بيانات: يضيف النظام سطرًا لكل رافعة وضريبة 15% وتاريخ صلاحية.',
		'يوافق العميل ويرسل أمر الشراء. تسجله المبيعات وتنشئ أمر البيع، فيصبح العمل ملزمًا. ولا يقبل النظام أمر البيع دون أمر الشراء.',
		'قبل الاختيار يرى المدير الفني كيف يحمي النظام الشركة: يُرفض متدرب غير مخوّل، ويُرفض جهاز قياس انتهت معايرته.',
		'يختار المدير الفني يومًا والمفتش المخوّل وجهاز قياس معايَرًا، ويصدر أمر العمل. ولا يمكن حجز المفتش نفسه مرتين في الوقت نفسه.',
		'في الموقع يبدأ المفتش العمل ويمر على قائمة الفحص بندًا بندًا، ويدخل القياسات ويرفق الصور. كل شيء ضمن الحدود.',
		'قبل المغادرة يكتب المفتش تقرير الموقع المبدئي ويغلق الزيارة. ومن هذه اللحظة يجب إصدار التقرير النهائي خلال 48 ساعة عمل.',
		'يقرأ مهندس الفحص الأول قائمة الفحص عينًا ثانية ويوقّع بأنها روجعت. ولا يجوز للمفتش مراجعة عمله.',
		'يعتمدها المدير الفني، وهو شخص ثالث، فيصدر النظام شهادة «آمن» صالحة لمدة 12 شهرًا مع رمز QR يثبت صحتها.',
		'تُرسل الشهادة إلى العميل بالبريد الإلكتروني، ويحتفظ النظام بتاريخ الإرسال والمرسل إليه.',
		'في الخلفية يُحدَّث سجل الرافعة ويُغلق أمر العمل في موعده، فيعرف النظام من الآن متى يجب فحصها مرة أخرى.',
		'يجد المحاسب العمل المنجز في السجل ويصدر فاتورته. اكتملت القصة التي بدأت بمكالمة هاتفية.',
	],
	"M": [
		"تترك الشركة نظامها القديم دون أن تترك تاريخها. يجري مدير النظام أولًا تجربة للنقل على موقع الاختبار ويجمع كل الأخطاء.",
		"يقارن مدير النظام أعداد ما وصل بما كان موجودًا: العملاء والمعدات والشهادات.",
		"يفتح المدير الفني عينة من السجلات ويقارنها بالنظام القديم حقلًا بحقل.",
		"الأخطاء واردة، لذلك يُعاد تشغيل الاستيراد لإثبات أنه لا ينشئ نسخة ثانية من أي سجل.",
		"يحمل عميل شهادة طُبعت منذ زمن. يدخل رقمها والرقم التسلسلي فيتعرف عليها النظام الجديد."
	],
	"3": [
		"يريد العميل شهاداته دون الاتصال بالمكتب. يسجل الدخول فيرى وثائق شركته فقط دون غيرها.",
		"يبحث عن الرافعة التي تهمه ويفتح شهادتها وينزلها.",
		"سيزوره مدقق غدًا، فينزل عدة شهادات في ملف واحد وقائمة بصيغة Excel.",
		"اقترب موعد فحص إحدى الرافعات. يطلب الفحص مباشرة من قائمة المعدات فيصل الطلب إلى المبيعات معبأً مسبقًا.",
		"أما المعدات التي لم ينتبه لها، فيرسل النظام رسالة قبل انتهاء صلاحية شهادتها.",
		"في الموقع يمسح شخص رمز الاستجابة السريعة على الشهادة فيرى فورًا أنها صالحة دون الاطلاع على أي بيانات خاصة."
	],
	"4": [
		"يسأل المدير الفني عن الأجهزة التي ستحتاج إلى معايرة قريبًا، فيجيب النظام قبل الموعد بثلاثة أشهر.",
		"هناك حاجة إلى مختبر معايرة. تسجله المشتريات ولا يمكن التعامل معه إلا بعد اعتماد المدير العام.",
		"تطلب المشتريات عرض سعر وتقارن العروض وتصدر أمر الشراء للمختبر المعتمد.",
		"يعود الجهاز مع شهادته. يدققها المدير الفني فيظهر تاريخ الانتهاء الجديد على الجهاز.",
		"تقيّم المشتريات أداء المختبر، ويُحتسب التقييم عند اختيار المورد في المرة القادمة.",
		"في كل ربع سنة يؤكد المدير الفني أن لدى الشركة الأشخاص والأدوات والوثائق اللازمة للأعمال التي تبيعها."
	],
	"5": [
		"حجم العمل يتزايد. تعتمد الموارد البشرية خطة التوظيف وتعلن عن وظيفة مهندس فحص.",
		"يقرأ أحد المرشحين الإعلان ويتقدم للوظيفة.",
		"يقابل المدير الفني المرشح ويقيّمه: مؤهل.",
		"تقدم الموارد البشرية العرض فيقبله المرشح وتبدأ تهيئته في يومه الأول.",
		"يحضر المهندس الجديد التدريب ويبدي رأيه في فائدته، ويُحفظ الاثنان في ملفه.",
		"بعد متابعة عمله يؤكد المدير الفني جاهزيته ويفوضه بإجراء الفحص.",
		"تصل مهمة جديدة، ولأول مرة يمكن اختيار اسم المفتش الجديد لها."
	],
	"6": [
		"يكتب مدير الجودة إجراءً جديدًا ويعتمده ويسلمه لمن يجب عليهم اتباعه.",
		"يتبين من التطبيق إمكانية تحسينه. يحل إصدار معدل محل القديم الذي يُحفظ ولا يُستخدم.",
		"أحد العملاء غير راضٍ. يسجل مدير الجودة الشكوى ويتحقق من صحتها ويبلغ العميل بأنها قيد المعالجة.",
		"يحقق شخص لم يشارك في العمل، فيحدد السبب الجذري ويكتب تقرير عدم المطابقة.",
		"يُتفق على الإجراء التصحيحي ويُتابع ثلاث مرات حتى لا يُهمل.",
		"نجح الحل. يؤكد العميل رضاه وتُغلق الشكوى.",
		"بعد أشهر يطلب المقيّم الدليل، فيجده مدرجًا كاملًا في القائمة الرئيسية للسجلات."
	],
	"7": [
		"يخطط مدير الجودة للتدقيق الداخلي خلال العام ويبلغ كل قسم بموعده.",
		"يعمل المدقق على قائمة التدقيق ويجد ثغرة واحدة تتحول فورًا إلى حالة عدم مطابقة يجب إصلاحها.",
		"تجتمع الإدارة لمراجعة العام. البيانات المطلوبة مجمعة مسبقًا، ويخرجون بإجراءات متفق عليها.",
		"يُرصد خطر قبل أن يسبب ضررًا. يُقيَّم ويُختار أسلوب معالجته ويُراقب مؤشره.",
		"يقر الموظف كتابيًا بأن لا شيء سيؤثر على حكمه المهني.",
		"عند دخوله التالي يقرأ الموظف سياسة الجودة ويؤكد فهمه لها."
	],
	"8": [
		"يحدد المدير العام أهداف العام ويقسمها إلى أرباع وأشهر وأسابيع.",
		"في نهاية كل يوم يدوّن المفتش ما أنجزه، وبعد اعتماده تتقدم نسبة الخطة السنوية.",
		"يقارن المدير العام بين المخطط والمنجز ويرى مواضع الاختلاف.",
		"يصدر المحاسب فاتورة لمهمة منجزة بضريبة 15% فتُرحَّل القيود إلى الحسابات الصحيحة.",
		"تُرسل الفاتورة إلى بيئة الاختبار في هيئة الزكاة والضريبة والجمارك فتعود مقبولة مع رمز الاستجابة السريعة.",
		"تقارن المبيعات هدفها بالواقع، فتتطابق الأرقام مع الفواتير."
	],
	"9": [
		"يفتح المفتش مهمة اليوم في المكتب ثم يتوجه إلى موقع لا تتوفر فيه شبكة.",
		"يعبئ قائمة الفحص ويلتقط الصور كالمعتاد دون أن يضيع شيء.",
		"عند عودة الاتصال يصل العمل إلى المكتب مرة واحدة كاملًا دون تكرار."
	],
	"ALL": [
		"تبدأ قصتنا بزميل جديد: يُوظَّف ويُدرَّب ويُفوَّض بالفحص.",
		"قبل زيارته الأولى يُعاير الجهاز الذي سيحمله.",
		"يتصل عميل. ينتقل الطلب عبر عرض السعر وأمر البيع وزيارة الموقع والمراجعة حتى تصدر الشهادة.",
		"يجد العميل الشهادة في البوابة ويتحقق من صحتها.",
		"لاحقًا يقدم العميل شكوى، فيُحقق فيها وتُصحَّح وتُغلق.",
		"لا تُنسى الشكوى: فهي مطروحة في التدقيق ومراجعة الإدارة.",
		"في نهاية العام يرى المدير العام كل هذا العمل منعكسًا في الخطط وتقارير المبيعات."
	]
}
