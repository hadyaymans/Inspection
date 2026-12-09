"""Business requirement PDFs (Arabic), built from docs/business_requirements_ar/source/*.md.

    bench --site <site> execute inspection.docs.brd.build --kwargs "{'name': 'BR-P0-Foundations'}"

Leave out name to rebuild every file.
"""

import glob
import os

import frappe
import markdown

from inspection.docs import _pdf

STYLE = """
@page { size: A4; margin: 22mm 18mm; }
body { direction: rtl; font-family: "Noto Sans Arabic", "Segoe UI", Tahoma, sans-serif; font-size: 10.5pt; color: #111; }
h1 { font-size: 16pt; margin: 0 0 14px; padding-bottom: 12px; border-bottom: 1.5px solid #111; }
h2 { font-size: 11.5pt; color: #2f6b3f; margin: 18px 0 8px; }
p { margin: 0 0 8px; line-height: 1.7; }
ul { margin: 0 0 8px; padding-right: 22px; }
li { line-height: 1.7; }
"""


def build(name=None):
	folder = os.path.join(os.path.dirname(frappe.get_app_path("inspection")), "docs", "business_requirements_ar")
	sources = sorted(glob.glob(os.path.join(folder, "source", f"{name or '*'}.md")))
	if not sources:
		frappe.throw(f"No source named {name}")
	paths = []
	for source in sources:
		with open(source, encoding="utf-8") as handle:
			body = markdown.markdown(handle.read())
		html = f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>{STYLE}</style></head><body>{body}</body></html>'
		path = os.path.join(folder, os.path.basename(source)[:-3] + ".pdf")
		with open(path, "wb") as handle:
			handle.write(_pdf(html))
		paths.append(path)
	return paths
