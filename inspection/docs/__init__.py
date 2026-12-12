"""Green scenario (happy path) PDFs: each one is produced by really running the steps.

    bench --site <test-site> execute inspection.docs.build_green_scenario --kwargs "{'phase': '0'}"

The records created while running are rolled back afterwards.
"""

import io
import os

import frappe
from frappe.utils import add_days, formatdate, now_datetime, today
from frappe.utils.pdf import get_chrome_pdf
from pypdf import PdfReader, PdfWriter

from inspection.docs import phase_0, phase_1, phase_2, phase_2b
from inspection.docs.routes import ROUTES

SCENARIOS = {"0": phase_0, "1": phase_1, "2": phase_2, "2b": phase_2b}


def build_green_scenario(phase="0"):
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

	folder = os.path.join(os.path.dirname(frappe.get_app_path("inspection")), "docs", "green_scenarios", "pdf")
	os.makedirs(folder, exist_ok=True)
	path = os.path.join(folder, scenario.FILE_NAME)
	with open(path, "wb") as handle:
		handle.write(pdf)
	return path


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
