import re, sys
from pptx import Presentation
f = sys.argv[1]
p = Presentation(f)
ar = re.compile('[؀-ۿ]')
n = missing = 0
for s in p.slides:
    if not s.has_notes_slide or not s.notes_slide.notes_text_frame.text.strip():
        missing += 1
        continue
    for para in s.notes_slide.notes_text_frame.paragraphs:
        if not ar.search(para.text):
            continue
        pPr = para._p.get_or_add_pPr()
        pPr.set('rtl', '1'); pPr.set('algn', 'r')
        for r in para.runs:
            r._r.get_or_add_rPr().set('lang', 'ar-EG')
        n += 1
p.save(f)
print('rtl paragraphs', n, 'slides without notes', missing)

# the recording-preparation slide is for the presenter, not the audience
for s in p.slides:
    if any(h.has_text_frame and h.text_frame.text.startswith('Recording plan') for h in s.shapes):
        s._element.set('show', '0')
        print('hidden: recording plan')
p.save(f)
