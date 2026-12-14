const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');
const pptxgen = require('pptxgenjs');
const SKILL = '/home/hady/.claude/skills/synced/4b5e13fb-9178-46ef-8e5e-0df5d2f3409b_4f2a9b6e-b899-4bc9-b5c0-ad7325280e4c/pptx';
const { applyTheme } = require(SKILL + '/scripts/apply_theme.js');
const APP = '/home/hady/benches/inspection/apps/inspection';
const OUT = APP + '/docs/presentation';
const BUILD = __dirname;

const slides = [];
const N = (say, know, demo, expect, qa) => ({ say, know, demo, expect, qa });
const S = (id, section, type, title, body, notes) => slides.push({ id, section, type, title, ...body, notes });
for (const f of ['c1', 'c2', 'c3', 'c4']) require('./' + f)(S, N);
slides.forEach((s, i) => (s.no = i + 1));
const byId = Object.fromEntries(slides.map((s) => [s.id, s]));

const HEAD = 'ماذا تقول';
const noteText = (s) => {
  const n = s.notes, dash = (x) => (x && x !== '-' ? x : '');
  const out = [`أ. هتقول إيه:`, n.say, '', `ب. محتاج تفهم:`, n.know];
  if (dash(n.demo)) out.push('', `ج. هتعرض إيه:`, n.demo);
  if (dash(n.expect)) out.push('', `د. النتيجة المتوقعة:`, n.expect);
  if (n.qa.length) out.push('', `هـ. أسئلة محتملة:`, ...n.qa.map(([q, a]) => `س: ${q}\nج: ${a}`));
  return out.join('\n');
};

// ------------------------------------------------------------------ images
const crops = [];
const imgName = (s, key, crop) => {
  if (!crop) return `${BUILD}/shots/${s[key]}.png`;
  const out = `${BUILD}/crops/${s.id}-${key}.png`;
  crops.push([`${BUILD}/shots/${s[key]}.png`, out, crop]);
  return out;
};
slides.filter((s) => s.img).forEach((s) => {
  s.file = imgName(s, 'img', s.crop);
  if (s.img2) s.file2 = imgName(s, 'img2', s.crop2 || s.crop);
});
fs.mkdirSync(BUILD + '/crops', { recursive: true });
fs.writeFileSync(BUILD + '/crops.json', JSON.stringify(crops));
execSync(`/home/hady/benches/inspection/env/bin/python -c "import json; from PIL import Image
for a,b,c in json.load(open('${BUILD}/crops.json')): Image.open(a).crop(tuple(c)).save(b)"`);
const size = (f) => { const b = fs.readFileSync(f); return [b.readUInt32BE(16), b.readUInt32BE(20)]; };

// ------------------------------------------------------------------ deck
const THEME = {
  name: 'Inspection', headFontFace: 'Calibri', bodyFontFace: 'Calibri',
  colors: { dk1: '1F2937', lt1: 'FFFFFF', dk2: '14213D', lt2: 'F3F5F8', accent1: '0F766E', accent2: 'B45309', accent3: '15803D', accent4: 'B91C1C', accent5: '1D4ED8', accent6: '64748B', hlink: '1D4ED8', folHlink: '6D28D9' },
};
const pres = new pptxgen();
pres.layout = 'LAYOUT_WIDE';
pres.theme = { headFontFace: 'Calibri', bodyFontFace: 'Calibri' };
pres.title = 'Inspection Management System: walkthrough and live demonstration';
const C = pres.SchemeColor;
const WHITE = C.background1, INK = C.text1, NAVY = C.text2, SOFT = C.background2, TEAL = C.accent1, AMBER = C.accent2, GREEN = C.accent3, RED = C.accent4, GREY = C.accent6;

const titlePh = (color, o) => ({ placeholder: { options: { name: 'title', type: 'title', color, bold: true, align: 'left', valign: 'middle', margin: 0, ...o }, text: '' } });
pres.defineSlideMaster({ title: 'COVER', background: { color: '14213D' }, objects: [titlePh(WHITE, { x: 0.9, y: 1.7, w: 11.5, h: 1.4, fontSize: 44 })] });
pres.defineSlideMaster({ title: 'SECTION', background: { color: '14213D' }, objects: [titlePh(WHITE, { x: 0.9, y: 0.9, w: 11.5, h: 1.2, fontSize: 40 })], slideNumber: { x: 12.3, y: 7.02, w: 0.7, h: 0.3, fontSize: 10, color: C.background2 } });
pres.defineSlideMaster({ title: 'CONTENT', background: { color: 'FFFFFF' }, objects: [titlePh(NAVY, { x: 0.55, y: 0.42, w: 12.2, h: 0.7, fontSize: 30 })], slideNumber: { x: 12.3, y: 7.02, w: 0.7, h: 0.3, fontSize: 10, color: GREY } });

let sectionOpen = null;
for (const s of slides) {
  if (s.section !== sectionOpen) { pres.addSection({ title: s.section }); sectionOpen = s.section; }
  const master = s.type === 'title' ? 'COVER' : s.type === 'section' ? 'SECTION' : 'CONTENT';
  const sl = pres.addSlide({ masterName: master, sectionTitle: s.section });
  sl.addText(s.title, { placeholder: 'title' });
  if (master === 'CONTENT') sl.addText(s.section.toUpperCase(), { x: 0.55, y: 0.17, w: 9, h: 0.25, fontSize: 11, color: TEAL, bold: true, margin: 0, isTextBox: true });
  const text = (t, o) => sl.addText(t, { isTextBox: true, margin: 0, valign: 'top', color: INK, fontSize: 14, ...o });
  const box = (x, y, w, h, fill = SOFT, extra = {}) => sl.addShape(pres.ShapeType.roundRect, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.08, ...extra });
  const num = (n, x, y, fill = TEAL) => sl.addText(String(n), { shape: pres.ShapeType.ellipse, x, y, w: 0.42, h: 0.42, fill: { color: fill }, color: WHITE, fontSize: 13, bold: true, align: 'center', valign: 'middle', margin: 0 });
  const bullets = (arr, o) => text(arr.map((t, i) => ({ text: t, options: { bullet: { indent: 16 }, breakLine: i < arr.length - 1, paraSpaceAfter: 8 } })), o);
  const table = (cols, rows, w, y, o = {}) => {
    const head = cols.map((c) => ({ text: c, options: { bold: true, color: WHITE, fill: { color: NAVY } } }));
    const body = rows.map((r, i) => r.map((c, j) => ({ text: c, options: { fill: { color: i % 2 ? SOFT : WHITE }, bold: j === 0 && !o.noBold } })));
    sl.addTable([head, ...body], { x: 0.55, y, w: w.reduce((a, b) => a + b, 0), colW: w, fontSize: o.fs || 14, color: INK, valign: 'middle', margin: [0.04, 0.1, 0.04, 0.1], rowH: o.rowH || 0.42, border: { type: 'solid', pt: 0.5, color: 'D5DBE3' } });
  };
  const picture = (file, x, y, w, h) => {
    const [pw, ph] = size(file), k = Math.min(w / pw, h / ph), iw = pw * k, ih = ph * k;
    sl.addShape(pres.ShapeType.rect, { x: x - 0.02, y: y - 0.02, w: iw + 0.04, h: ih + 0.04, fill: { color: WHITE }, line: { color: 'C7CFD9', width: 1 } });
    sl.addImage({ path: file, x, y, w: iw, h: ih, altText: `Screenshot of the test site: ${s.title}` });
    return [iw, ih];
  };

  if (s.type === 'title') {
    text(s.sub, { x: 0.9, y: 3.25, w: 11.5, h: 0.5, fontSize: 22, color: C.background2 });
    bullets(s.meta, { x: 0.9, y: 4.4, w: 11.5, h: 1.6, fontSize: 16, color: WHITE });
  } else if (s.type === 'section') {
    [['BUSINESS PURPOSE', s.purpose], ['PROBLEM IT SOLVES', s.problem], ['HOW IT CONNECTS', s.next]].forEach(([h, t], i) => {
      const y = 2.6 + i * 1.3;
      box(0.9, y, 11.5, 1.1, WHITE);
      text(h, { x: 1.2, y: y + 0.18, w: 3, h: 0.3, fontSize: 12, bold: true, color: TEAL });
      text(t, { x: 4.2, y: y + 0.12, w: 7.9, h: 0.86, fontSize: 18, valign: 'middle' });
    });
  } else if (s.type === 'table') {
    if (s.tag) sl.addText(s.tag, { shape: pres.ShapeType.roundRect, x: 10.7, y: 0.14, w: 2.1, h: 0.32, fill: { color: AMBER }, color: WHITE, fontSize: 11, bold: true, align: 'center', margin: 0 });
    const dense = s.rows.length >= 8;
    table(s.cols, s.rows, s.w, 1.35, { fs: dense ? 14 : 15, rowH: dense ? 0.52 : 0.6 });
    if (s.foot) text(s.foot, { x: 0.55, y: 6.65, w: 11.5, h: 0.35, fontSize: 12, color: GREY, italic: true });
  } else if (s.type === 'cards') {
    text(s.lead, { x: 0.55, y: 1.35, w: 12.2, h: 0.6, fontSize: 18, color: GREY });
    const w = 3.9;
    s.cards.forEach(([h, t], i) => {
      const x = 0.55 + i * (w + 0.25);
      box(x, 2.15, w, 3.9);
      num(i + 1, x + 0.3, 2.45);
      text(h, { x: x + 0.3, y: 3.1, w: w - 0.6, h: 0.75, fontSize: 20, bold: true, color: NAVY });
      text(t, { x: x + 0.3, y: 3.95, w: w - 0.6, h: 1.95, fontSize: 15 });
    });
    if (s.foot) text(s.foot, { x: 0.55, y: 6.4, w: 12.2, h: 0.35, fontSize: 13, color: GREY, italic: true });
  } else if (s.type === 'grid') {
    text(s.lead, { x: 0.55, y: 1.3, w: 12.2, h: 0.4, fontSize: 16, color: GREY });
    s.items.forEach(([h, t, tag], i) => {
      const x = 0.55 + (i % 3) * 4.13, y = 1.9 + Math.floor(i / 3) * 2.5;
      box(x, y, 3.95, 2.3);
      text(h, { x: x + 0.25, y: y + 0.2, w: 3.5, h: 0.4, fontSize: 18, bold: true, color: NAVY });
      text(t, { x: x + 0.25, y: y + 0.72, w: 3.45, h: 1.05, fontSize: 14 });
      text(tag, { x: x + 0.25, y: y + 1.87, w: 3.45, h: 0.3, fontSize: 12, bold: true, color: TEAL });
    });
  } else if (s.type === 'layers') {
    s.layers.forEach(([h, t], i) => {
      const y = 1.4 + i * 1.1;
      box(0.55, y, 12.2, 0.95, i === 1 ? TEAL : SOFT);
      text(h, { x: 0.85, y, w: 3.4, h: 0.95, fontSize: 17, bold: true, valign: 'middle', color: i === 1 ? WHITE : NAVY });
      text(t, { x: 4.35, y, w: 8.2, h: 0.95, fontSize: 14, valign: 'middle', color: i === 1 ? WHITE : INK });
    });
  } else if (s.type === 'lifecycle') {
    const w = 1.22;
    s.main.forEach((t, i) => {
      const x = 0.55 + i * (w + 0.152);
      sl.addText(t, { shape: pres.ShapeType.roundRect, x, y: 1.5, w, h: 1.15, fill: { color: NAVY }, color: WHITE, fontSize: 13, bold: true, align: 'center', valign: 'middle', margin: 3, rectRadius: 0.08 });
      if (i < s.main.length - 1) sl.addShape(pres.ShapeType.rightArrow, { x: x + w + 0.01, y: 1.96, w: 0.13, h: 0.22, fill: { color: GREY }, line: { color: GREY } });
    });
    text('Supporting processes', { x: 0.55, y: 3.05, w: 6, h: 0.4, fontSize: 18, bold: true, color: TEAL });
    s.support.forEach(([h, t], i) => {
      const x = 0.55 + (i % 3) * 4.13, y = 3.65 + Math.floor(i / 3) * 1.45;
      box(x, y, 3.95, 1.25);
      text(h, { x: x + 0.2, y: y + 0.2, w: 3.6, h: 0.4, fontSize: 15, bold: true, color: NAVY });
      text(t, { x: x + 0.2, y: y + 0.7, w: 3.6, h: 0.35, fontSize: 14 });
    });
  } else if (s.type === 'flow') {
    const n = s.steps.length, rows = n > 7 ? 2 : 1, per = Math.ceil(n / rows);
    const gap = 0.22, w = (12.2 - gap * (per - 1)) / per, h = rows === 2 ? 1.7 : 2.5;
    s.steps.forEach(([head, sub], i) => {
      const r = Math.floor(i / per), x = 0.55 + (i % per) * (w + gap), y = 1.4 + r * (h + 0.2);
      box(x, y, w, h);
      num(i + 1, x + (w - 0.42) / 2, y + 0.14);
      text(head, { x: x + 0.07, y: y + 0.66, w: w - 0.14, h: rows === 2 ? 0.5 : 0.75, fontSize: n > 5 ? 14 : 16, bold: true, align: 'center', color: NAVY, valign: 'middle' });
      text(sub, { x: x + 0.08, y: y + (rows === 2 ? 1.18 : 1.5), w: w - 0.16, h: rows === 2 ? 0.48 : 0.9, fontSize: rows === 2 || n > 6 ? 12 : 13, align: 'center' });
      if (i % per < per - 1 && i < n - 1) sl.addShape(pres.ShapeType.rightArrow, { x: x + w + 0.02, y: y + h / 2 - 0.12, w: 0.18, h: 0.24, fill: { color: GREY }, line: { color: GREY } });
    });
    const top = 1.4 + rows * (h + 0.2) + 0.25;
    bullets(s.points || [], { x: 0.55, y: top, w: 12.2, h: 6.9 - top, fontSize: 16 });
  } else if (s.type === 'two') {
    [s.left, s.right].forEach(([h, items], i) => {
      const x = 0.55 + i * 6.2;
      box(x, 1.4, 6, 5.35);
      text(h, { x: x + 0.35, y: 1.65, w: 5.3, h: 0.45, fontSize: 20, bold: true, color: TEAL });
      bullets(items, { x: x + 0.35, y: 2.35, w: 5.35, h: 4.2, fontSize: 16 });
    });
  } else if (s.type === 'rules') {
    [['The system permits', s.allow, GREEN, 0.55], ['The system refuses', s.refuse, RED, 6.75]].forEach(([h, items, color, x]) => {
      box(x, 1.35, 6, 4.45);
      text(h, { x: x + 0.35, y: 1.58, w: 5.3, h: 0.4, fontSize: 20, bold: true, color });
      bullets(items, { x: x + 0.35, y: 2.2, w: 5.35, h: 3.45, fontSize: 16 });
    });
    box(0.55, 6.05, 12.2, 0.75, NAVY);
    text(s.next, { x: 0.85, y: 6.05, w: 11.6, h: 0.75, fontSize: 16, color: WHITE, valign: 'middle' });
  } else if (s.type === 'shot') {
    if (s.file2) {
      picture(s.file, 0.55, 1.3, 6, 3.7);
      picture(s.file2, 6.75, 1.3, 6, 3.7);
      const half = Math.ceil(s.side.length / 2);
      bullets(s.side.slice(0, half), { x: 0.55, y: 5.2, w: 6, h: 1.75, fontSize: 14 });
      bullets(s.side.slice(half), { x: 6.75, y: 5.2, w: 6, h: 1.75, fontSize: 14 });
    } else if (s.wide) {
      const [, ih] = picture(s.file, 0.55, 1.3, 12.2, 4.35);
      bullets(s.side, { x: 0.55, y: 1.5 + ih, w: 12.2, h: 6.95 - 1.5 - ih, fontSize: 15 });
    } else {
      const [iw] = picture(s.file, 0.55, 1.35, 8.3, 5.5);
      const x = 0.55 + iw + 0.35;
      bullets(s.side, { x, y: 1.45, w: 12.75 - x, h: 5.3, fontSize: 16 });
    }
  } else if (s.type === 'demo') {
    const creates = !/^READ ONLY/.test(s.safety);
    sl.addText(s.safety, { shape: pres.ShapeType.roundRect, x: 7.6, y: 0.1, w: 5.15, h: 0.34, fill: { color: creates ? RED : GREEN }, color: WHITE, fontSize: 11, bold: true, align: 'center', margin: 0 });
    [['ROLE', s.role, 0.55, 3.7], ['NAVIGATION', s.nav, 4.4, 4.4], ['PREREQUISITES', s.pre, 8.95, 3.8]].forEach(([h, t, x, w]) => {
      box(x, 1.25, w, 0.92);
      text(h, { x: x + 0.15, y: 1.32, w: w - 0.3, h: 0.22, fontSize: 10, bold: true, color: AMBER });
      text(t, { x: x + 0.15, y: 1.56, w: w - 0.3, h: 0.56, fontSize: 13 });
    });
    table(['Action, in order', 'Expected screen and result'], s.steps.map(([a, b], i) => [`${i + 1}.  ${a}`, b]), [7.4, 4.8], 2.35, { fs: 14, rowH: 0.45, noBold: true });
    [['RESULT', s.result, 0.55], ['WATCH FOR', s.watch, 6.75]].forEach(([h, t, x]) => {
      box(x, 5.95, 6, 0.95);
      text(h, { x: x + 0.2, y: 6.04, w: 5.6, h: 0.22, fontSize: 10, bold: true, color: TEAL });
      text(t, { x: x + 0.2, y: 6.28, w: 5.6, h: 0.56, fontSize: 14 });
    });
  } else if (s.type === 'stats') {
    s.stats.forEach(([v, l], i) => {
      const x = 0.55 + (i % 2) * 6.2, y = 1.4 + Math.floor(i / 2) * 2.45;
      box(x, y, 6, 2.25);
      text(v, { x: x + 0.35, y: y + 0.25, w: 5.3, h: 1, fontSize: 54, bold: true, color: TEAL });
      text(l, { x: x + 0.35, y: y + 1.35, w: 5.3, h: 0.7, fontSize: 15 });
    });
    text(s.foot, { x: 0.55, y: 6.5, w: 11.5, h: 0.4, fontSize: 13, color: GREY, italic: true });
  }
  sl.addNotes(noteText(s));
}

// ------------------------------------------------------------------ markdown outputs
const list = (a) => a.map((x) => `- ${x}`).join('\n');
const slideBody = (s) => {
  if (s.type === 'demo') return `**LIVE DEMO** · ${s.safety}\n\n- **الدور:** ${s.role}\n- **المسار:** ${s.nav}\n- **المتطلبات:** ${s.pre}\n\n| # | Action | Expected |\n|---|---|---|\n${s.steps.map(([a, b], i) => `| ${i + 1} | ${a} | ${b} |`).join('\n')}\n\n- **Result:** ${s.result}\n- **Watch for:** ${s.watch}`;
  if (s.rows) return `| ${s.cols.join(' | ')} |\n|${s.cols.map(() => '---').join('|')}|\n${s.rows.map((r) => `| ${r.join(' | ')} |`).join('\n')}${s.foot ? '\n\n' + s.foot : ''}`;
  const out = [];
  if (s.purpose) out.push(list([`Purpose: ${s.purpose}`, `Problem: ${s.problem}`, `Connects: ${s.next}`]));
  if (s.sub) out.push(s.sub, list(s.meta));
  if (s.lead) out.push(s.lead);
  if (s.cards) out.push(list(s.cards.map(([h, t]) => `**${h}:** ${t}`)));
  if (s.items) out.push(list(s.items.map(([h, t, g]) => `**${h}:** ${t} (${g})`)));
  if (s.layers) out.push(list(s.layers.map(([h, t]) => `**${h}:** ${t}`)));
  if (s.main) out.push(s.main.join(' → '), list(s.support.map(([h, t]) => `${h}: ${t}`)));
  if (s.steps) out.push(s.steps.map(([h, t], i) => `${i + 1}. **${h}**: ${t}`).join('\n'));
  if (s.points) out.push(list(s.points));
  if (s.left) out.push(`**${s.left[0]}**\n${list(s.left[1])}\n\n**${s.right[0]}**\n${list(s.right[1])}`);
  if (s.allow) out.push(`**Permits**\n${list(s.allow)}\n\n**Refuses**\n${list(s.refuse)}\n\n${s.next}`);
  if (s.side) out.push(`_Screenshot: ${[s.img, s.img2].filter(Boolean).join(', ')}_\n\n${list(s.side)}`);
  if (s.stats) out.push(list(s.stats.map(([v, l]) => `**${v}** ${l}`)), s.foot);
  return out.join('\n\n');
};
const guideNotes = (s) => noteText(s).replace(/^(أ|ب|ج|د|هـ)\. (.*):$/gm, '**$1. $2**').replace(/^(س: .*)$/gm, '- $1').replace(/^(ج: .*)$/gm, '  $1');

const pre = fs.readFileSync(BUILD + '/guide_front.md', 'utf8');
const demos = slides.filter((s) => s.type === 'demo');
let guide = pre.replace('{{SEQUENCE}}', demos.map((d) => `| ${d.no} | ${d.title.replace('LIVE DEMO', '').replace(/^[: ]+/, '')} | ${d.role} | ${d.safety} |`).join('\n'))
  .replace(/\{\{slide:(\w+)\}\}/g, (_, id) => byId[id].no);
let sec = null;
for (const s of slides) {
  if (s.section !== sec) { sec = s.section; guide += `\n\n---\n\n## ${sec}`; }
  guide += `\n\n### Slide ${s.no}: ${s.title}\n\n${slideBody(s)}\n\n${guideNotes(s).replace(/\n/g, '\n').split('\n').map((l) => (l.startsWith('**') ? '\n' + l + '\n' : l)).join('\n')}`;
}

const ev = require('./evidence');
let map = ev.front;
for (const [phase, rows] of ev.phases) {
  map += `\n\n## ${phase}\n\n| Business requirement | Implemented feature | Relevant code | System screen | Demo step (slide) | Expected result | Test evidence | Status |\n|---|---|---|---|---|---|---|---|\n`;
  map += rows.map(([req, feat, code, screen, demo, exp, test, status]) => `| ${req} | ${feat} | ${code} | ${screen} | ${demo ? byId[demo].no : '—'} | ${exp} | ${test} | ${status} |`).join('\n');
}
map += '\n' + ev.back;

fs.mkdirSync(OUT, { recursive: true });
const pptx = OUT + '/Inspection_Management_System_Presentation.pptx';
(async () => {
  await pres.writeFile({ fileName: pptx });
  await applyTheme(pptx, THEME);
  fs.writeFileSync(OUT + '/Hady_Presenter_Guide.md', guide + '\n');
  fs.writeFileSync(OUT + '/Implementation_Evidence_Map.md', map);
  console.log('slides', slides.length, 'demos', demos.length);
})();
