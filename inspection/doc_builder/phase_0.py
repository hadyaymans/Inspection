"""Phase 0 green scenario: sign-off, delegation, bilingual print."""

import frappe
from frappe.model.workflow import apply_workflow
from frappe.utils import add_days, today

TITLE = "Phase 0: Foundations"
TITLE_AR = "المرحلة 0: الأساسيات"
DOC_CODE = "QF-GS-0"
FILE_NAME = "GS-P0-Foundations.pdf"
SCOPE = "Cross-cutting rules: BR7 numbering and control box, BR12 roles, sign-off used by every BRD form, approval delegation."

USERS = {
	"Senior Inspection Engineer": "gs-engineer@example.com",
	"Technical Manager": "gs0-technical@example.com",
	"Quality Manager": "gs-quality@example.com",
	"Deputy (Senior Inspection Engineer)": "gs-deputy@example.com",
}
PREPARER = "Senior Inspection Engineer"
DEPUTY = "Deputy (Senior Inspection Engineer)"


def run():
	steps = []

	def step(role, action, story, expected, check):
		story, story_ar = story
		actual, passed = check()
		steps.append(
			{"role": role, "action": action, "story": story, "story_ar": story_ar, "expected": expected, "actual": actual, "passed": passed}
		)

	for label, email in USERS.items():
		_make_user(email, PREPARER if label == DEPUTY else label)

	docs = {}

	def create(key, user):
		frappe.set_user(user)
		docs[key] = frappe.get_doc(
			{
				"doctype": "Inspection Procedure",
				"procedure_code": f"GS-P0-{key}-{frappe.generate_hash(length=4)}",
				"title": "Overhead crane visual inspection " + key,
			}
		).insert()
		return docs[key]

	def act(key, user, action):
		frappe.set_user(user)
		doc = frappe.get_doc("Inspection Procedure", docs[key].name)
		docs[key] = apply_workflow(doc.as_dict(), action)
		return docs[key]

	def signed(doc):
		row = doc.approval_signatures[-1]
		text = f"{doc.workflow_state}; signed by {row.signer_name}"
		if row.on_behalf_of:
			text += f" on behalf of {frappe.utils.get_fullname(row.on_behalf_of)}"
		return text

	def created():
		doc = create("A", USERS[PREPARER])
		return f"{doc.name}, {doc.workflow_state}", doc.workflow_state == "Draft"

	step(PREPARER, "Create an inspection procedure", ("A senior inspection engineer writes a new inspection procedure. The system numbers it and keeps it as a draft until the engineer is ready.", "يكتب مهندس فحص أقدم إجراء فحص جديدًا. يرقّمه النظام ويبقيه مسودة حتى يصبح المهندس جاهزًا."), "Numbered automatically, state Draft", created)

	for role, action, state, story in (
		(PREPARER, "Prepare", "Prepared", ("The procedure is written, so the engineer marks it Prepared. From now on its content is locked and carries the engineer's signature.", "اكتمل الإجراء، فيحدده المهندس بأنه «تم إعداده». من الآن يُقفل محتواه ويحمل توقيع المهندس.")),
		("Technical Manager", "Review", "Reviewed", ("The Technical Manager checks what the engineer prepared and, satisfied, signs it as reviewed.", "يدقق المدير الفني ما أعده المهندس، وبعد اقتناعه يوقع بأنه تمت مراجعته.")),
		("Quality Manager", "Approve", "Approved", ("The Quality Manager gives the final word. The procedure now shows who prepared, reviewed and approved it, and when.", "يقول مدير الجودة الكلمة الأخيرة. يُظهر الإجراء الآن من أعده وراجعه واعتمده ومتى.")),
	):

		def check(role=role, action=action, state=state):
			doc = act("A", USERS[role], action)
			return signed(doc), doc.workflow_state == state and doc.approval_signatures[-1].user == USERS[role]

		step(role, action, story, f"State {state}; name, role and time stamped by the server", check)

	def delegation():
		frappe.set_user("Administrator")
		doc = frappe.get_doc(
			{
				"doctype": "Approval Delegation",
				"delegator": USERS["Technical Manager"],
				"delegate": USERS[DEPUTY],
				"role": "Technical Manager",
				"document_types": [{"document_type": "Inspection Procedure"}],
				"from_date": today(),
				"to_date": add_days(today(), 7),
				"reason": "Annual leave",
			}
		).insert()
		doc.submit()
		has_role = "Technical Manager" in frappe.get_roles(USERS[DEPUTY])
		return f"{doc.name} submitted; deputy holds Technical Manager", has_role

	step("System Manager", "Delegate the Technical Manager role for 7 days", ("The Technical Manager is going on leave and work must not stop. A deputy is given the reviewing role for seven days only.", "سيذهب المدير الفني في إجازة ويجب ألا يتوقف العمل. يُمنح نائب صلاحية المراجعة لسبعة أيام فقط."), "Deputy may review", delegation)

	def delegated_review():
		create("B", USERS[PREPARER])
		act("B", USERS[PREPARER], "Prepare")
		doc = act("B", USERS[DEPUTY], "Review")
		row = doc.approval_signatures[-1]
		return signed(doc), row.on_behalf_of == USERS["Technical Manager"]

	step("Deputy", "Review a second procedure", ("While the manager is away a new procedure arrives. The deputy reviews it, and the record says openly on whose behalf.", "تصل وثيقة جديدة أثناء غياب المدير. يراجعها النائب ويذكر السجل صراحةً أنه نيابة عمّن."), "Signature shows 'on behalf of'", delegated_review)

	attachments = []

	def signature_is_cleaned():
		import io
		from PIL import Image, ImageDraw
		from inspection.doctype_triggers.core.user.user import make_transparent
		paper = Image.new("RGB", (400, 200), (250, 250, 250))
		ImageDraw.Draw(paper).line((100, 120, 300, 80), fill=(30, 60, 200), width=4)
		buf = io.BytesIO(); paper.save(buf, "JPEG")
		out = Image.open(io.BytesIO(make_transparent(buf.getvalue())))
		return out.mode == "RGBA" and out.getpixel((0, 0))[3] == 0 and out.size[0] < 260

	def printed():
		frappe.set_user("Administrator")
		html = frappe.get_print("Inspection Procedure", docs["A"].name, "Inspection Procedure")
		attachments.append(html)
		delegated = frappe.get_print("Inspection Procedure", docs["B"].name, "Inspection Procedure")
		ok = all(text in html for text in ('id="header-html"', "إجراء الفحص", "تم الإعداد")) and "نيابة عن" in delegated
		clean = signature_is_cleaned()
		return ("Printed document attached after this report; the deputy's review prints 'on behalf of / نيابة عن'; "
				f"an uploaded signature on white paper {'loses its background and margins' if clean else 'kept its background'}"), ok and clean

	step("Any", "Print the approved procedure", ("Someone needs a paper copy for the file. It prints in Arabic and English with the document control box and the signatures.", "يحتاج أحدهم إلى نسخة ورقية للملف. تُطبع بالعربية والإنجليزية مع صندوق ضبط الوثيقة والتوقيعات."), "Bilingual PDF with control box and signatures on a clear background; a delegated signature prints on whose behalf", printed)

	return steps, attachments


def _make_user(email, role):
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": "GS " + email.split("@")[0].removeprefix("gs-").title(),
				"send_welcome_email": 0,
			}
		).insert(ignore_permissions=True)
	frappe.get_doc("User", email).add_roles(role)
