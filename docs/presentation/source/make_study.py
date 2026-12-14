# -*- coding: utf-8 -*-
"""Arabic study booklet: one block per slide (image, explanation, memory hook, what to say)."""
import base64, html, io, re, sys
from PIL import Image
sys.path.append('/home/hady/benches/inspection/env/lib/python3.14/site-packages')
from pptx import Presentation
from weasyprint import HTML
import explain as E

DECK = '/home/hady/benches/inspection/apps/inspection/docs/presentation/Inspection_Management_System_Presentation.pptx'
OUT = '/home/hady/benches/inspection/apps/inspection/docs/presentation/Arabic_Study_Guide.pdf'
PNG = '/mnt/c/Users/DEG3~1/AppData/Local/Temp/insp_qa/png'


def thumb(n):
    im = Image.open(f'{PNG}/slide{n}.png').convert('RGB').resize((1100, 619), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'JPEG', quality=80)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()


def script(slide):
    t = slide.notes_slide.notes_text_frame.text.replace('\x0b', '\n')
    m = re.search(r'أ\. هتقول إيه:\s*(.*?)\s*(?:\n\s*ب\. |$)', t, re.S)
    assert m, t[:80]
    return m.group(1).strip()


def esc(t):
    # keep Latin phrases together inside right-to-left text
    return re.sub(r'((?=[0-9]*[A-Za-z/])[A-Za-z0-9/][A-Za-z0-9/_.\-]*(?:[ ›→&+][A-Za-z0-9/_.\-%]+)*)', r'<bdi>\1</bdi>', html.escape(t, quote=False))


slides = list(Presentation(DECK).slides)
assert len(slides) == len(E.S) == 89
starts = sorted(E.SECTIONS)

out = ['''<meta charset="utf-8"><style>
@page { size: A4; margin: 13mm 13mm 14mm; @bottom-center { content: counter(page); font: 9pt "Noto Sans Arabic"; color: #888 } }
body { direction: rtl; font-family: "Noto Naskh Arabic", "DejaVu Sans"; font-size: 10.5pt; line-height: 1.5; color: #1b2333; margin: 0 }
h1 { font-size: 20pt; margin: 0 0 3mm; color: #15213c } h2 { font-size: 14pt; margin: 0 0 3mm; color: #15213c }
.sec { background: #15213c; color: #fff; border-radius: 3mm; padding: 3mm 5mm; margin: 0 0 4mm; break-after: avoid }
.sec b { font-size: 14pt } .sec div { font-size: 11pt; color: #cfe8e4 }
.slide { break-inside: avoid; margin: 0 0 6mm; border: .3mm solid #d8dce6; border-radius: 3mm; padding: 3.5mm }
.head { font-weight: bold; color: #0f766e; margin-bottom: 1.5mm }
img { display: block; width: 100mm; margin: 0 auto 2mm; border: .2mm solid #cbd0db }
p { margin: 0 0 1.5mm }
.hook { background: #fff4d6; border-radius: 2mm; padding: 1.2mm 3mm; font-weight: bold }
.say { background: #e9f5f3; border-radius: 2mm; padding: 1.2mm 3mm; margin-top: 1.5mm }
.label { color: #0f766e; font-weight: bold }
ol { margin: 0 0 1.5mm; padding-right: 7mm } li { margin: 0 }
table { width: 100%; border-collapse: collapse; margin: 2mm 0 4mm } td, th { border: .3mm solid #d8dce6; padding: 1.5mm 3mm; text-align: right; vertical-align: top }
th { background: #eef0f5 }
bdi { font-family: "DejaVu Sans"; font-size: 90% }
.page { break-after: page }
</style>''']

out.append('<div class="page"><h1>دليل المذاكرة: شرح العرض سلايد سلايد</h1>')
out.append('<p>الملف ده ليك إنت علشان تحفظ العرض وتسجّل الفيديو بنفسك. كل سلايد فيه: صورتها، <b>الشرح</b>، <b>احفظ</b> (سطر واحد)، و<b>قول</b> (الكلام المقترح للفيديو). سلايدات الديمو فيها الخطوات بالعربي، وأسماء الأزرار والشاشات بالإنجليزي زي ما هتشوفها.</p>')
out.append('<h2>الطريقة المقترحة للحفظ</h2><ol><li>احفظ «السلسلة» بتاعة كل قسم من الجدول اللي تحت.</li><li>اقرا سطر «احفظ» لكل سلايد في القسم.</li><li>غطّي الكلام وبص على الصورة بس، واحكيها بصوت عالي.</li><li>في الآخر قارن بفقرة «قول». مش لازم تحفظها بالنص.</li></ol>')
out.append('<h2>خريطة العرض</h2><table><tr><th>القسم</th><th>السلايدات</th><th>السلسلة اللي تحفظها</th></tr>')
for i, a in enumerate(starts):
    b = (starts[i + 1] - 1) if i + 1 < len(starts) else 89
    name, chain = E.SECTIONS[a]
    out.append(f'<tr><td>{esc(name)}</td><td>{a}–{b}</td><td>{esc(chain)}</td></tr>')
out.append('</table><p class="hook">القصة في سطر: العميل يطلب ← نحدد النطاق ونسعّر ← LPO ← نجدول مفتش مصرح وجهاز متعاير ← يفحص ← واحد يراجع وواحد يعتمد ← شهادة أو تقرير ← فاتورة. والجودة والخطط بيحرسوا ده كله.</p></div>')

for n, slide in enumerate(slides, 1):
    if n in E.SECTIONS:
        name, chain = E.SECTIONS[n]
        out.append(f'<div class="sec"><b>{esc(name)}</b><div>{esc(chain)}</div></div>')
    title = next((s.text_frame.text for s in slide.shapes if s.has_text_frame and s.is_placeholder and s.placeholder_format.type in (1, 3)), '')
    if not title:
        texts = [s.text_frame.text.strip() for s in slide.shapes if s.has_text_frame and s.text_frame.text.strip()]
        title = texts[0] if texts else ''
    text, hook = E.S[n]
    out.append(f'<div class="slide"><div class="head">سلايد {n} · <bdi dir="ltr">{html.escape(title)}</bdi></div><img src="{thumb(n)}">')
    out.append(f'<p><span class="label">الشرح:</span> {esc(text)}</p>')
    if n in E.STEPS:
        out.append('<div class="label">الخطوات:</div><ol>' + ''.join(f'<li>{esc(s)}</li>' for s in E.STEPS[n]) + '</ol>')
    out.append(f'<div class="hook">احفظ: {esc(hook)}</div>')
    out.append(f'<div class="say"><span class="label">قول:</span> {esc(script(slide))}</div></div>')

HTML(string=''.join(out)).write_pdf(OUT)
print('written', OUT)
