"""Business requirements (Arabic), from docs/business_requirements_ar/source/*.md, as one combined PDF.

    bench --site <site> execute inspection.doc_builder.brd.build

Writes docs/business_requirements_ar/BR-All-Phases.pdf (see books.py); no per-phase PDFs are kept.
"""

import markdown

from inspection.doc_builder import _pdf

STYLE = """
@page { size: A4; margin: 22mm 18mm; }
body { direction: rtl; font-family: "Noto Sans Arabic", "Segoe UI", Tahoma, sans-serif; font-size: 10.5pt; color: #111; }
h1 { font-size: 16pt; margin: 0 0 14px; padding-bottom: 12px; border-bottom: 1.5px solid #111; }
h2 { font-size: 11.5pt; color: #2f6b3f; margin: 18px 0 8px; }
p { margin: 0 0 8px; line-height: 1.7; }
ul { margin: 0 0 8px; padding-right: 22px; }
li { line-height: 1.7; }
"""


def render(source):
	"""The PDF bytes of one markdown source file."""
	with open(source, encoding="utf-8") as handle:
		body = markdown.markdown(handle.read())
	html = f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>{STYLE}</style></head><body>{body}</body></html>'
	return _pdf(html)


def build():
	from inspection.doc_builder.books import build_br_book

	return build_br_book()
