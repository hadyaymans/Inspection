"""Management Review (ISO/IEC 17020 8.5). Held at least once every 12 months. The period starts the day after the
previous review. On creation, and with Refresh Data, the system fills every agenda item of 8.5.2 with the figures of
the period, so no one has to gather them by hand. Decisions are followed up after the minutes are approved; open
decisions of the previous review are the first agenda item of the next one."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, add_months, cint, date_diff, flt, getdate, today

from inspection.inspection.doctype.corrective_action.corrective_action import notify_role


def review_interval():
	return cint(frappe.db.get_single_value("Inspection Settings", "management_review_months")) or 12


def last_review(before=None, exclude=None):
	filters = {"docstatus": 1}
	if before:
		filters["meeting_date"] = ("<", before)
	if exclude:
		filters["name"] = ("!=", exclude)
	return frappe.db.get_value("Management Review", filters, ["name", "meeting_date"], as_dict=True,
							   order_by="meeting_date desc")


class ManagementReview(Document):
	def before_validate(self):
		self.meeting_date = self.meeting_date or today()
		previous = last_review(self.meeting_date, self.name)
		self.previous_review = previous.name if previous else None
		if not self.period_from:
			self.period_from = add_days(previous.meeting_date, 1) if previous else add_months(self.meeting_date, -12)
		self.period_to = self.period_to or self.meeting_date
		self.months_since_previous = (
			round(date_diff(self.meeting_date, previous.meeting_date) / 30.44) if previous else None
		)
		self.next_review_due = add_months(self.meeting_date, review_interval())
		if not self.inputs:
			self.collect_data()

	def validate(self):
		if getdate(self.period_from) > getdate(self.period_to):
			frappe.throw(_("The period cannot end before it starts."))
		self.count_open()

	def before_update_after_submit(self):
		for d in self.decisions:
			if d.status == "Done" and not d.completed_on:
				d.completed_on = today()
		self.count_open()

	def before_submit(self):
		if not self.decisions:
			frappe.throw(_("Record at least one decision or action of the review."))

	def count_open(self):
		self.open_decisions = sum(1 for d in self.decisions if d.status == "Open")

	@frappe.whitelist()
	def refresh_data(self):
		self.check_permission("write")
		self.collect_data()
		self.save()

	def collect_data(self):
		"""Fill the 8.5.2 agenda with the figures of the period. Discussion already written is kept."""
		kept = {r.topic: r.discussion for r in self.inputs}
		self.set("inputs", [])
		for topic, ref, data in gather(self.period_from, self.period_to, self.previous_review):
			self.append("inputs", {"topic": topic, "iso_ref": ref, "data_summary": data, "discussion": kept.get(topic)})


def gather(start, end, previous=None):
	"""(topic, clause, text) for every agenda item of ISO/IEC 17020 8.5.2."""
	period = ("between", [start, end])
	count = frappe.db.count
	rows = []

	if previous:
		decisions = frappe.get_all("Quality Meeting Decision", filters={"parent": previous, "parenttype": "Management Review"},
								   fields=["decision", "status"])
		done = sum(1 for d in decisions if d.status == "Done")
		still = [d.decision for d in decisions if d.status == "Open"]
		text = _("{0} decisions of {1}: {2} done, {3} open.").format(len(decisions), previous, done, len(still))
		if still:
			text += " " + _("Open: {0}").format("; ".join(s[:60] for s in still))
	else:
		text = _("First management review: no earlier decisions.")
	rows.append((_("Actions from previous management reviews"), "8.5.2 a", text))

	rows.append((_("Changes in internal and external issues"), "8.5.2 b", _("To be presented by the General Manager.")))

	jobs = count("Inspection Work Order", {"docstatus": 1, "completed_on": period})
	late = count("Inspection Work Order", {"docstatus": 1, "completed_on": period, "report_status": "Late"})
	certs = count("Inspection Certificate", {"docstatus": 1, "issue_date": period, "document_type": "Certificate"})
	reports = count("Inspection Certificate", {"docstatus": 1, "issue_date": period, "document_type": "Report"})
	on_time = round(100 * (jobs - late) / jobs) if jobs else 0
	rows.append((_("Fulfilment of objectives"), "8.5.2 c",
				 _("Reports on time: {0}% ({1} of {2} late). Other objectives to be presented by the Quality Manager.").format(
					 on_time, late, jobs)))
	rows.append((_("Changes in the volume and type of work"), "8.5.2 i",
				 _("{0} job orders completed; {1} certificates and {2} unsafe reports issued.").format(jobs, certs, reports)))

	current = count("Quality Document", {"docstatus": 1, "document_status": "Current"})
	overdue = count("Quality Document", {"docstatus": 1, "document_status": "Current", "next_review_date": ("<", today())})
	changed = count("Quality Document", {"docstatus": 1, "approved_on": period})
	rows.append((_("Suitability of policies and procedures"), "8.5.2 d",
				 _("{0} current documents, {1} overdue for review; {2} versions approved in the period.").format(
					 current, overdue, changed)))

	audits = count("Internal Audit", {"docstatus": 1, "audit_date": period})
	audit_names = frappe.get_all("Internal Audit", filters={"docstatus": 1, "audit_date": period}, pluck="name")
	ncs = obs = 0
	if audit_names:
		results = frappe.get_all("Internal Audit Checklist Item", filters={"parent": ("in", audit_names)}, pluck="result")
		ncs, obs = results.count("Nonconformity"), results.count("Observation")
	rows.append((_("Results of internal audits"), "8.5.2 e",
				 _("{0} audits done: {1} nonconformities, {2} observations.").format(audits, ncs, obs)))

	raised = count("Corrective Action", {"creation": period})
	closed = count("Corrective Action", {"status": "Closed", "closed_on": period})
	not_effective = count("Corrective Action", {"status": "Not Effective", "modified": period})
	open_late = count("Corrective Action", {"status": ("in", ("Open", "In Progress")), "due_date": ("<", today())})
	ncrs = count("Nonconformity Report", {"raised_on": period})
	rows.append((_("Corrective actions and nonconformities"), "8.5.2 f",
				 _("{0} nonconformities; {1} corrective actions raised, {2} closed effective, {3} not effective, "
				   "{4} now overdue.").format(ncrs, raised, closed, not_effective, open_late)))

	rows.append((_("Assessments by external bodies"), "8.5.2 g", _("To be presented by the Quality Manager.")))

	surveys = frappe.get_all("Customer Satisfaction Survey", filters={"survey_date": period}, fields=["average_score", "result"])
	avg = round(sum(flt(s.average_score) for s in surveys) / len(surveys), 1) if surveys else 0
	unhappy = sum(1 for s in surveys if s.result == "Dissatisfied")
	rows.append((_("Feedback from customers and personnel"), "8.5.2 h",
				 _("{0} satisfaction surveys, average {1}%, {2} dissatisfied.").format(len(surveys), avg, unhappy)))

	received = count("Inspection Complaint", {"received_on": period})
	justified = count("Inspection Complaint", {"received_on": period, "justified": "Justified"})
	still_open = count("Inspection Complaint", {"status": ("!=", "Closed")})
	appeals = count("Inspection Complaint", {"received_on": period, "case_type": "Appeal"})
	rows.append((_("Complaints and appeals"), "8.5.2 j",
				 _("{0} received ({1} appeals), {2} justified; {3} not yet closed.").format(
					 received, appeals, justified, still_open)))

	effective = count("Corrective Action", {"effectiveness_result": "Effective", "verified_on": period})
	checked = count("Corrective Action", {"effectiveness_result": ("in", ("Effective", "Not Effective")), "verified_on": period})
	rate = round(100 * effective / checked) if checked else 0
	rows.append((_("Effectiveness of improvements"), "8.5.2 k",
				 _("{0} of {1} verified actions effective ({2}%).").format(effective, checked, rate)))

	inspectors = count("Employee", {"is_inspector": 1, "status": "Active"})
	expiring = count("Inspector Authorization", {"docstatus": 1, "valid_to": ("between", [today(), add_days(today(), 60)])})
	out = count("Asset", {"service_status": "Out of Service", "docstatus": 1})
	cal = count("Asset", {"calibration_status": ("in", ("Due", "Expired")), "docstatus": 1})
	year = getdate(end).year
	progress = frappe.db.get_value("Training Plan", {"year": year, "docstatus": 1}, "progress")
	rows.append((_("Adequacy of resources"), "8.5.2 l",
				 _("{0} active inspectors, {1} authorizations expiring in 60 days; {2} instruments out of service, "
				   "{3} due or expired for calibration; training plan {4}: {5}% done.").format(
					 inspectors, expiring, out, cal, year, flt(progress))))

	risks = frappe.get_all("Risk", filters={"status": ("!=", "Closed")}, fields=["level", "category"])
	high = sum(1 for r in risks if r.level == "High")
	imp = sum(1 for r in risks if r.category == "Impartiality")
	rows.append((_("Results of risk identification"), "8.5.2 m",
				 _("{0} open risks and opportunities: {1} high, {2} about impartiality.").format(len(risks), high, imp)))

	visits = frappe.get_all("Surprise Visit", filters={"visit_date": period}, pluck="result")
	rows.append((_("Assurance of the validity of results (surprise visits)"), "6.1.9",
				 _("{0} surprise visits: {1} satisfactory, {2} need improvement, {3} unsatisfactory.").format(
					 len(visits), visits.count("Satisfactory"), visits.count("Needs Improvement"),
					 visits.count("Unsatisfactory"))))

	staff = count("Employee", {"status": "Active", "user_id": ("is", "set")})
	declared = count("Impartiality Declaration", {"docstatus": 1, "year": year})
	relations = count("Inspector Conflict of Interest", {})
	meetings = count("Impartiality Committee Meeting", {"docstatus": 1, "meeting_date": period})
	rows.append((_("Impartiality and confidentiality"), "4.1, 4.2",
				 _("{0} of {1} staff signed the {2} declaration; {3} relationships registered; {4} impartiality "
				   "committee meetings.").format(declared, staff, year, relations, meetings)))
	return rows


def due_alerts():
	"""Daily: remind the General and Quality Managers before the 12 months run out, and chase open decisions."""
	months = review_interval()
	notice = cint(frappe.db.get_single_value("Inspection Settings", "management_review_notice_days")) or 30
	last = last_review()
	due = add_months(last.meeting_date, months) if last else None
	if not due or date_diff(due, today()) <= notice:
		subject = (_("Management review due by {0} (12 months after {1})").format(frappe.format(due, "Date"), last.name)
				   if due else _("No management review has been held yet"))
		for role in ("General Manager", "Quality Manager"):
			notify_role(role, subject, "Management Review", last.name if last else None)
	for parenttype in ("Management Review", "Impartiality Committee Meeting"):
		for d in frappe.get_all("Quality Meeting Decision",
								filters={"parenttype": parenttype, "status": "Open", "due_date": ("<", today()), "docstatus": 1},
								fields=["parent", "decision", "responsible", "due_date"]):
			user = frappe.db.get_value("Employee", d.responsible, "user_id") if d.responsible else None
			subject = _("Decision of {0} was due on {1}: {2}").format(d.parent, frappe.format(d.due_date, "Date"), d.decision[:60])
			notify_role("Quality Manager", subject, parenttype, d.parent, extra_users=[user])
