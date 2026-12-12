"""Combined documents: every BR in one PDF, every green scenario in one PDF, and the client test guide.

    bench --site <site> execute inspection.doc_builder.books.build_br_book
    bench --site <site> execute inspection.doc_builder.books.build_gs_book
    bench --site <site> execute inspection.doc_builder.books.build_client_test

Each book is a cover with an index (title, status, first page), then the documents in phase order,
with one PDF bookmark per document. Only the books are kept: no per-phase PDF files (user, 2026-12-12).
The BR parts come from their markdown sources; the green scenarios of the built phases are really run.
"""

import io
import os

import frappe
import markdown
from frappe.utils import formatdate, today
from pypdf import PdfReader, PdfWriter

from inspection.doc_builder import _pdf
from inspection.doc_builder import brd, planned

# Phase order, the phases already built, and the green scenario file and title of each.
ORDER = ["P0", "P1", "P2", "P2b", "P3", "P4", "P5", "P6", "P7", "P8", "P9", "M"]
BUILT = {"P0", "P1", "P2", "P2b", "P3", "P4", "P5", "P6", "P7"}
GS = {
	"P0": ("0", "المرحلة 0: الأساسيات"),
	"P1": ("1", "المرحلة 1: البيانات الأساسية للفحص"),
	"P2": ("2", "المرحلة 2: من الطلب إلى الشهادة"),
	"P2b": ("2b", "المرحلة 2ب: تبسيط العمل وتقليل الشاشات"),
	"P3": ("3", "المرحلة 3: بوابة العملاء"),
	"P4": ("4", "المرحلة 4: المعدات والموردون"),
	"P5": ("5", "المرحلة 5: الموارد البشرية والكفاءة"),
	"P6": ("6", "المرحلة 6: ضبط الوثائق والشكاوى"),
	"P7": ("7", "المرحلة 7: التدقيق والمراجعة والمخاطر"),
	"P8": ("8", "المرحلة 8: الخطط والمالية"),
	"P9": ("9", "المرحلة 9: الأهداف المتقدمة"),
	"M": ("M", "مسار M: ترحيل البيانات من النظام الحالي"),
	"ALL": ("ALL", "السيناريو الشامل للنظام"),
}

COVER_STYLE = """
@page { size: A4; margin: 22mm 18mm; }
body { direction: rtl; font-family: "Noto Sans Arabic", "Segoe UI", Tahoma, sans-serif; font-size: 10.5pt; color: #111; }
h1 { font-size: 20pt; margin: 40px 0 6px; }
.sub { color: #555; margin: 0 0 28px; padding-bottom: 14px; border-bottom: 1.5px solid #111; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: right; padding: 7px 8px; border-bottom: 1px solid #ddd; }
th { font-size: 9.5pt; color: #555; border-bottom: 1.5px solid #111; }
td.num { text-align: left; width: 60px; }
.done { color: #2f6b3f; font-weight: 600; }
.plan { color: #8a6d00; }
.note { margin-top: 22px; font-size: 9.5pt; color: #555; line-height: 1.7; }
"""


def _root():
	return os.path.dirname(frappe.get_app_path("inspection"))


def _cover(title, subtitle, rows, note, numbers):
	body = "".join(
		f"<tr><td>{i + 1}</td><td>{label}</td>"
		f"<td class=\"{'done' if built else 'plan'}\">{'مكتملة ونُفّذت' if built else 'مخطط لها'}</td>"
		f"<td class=\"num\">{number}</td></tr>"
		for i, ((label, built, _), number) in enumerate(zip(rows, numbers, strict=True))
	)
	html = (
		f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>{COVER_STYLE}</style></head><body>'
		f"<h1>{title}</h1><p class=\"sub\">{subtitle} · {formatdate(today(), 'dd-MM-yyyy')}</p>"
		f"<table><tr><th>#</th><th>المستند</th><th>الحالة</th><th class=\"num\">الصفحة</th></tr>{body}</table>"
		f'<p class="note">{note}</p></body></html>'
	)
	return _pdf(html)


def _book(title, subtitle, rows, note, path):
	"""rows: (label, built, pdf bytes). Writes the cover, then every document with a bookmark."""
	readers = [PdfReader(io.BytesIO(data)) for _, _, data in rows]
	cover_pages = len(PdfReader(io.BytesIO(_cover(title, subtitle, rows, note, [0] * len(rows)))).pages)
	starts, page = [], cover_pages + 1
	for reader in readers:
		starts.append(page)
		page += len(reader.pages)

	writer = PdfWriter()
	writer.append(PdfReader(io.BytesIO(_cover(title, subtitle, rows, note, starts))))
	for (label, _, _), reader, start in zip(rows, readers, starts, strict=True):
		writer.append(reader)
		writer.add_outline_item(label, start - 1)
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, "wb") as handle:
		writer.write(handle)
	return path


def build_br_book():
	"""All business requirement documents in one PDF, from their markdown sources."""
	folder = os.path.join(_root(), "docs", "business_requirements_ar")
	names = {name.split("-")[1]: name for name in os.listdir(os.path.join(folder, "source")) if name.endswith(".md")}
	rows = []
	for code in ORDER:
		source = os.path.join(folder, "source", names[code])
		with open(source, encoding="utf-8") as handle:
			label = handle.readline().lstrip("# ").strip()
		rows.append((label, code in BUILT, brd.render(source)))
	return _book(
		"متطلبات العمل — نظام الفحص",
		"كل وثائق متطلبات العمل في ملف واحد، مقسّمة حسب المرحلة",
		rows,
		"كل مرحلة تبدأ في صفحة جديدة. «مكتملة ونُفّذت» تعني أن المرحلة بُنيت واختُبرت؛ و«مخطط لها» تعني أنها ستُبنى لاحقًا.",
		os.path.join(folder, "BR-All-Phases.pdf"),
	)


def build_gs_book():
	"""All green scenarios in one PDF: the built phases are run now and carry their results,
	the others are test plans. Returns the path and the PASS count of each built phase."""
	from inspection.doc_builder import render_green_scenario

	rows, results = [], {}
	for key in [*ORDER, "ALL"]:
		code, label = GS[key]
		if key in BUILT:
			pdf, passed, total = render_green_scenario(code)
			results[code] = f"{passed}/{total}"
		else:
			pdf = planned.render(code)
		rows.append((label, key in BUILT, pdf))
	path = _book(
		"السيناريوهات الخضراء — نظام الفحص",
		"كل سيناريوهات الاختبار في ملف واحد، مقسّمة حسب المرحلة",
		rows,
		"سيناريوهات المراحل المكتملة نُفّذت فعلًا على النظام عند إعداد هذا الملف، وتظهر نتيجة كل خطوة (PASS/FAIL). "
		"أما سيناريوهات المراحل المخطط لها فهي خطة اختبار بلا نتائج بعد.",
		os.path.join(_root(), "docs", "green_scenarios", "GS-All-Phases.pdf"),
	)
	return {"path": path, "passed": results}


GUIDE_STYLE = """
@page { size: A4; margin: 16mm 14mm 18mm;
  @bottom-center { content: counter(page) " / " counter(pages); font-size: 8pt; color: #777; } }
body { direction: rtl; font-family: "Noto Sans Arabic", "Segoe UI", Tahoma, sans-serif; font-size: 9.5pt; color: #111; }
h1 { font-size: 18pt; margin: 0 0 6px; }
h2 { font-size: 13pt; color: #fff; background: #2f6b3f; padding: 6px 10px; margin: 22px 0 10px; break-before: page; }
h1 + p + h2, h2.first { break-before: auto; }
h3 { font-size: 11pt; color: #2f6b3f; margin: 16px 0 6px; break-after: avoid; }
p { margin: 0 0 7px; line-height: 1.65; }
ul, ol { margin: 0 0 8px; padding-right: 20px; }
li { line-height: 1.65; }
table { width: 100%; border-collapse: collapse; margin: 4px 0 12px; }
th, td { border: 1px solid #bbb; padding: 4px 6px; text-align: right; vertical-align: top; line-height: 1.5; }
th { background: #eef3ef; font-size: 9pt; }
tr { break-inside: avoid; }
th:first-child:nth-last-child(6) { width: 5%; }
th:nth-child(2):nth-last-child(5) { width: 12%; }
th:nth-child(3):nth-last-child(4) { width: 40%; }
th:nth-child(4):nth-last-child(3) { width: 25%; }
th:nth-child(5):nth-last-child(2) { width: 5%; }
th:nth-child(6):nth-last-child(1) { width: 13%; }
td:first-child { white-space: nowrap; }
code { font-family: inherit; direction: ltr; unicode-bidi: embed; }
blockquote { margin: 0 0 10px; padding: 6px 10px; border-right: 3px solid #c9a227; background: #fbf6e6; }
"""


def build_client_test():
	"""The client's acceptance test guide, from docs/client_testing/source/*.md."""
	folder = os.path.join(_root(), "docs", "client_testing")
	with open(os.path.join(folder, "source", "Client-Test-Guide-AR.md"), encoding="utf-8") as handle:
		body = markdown.markdown(handle.read(), extensions=["tables"])
	html = f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>{GUIDE_STYLE}</style></head><body>{body}</body></html>'
	path = os.path.join(folder, "Client-Test-Guide-Phases-0-7.pdf")
	with open(path, "wb") as handle:
		handle.write(_pdf(html))
	return path
