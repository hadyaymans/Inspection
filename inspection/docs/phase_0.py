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
	"Inspector": "gs-inspector@example.com",
	"Technical Manager": "gs-technical@example.com",
	"General Manager": "gs-general@example.com",
	"Deputy (Inspector)": "gs-deputy@example.com",
}


def run():
	steps = []

	def step(role, action, story, expected, check):
		story, story_ar = story
		actual, passed = check()
		steps.append(
			{"role": role, "action": action, "story": story, "story_ar": story_ar, "expected": expected, "actual": actual, "passed": passed}
		)

	for label, email in USERS.items():
		_make_user(email, "Inspector" if "Deputy" in label else label)

	docs = {}

	def create(key, user):
		frappe.set_user(user)
		docs[key] = frappe.get_doc({"doctype": "Approval Sample", "title": "Green scenario " + key}).insert()
		return docs[key]

	def act(key, user, action):
		frappe.set_user(user)
		doc = frappe.get_doc("Approval Sample", docs[key].name)
		docs[key] = apply_workflow(doc.as_dict(), action)
		return docs[key]

	def signed(doc):
		row = doc.approval_signatures[-1]
		text = f"{doc.workflow_state}; signed by {row.signer_name}"
		if row.on_behalf_of:
			text += f" on behalf of {frappe.utils.get_fullname(row.on_behalf_of)}"
		return text

	def created():
		doc = create("A", USERS["Inspector"])
		return f"{doc.name}, {doc.workflow_state}", doc.workflow_state == "Draft"

	step("Inspector", "Create a sample document", ("An inspector starts a new document. The system gives it a number and keeps it as a draft until the inspector is ready.", "يبدأ المفتش وثيقة جديدة. يمنحها النظام رقمًا ويبقيها مسودة حتى يصبح المفتش جاهزًا."), "Numbered automatically, state Draft", created)

	for role, action, state, story in (
		("Inspector", "Prepare", "Prepared", ("The work is finished, so the inspector marks it Prepared. From now on its content is locked and carries the inspector's signature.", "انتهى العمل، فيحدده المفتش بأنه «تم إعداده». من الآن يُقفل محتواه ويحمل توقيع المفتش.")),
		("Technical Manager", "Review", "Reviewed", ("The Technical Manager checks what the inspector prepared and, satisfied, signs it as reviewed.", "يدقق المدير الفني ما أعده المفتش، وبعد اقتناعه يوقع بأنه تمت مراجعته.")),
		("General Manager", "Approve", "Approved", ("The General Manager gives the final word. The document now shows who prepared, reviewed and approved it, and when.", "يقول المدير العام الكلمة الأخيرة. تُظهر الوثيقة الآن من أعدها وراجعها واعتمدها ومتى.")),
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
				"delegate": USERS["Deputy (Inspector)"],
				"role": "Technical Manager",
				"document_type": "Approval Sample",
				"from_date": today(),
				"to_date": add_days(today(), 7),
				"reason": "Annual leave",
			}
		).insert()
		doc.submit()
		has_role = "Technical Manager" in frappe.get_roles(USERS["Deputy (Inspector)"])
		return f"{doc.name} submitted; deputy holds Technical Manager", has_role

	step("System Manager", "Delegate the Technical Manager role for 7 days", ("The Technical Manager is going on leave and work must not stop. A deputy is given the reviewing role for seven days only.", "سيذهب المدير الفني في إجازة ويجب ألا يتوقف العمل. يُمنح نائب صلاحية المراجعة لسبعة أيام فقط."), "Deputy may review", delegation)

	def delegated_review():
		create("B", USERS["Inspector"])
		act("B", USERS["Inspector"], "Prepare")
		doc = act("B", USERS["Deputy (Inspector)"], "Review")
		row = doc.approval_signatures[-1]
		return signed(doc), row.on_behalf_of == USERS["Technical Manager"]

	step("Deputy", "Review a second document", ("While the manager is away a new document arrives. The deputy reviews it, and the record says openly on whose behalf.", "تصل وثيقة جديدة أثناء غياب المدير. يراجعها النائب ويذكر السجل صراحةً أنه نيابة عمّن."), "Signature shows 'on behalf of'", delegated_review)

	attachments = []

	def printed():
		frappe.set_user("Administrator")
		html = frappe.get_print("Approval Sample", docs["A"].name, "Approval Sample Sign-off")
		attachments.append(html)
		ok = all(text in html for text in ('id="header-html"', "نموذج الاعتماد", "تم الإعداد"))
		return "Printed document attached after this report", ok

	step("Any", "Print the approved document", ("Someone needs a paper copy for the file. It prints in Arabic and English with the document control box and the signatures.", "يحتاج أحدهم إلى نسخة ورقية للملف. تُطبع بالعربية والإنجليزية مع صندوق ضبط الوثيقة والتوقيعات."), "Bilingual PDF with control box and signatures", printed)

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
