"""Green scenarios (happy path): each built phase is produced by really running the steps.

    bench --site <test-site> execute inspection.doc_builder.build_green_scenario

Runs every built phase and writes the one combined docs/green_scenarios/GS-All-Phases.pdf
(see books.py). The records created while running are rolled back afterwards.
"""

import io

import frappe
from frappe.utils import add_days, formatdate, now_datetime, today
from frappe.utils.pdf import get_chrome_pdf
from pypdf import PdfReader, PdfWriter

from inspection.doc_builder import phase_0, phase_1, phase_2, phase_2b, phase_3, phase_4, phase_5, phase_6, phase_7, phase_8
from inspection.doc_builder.routes import ROUTES

SCENARIOS = {"0": phase_0, "1": phase_1, "2": phase_2, "2b": phase_2b, "3": phase_3, "4": phase_4, "5": phase_5, "6": phase_6, "7": phase_7, "8": phase_8}


def build_green_scenario(phase=None):
	"""Rebuild the combined green scenario book (every phase; `phase` is kept for old commands)."""
	from inspection.doc_builder.books import build_gs_book

	return build_gs_book()


def render_green_scenario(phase):
	"""Run one built phase and return (pdf bytes, passed, total)."""
	scenario = SCENARIOS[str(phase)]
	frappe.db.commit()  # so the rollback below removes only what the scenario creates
	user = frappe.session.user
	try:
		steps, attachments = scenario.run()
		for step, route in zip(steps, ROUTES[str(phase)], strict=True):
			step["route"] = route
		frappe.set_user(user)
		pdf = _render(scenario, steps, attachments)
	finally:
		frappe.set_user(user)
		frappe.db.rollback()
		frappe.clear_cache()
	return pdf, sum(1 for step in steps if step["passed"]), len(steps)


def _render(scenario, steps, attachments):
	html = frappe.render_template(
		"inspection/templates/print/green_scenario.html",
		{
			"scenario": scenario,
			"steps": steps,
			"passed": sum(1 for step in steps if step["passed"]),
			"run_date": formatdate(today(), "dd-MM-yyyy"),
			"run_time": now_datetime().strftime("%H:%M"),
			"site": frappe.local.site,
		},
	)
	writer = PdfWriter()
	for part in (_pdf(html), *(_pdf(attachment) for attachment in attachments)):
		writer.append(PdfReader(io.BytesIO(part)))
	output = io.BytesIO()
	writer.write(output)
	return output.getvalue()


def _pdf(html):
	return get_chrome_pdf(None, html, {}, None, pdf_generator="chrome")
