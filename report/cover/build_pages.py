"""Round 2 page systems: four header / footer / section-opener directions, each on the same real report page
(section 4, Adaptation), with the LaTeX pieces it needs listed under it.

    python3 report/cover/build_pages.py     # writes report/cover/r2/pages.html and page-A..D.html
"""
import base64, pathlib

here = pathlib.Path(__file__).resolve().parent
root = here.parent.parent
src, art, out = here / "src", here / "src" / "art", here / "r2"
b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
FONT = b64(src / "AlloVariable.woff2")
SHOT = "data:image/jpeg;base64," + b64(root / "report-src/img/demo/walkthrough-s037-04d-approved.jpg")
SKY = {k: f"data:image/webp;base64,{b64(art / f'bg_{k}.webp')}" for k in ("build", "code", "design", "exam", "math", "prod", "quant", "sys")}
MARK = "data:image/svg+xml;base64," + b64(art / "wordmark.svg")
MARK_INK = "data:image/svg+xml;base64," + base64.b64encode(
    (art / "wordmark.svg").read_text().replace("#f4f1ec", "#1b1a17").encode()).decode()

SECTIONS = ["Problem", "Data", "Personalisation", "Adaptation", "Mastery", "Experience", "Engineering", "Evaluation"]
SKIES = ["design", "sys", "code", "build", "math", "quant", "exam", "prod"]

BODY = """
<p class="lede">A plan earns trust when it moves for the right reasons and holds still for the wrong ones. Every change in
Plux is a new plan version, tied to the event that caused it, with what moved and why, and it can be undone.</p>
<h3>Adobe's eight cases, on three students</h3>
<p>The brief names the changes a buddy must handle: fewer hours, electives and credit headroom, CGPA across a line, a
catalogue change, a quiz gone wrong or right, a new goal, and an edit that cannot be met. We ran all eight on each of
our three students, one reset per case, and recorded the plan before and after through the API and the screens.</p>
<figure><img src="%SHOT%" alt=""><figcaption>One sentence keeps Saturday free; the week keeps all 480 minutes.</figcaption></figure>
<p>Twenty-one of the 24 re-plan from the student's own data. The other three are the infeasible edit, and Plux refuses
it on all three students. Dropping a compulsory course returns 422 with the course named; setting credit headroom to
−5 returns 409 with the allowed range. The plan does not change.</p>
<h3>One sentence moves the week</h3>
<p>Most changes come from life. S037 types “I have a hackathon this Saturday, can you move my plan around it?” The agent
proposes a change as a card; nothing moves until the student approves. After Approve, Saturday is kept free, its 1 h 8
of study moves to Friday and Sunday, and the week still holds 8 h of 8 h.</p>
<p>The model's part is small: it reads the sentence and proposes a busy-day change. Code computes the new week, the
card shows it, and only the student's Approve applies it. If the model is down, the student can still mark the day busy
by hand and get the same result.</p>
<h3>Interest versus grades</h3>
<p>Interests and goals choose what to aim at; only tested answers change mastery. When the two drift apart, Plux says
so, offers two paths and their cost, and lets the student choose. Plux never switches a goal on its own.</p>
<h3>Overrides and the impossible</h3>
<p>A student can reject a recommended course, restore it, change goal or hours, and set rules. A rejected course is
excluded from every later plan. When a request cannot be met, Plux relaxes the student's own rules before programme
preferences and never relaxes an institute rule. If it is still infeasible, Plux names the blocking rule and searches
for the nearest valid option. Where a rule is missing, such as an unpublished minor CGPA cut-off, Plux says it cannot
decide rather than guessing.</p>
<h3>Tested one change at a time</h3>
<p>Metamorphic tests change one input on 132 students and check the direction of the change. Fewer weekly hours
lowered the load, or explained why it could not, in 97 of 97 cases. A better prerequisite score moved the plan forward
in 97 of 97. A removed course was planned around in 96 of 96. A goal switch changed the plan in 132 of 132.</p>
""".replace("%SHOT%", SHOT)

CSS = """
@font-face{font-family:Allo;src:url(data:font/woff2;base64,%FONT%) format('woff2-variations');font-weight:100 900}
:root{--ink:#1b1a17;--ink2:#6d6a63;--rule:#e4e0d8;--paper:#fbfaf7;--blue:#2f66b8;--amber:#d8a25e;--mint:#8fd3a6;--dark:#1e1e1e}
*{box-sizing:border-box;margin:0;padding:0}
body{background:#e9e6e0;font-family:Allo,system-ui,sans-serif;color:var(--ink);padding:28px 16px 80px}
.wrap{max-width:1180px;margin:0 auto}
h1{font-weight:600;font-size:24px;letter-spacing:-.01em;margin-bottom:6px}
.intro{color:#55524c;font-size:15px;margin-bottom:28px;max-width:70ch}
.dir{display:grid;grid-template-columns:minmax(0,560px) minmax(0,1fr);gap:28px;margin-bottom:56px;align-items:start}
@media (max-width:900px){.dir{grid-template-columns:1fr}}
.fit{width:100%;aspect-ratio:210/297;container-type:inline-size;box-shadow:0 2px 14px rgb(0 0 0 / .14)}
.fit .page{zoom:calc(100cqw / 210mm)}
.notes h2{font-weight:600;font-size:20px;margin-bottom:4px}
.notes .one{color:#55524c;font-size:15px;margin-bottom:14px;max-width:60ch}
.notes table{border-collapse:collapse;font-size:13.5px;width:100%}
.notes td{border-top:1px solid #d8d4cc;padding:7px 10px 7px 0;vertical-align:top}
.notes td:first-child{font-weight:600;white-space:nowrap;width:1%}
.notes code{font-family:ui-monospace,Menlo,monospace;font-size:12.5px;background:#f4f1ec;padding:0 3px;border-radius:2px}

/* the page: A4, 17 mm margins, two columns, 10 pt Allo at 1.15 */
.page{position:relative;width:210mm;height:297mm;background:var(--paper);overflow:hidden;font-size:10pt;line-height:1.15;
  font-weight:420;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.page .a{position:absolute}
.page .text{position:absolute;left:17mm;right:17mm;top:var(--top,26mm);bottom:22mm;column-count:2;column-gap:7mm;column-fill:auto}
.page p{margin-bottom:4.5pt;hyphens:auto;text-align:justify}
.page .lede{font-weight:520;font-size:11.5pt;line-height:1.22}
.page h3{font-weight:640;font-size:10.5pt;margin:7pt 0 3pt;break-after:avoid}
.page figure{break-inside:avoid;margin:5pt 0 7pt}
.page figure img{width:100%;aspect-ratio:16/10;object-fit:cover;object-position:top;border-radius:1.2mm;border:.25mm solid var(--rule);display:block}
.page figcaption{font-size:10pt;color:var(--ink2);text-align:center;margin-top:3pt;font-weight:380}
.page .sec{break-after:avoid;margin-bottom:6pt}
.cap{font-size:9pt;font-weight:620;letter-spacing:.12em;text-transform:uppercase}
"""

def page(direction, body, head="", foot="", top="26mm"):
    return f'<section class="page {direction}" style="--top:{top}">{head}<div class="text">{body}</div>{foot}</section>'

D = {}

# A  The strap: the lanyard's strap as a running head; the proof-day meter as the folio.
meter = lambda n, tot=8, on="var(--mint)", off="rgb(27 26 23 / .12)": "".join(
    f'<i style="display:inline-block;width:5.2mm;height:2.6mm;border-radius:.7mm;margin-left:1.1mm;background:{on if i < n else off}"></i>' for i in range(tot))
D["A"] = ("The strap",
 "The pass's lanyard runs across the top of every page, printed with the mark, and the section rides on it. The folio is the pass's proof-day meter: one cell per section, filled up to here.",
 page("A", '<div class="sec"><div class="cap" style="color:var(--ink2)">Section 4 · 15% of the score</div>'
      '<div style="font-weight:640;font-size:22pt;letter-spacing:-.02em;line-height:1">Adaptation</div></div>' + BODY,
  head=f"""<div class="a" style="left:0;right:0;top:0;height:9mm;background:#161616;display:flex;align-items:center;padding:0 17mm;gap:7mm">
    <img src="{MARK}" style="height:4mm;opacity:.9"><span style="flex:1;height:4mm;background:url({MARK}) left center/auto 100% repeat-x;opacity:.10"></span>
    <span class="cap" style="color:#f4f1ec">04 Adaptation</span></div>""",
  foot=f"""<div class="a" style="left:17mm;right:17mm;bottom:9mm;display:flex;justify-content:space-between;align-items:center">
    <span class="cap" style="color:var(--ink2)">Team 5709 · End-term report</span>
    <span style="display:flex;align-items:center;gap:3mm"><b style="font-weight:640;font-size:10pt">9</b><span>{meter(4)}</span></span></div>""", top="18mm"),
 [("Running head", r"<code>fancyhdr</code> <code>\fancyhead[C]</code> holding a TikZ <code>remember picture, overlay</code> node: a 9 mm <code>\fill</code> across <code>current page.north</code>, the mark PDF tiled with <code>\foreach</code> at 10% opacity, <code>\leftmark</code> in the label cut."),
  ("Folio", r"<code>\plxMeter{\value{section}}{8}</code>: eight rounded <code>\fill</code> cells, mint up to the current section; page number beside it."),
  ("Section opener", r"<code>\titleformat{\section}</code>: a 9 pt caps line (<code>\plxWeight</code>), then the title in Display at 22 pt. No rule."),
  ("Cost", "One overlay per page, no images except the mark. Safe with <code>twocolumn</code>.")])

# B  The pass rail: a dark tab in the outer margin, section name rotated in it, folio at its foot.
D["B"] = ("Pass rail",
 "A dark rail in the outer margin, cut like the edge of the pass, carries the section name sideways and the page number at its foot. The page itself stays clean; the head is gone.",
 page("B", '<div class="sec" style="display:flex;align-items:baseline;gap:4mm"><span style="font-weight:700;font-size:30pt;color:var(--blue);letter-spacing:-.03em">04</span>'
      '<span style="font-weight:640;font-size:20pt;letter-spacing:-.02em">Adaptation</span></div>' + BODY,
  head=f"""<div class="a" style="right:0;top:0;bottom:0;width:9mm;background:#1e1e1e"></div>
    <div class="a" style="right:0;top:22mm;width:9mm;height:120mm;display:flex;align-items:center;justify-content:center">
      <span class="cap" style="writing-mode:vertical-rl;color:#f4f1ec;letter-spacing:.2em">04 · Adaptation</span></div>
    <div class="a" style="right:0;bottom:12mm;width:9mm;text-align:center;color:var(--amber);font-weight:700;font-size:11pt">9</div>
    <div class="a" style="right:9mm;top:0;bottom:0;width:4mm;background:radial-gradient(60% 50% at 100% 50%,rgb(216 162 94 / .18),transparent)"></div>""",
  foot="""<div class="a" style="left:17mm;bottom:10mm" ><span class="cap" style="color:var(--ink2)">Plux · Team 5709</span></div>""", top="18mm"),
 [("Rail", r"<code>eso-pic</code> <code>\AddToShipoutPictureBG</code>: a 9 mm <code>\fill</code> on the outer edge (<code>\ifodd\value{page}</code> picks the side), <code>\rotatebox{90}</code> for <code>\leftmark</code>."),
  ("Folio", "In the rail, amber, at the foot."),
  ("Section opener", r"Number in Display blue at 30 pt beside the title; <code>titlesec</code> <code>[runin]</code>-style block."),
  ("Cost", "Text block narrows by 4 mm on the outer side (<code>geometry</code> <code>outer=21mm</code>).")])

# C  Dusk band: each section opens under its own painted sky; running pages carry a hairline head.
D["C"] = ("Dusk band",
 "Each section opens under a painted sky from its card kind, edge torn like the brush panels on the cover, with the number and title on it. Running pages carry only a hairline head and a centred folio.",
 page("C", BODY,
  head=f"""<div class="a" style="left:0;right:0;top:0;height:64mm">
    <svg width="210mm" height="64mm" viewBox="0 0 840 256" preserveAspectRatio="none"><defs>
    <filter id="tc" x="-2%" y="-5%" width="104%" height="115%"><feTurbulence type="fractalNoise" baseFrequency="0.012 0.03" numOctaves="3" seed="4" result="c"/>
    <feDisplacementMap in="SourceGraphic" in2="c" scale="34" xChannelSelector="R" yChannelSelector="G" result="a"/>
    <feTurbulence type="fractalNoise" baseFrequency="0.25" numOctaves="2" seed="9" result="n"/><feDisplacementMap in="a" in2="n" scale="12" xChannelSelector="G" yChannelSelector="R"/></filter>
    <mask id="mc"><rect x="-40" y="-40" width="920" height="270" fill="#fff" filter="url(#tc)"/></mask></defs>
    <g mask="url(#mc)"><image href="{SKY['build']}" width="840" height="256" preserveAspectRatio="xMidYMid slice"/></g></svg>
    <div class="a" style="left:17mm;top:15mm;color:#f4f1ec"><div class="cap" style="opacity:.75">Section 4 · 15% of the score</div>
    <div style="font-weight:620;font-size:30pt;letter-spacing:-.025em;line-height:1;margin-top:2mm">Adaptation</div></div>
    <div class="a" style="right:17mm;top:11mm;color:#f4f1ec;font-weight:700;font-size:40pt;letter-spacing:-.04em;opacity:.9">04</div></div>""",
  foot="""<div class="a" style="left:0;right:0;bottom:9mm;text-align:center;font-weight:600;font-size:10pt;color:var(--ink2)">9</div>""", top="66mm"),
 [("Opener", r"<code>\plxOpener{build}{04}{Adaptation}</code>: <code>\includegraphics</code> of a pre-rendered torn sky PNG (eight, one per section, made once by a script from the card backgrounds), full width at the top via <code>\AddToShipoutPictureFG*</code>; text block pushed down with <code>\vspace*</code> in a <code>\twocolumn[...]</code> header."),
  ("Running head", r"<code>fancyhdr</code>: <code>Plux · Adaptation</code> left, <code>5709</code> right, 0.25 pt rule in <code>plxRule</code>."),
  ("Folio", "Centred, label cut, grey."),
  ("Cost", r"Each section starts a page (<code>\clearpage</code>), about +2 pages over 19; eight PNGs, about 150 KB each.")])

# D  Thumb tabs: a coloured tab per section on the outer edge, stepping down the page like a dictionary's.
tabs = "".join(
    f'<div class="a" style="right:0;top:{30 + i * 29}mm;width:{11 if i == 3 else 5}mm;height:26mm;border-radius:1.4mm 0 0 1.4mm;'
    f'background:url({SKY[SKIES[i]]}) center/cover;{"" if i == 3 else "opacity:.55"}">'
    + (f'<div style="writing-mode:vertical-rl;color:#f4f1ec;font-weight:700;font-size:10pt;padding:3mm 2.6mm">04</div>' if i == 3 else "")
    + "</div>" for i in range(8))
D["D"] = ("Thumb tabs",
 "Eight painted tabs step down the outer edge, one per section, each in its card's sky; the open section's tab sticks out with its number. Closed, the report's edge shows where every section starts.",
 page("D", '<div class="sec"><div style="font-weight:700;font-size:44pt;letter-spacing:-.04em;line-height:.85;color:rgb(27 26 23 / .10)">04</div>'
      '<div style="font-weight:640;font-size:20pt;letter-spacing:-.02em;margin-top:1mm">Adaptation</div></div>' + BODY,
  head=tabs + f"""<div class="a" style="left:17mm;right:17mm;top:9mm;display:flex;justify-content:space-between;align-items:center;border-bottom:.25mm solid var(--rule);padding-bottom:2mm">
    <img src="{MARK_INK}" style="height:3.6mm"><span class="cap" style="color:var(--ink2)">End-term report</span></div>""",
  foot="""<div class="a" style="left:17mm;right:17mm;bottom:9mm;display:flex;justify-content:space-between"><span class="cap" style="color:var(--ink2)">Team 5709</span><b style="font-weight:640">9</b></div>"""),
 [("Tabs", r"<code>eso-pic</code> on every page: eight <code>\includegraphics</code> slices of the card skies (clipped with <code>trim</code>), the current one wider with <code>\thesection</code>; position = <code>30mm + 29mm·(n−1)</code>."),
  ("Running head", r"The braced mark (vector PDF, from the app's mark paths) left, report name right, hairline."),
  ("Section opener", "A ghost number at 44 pt, 12% ink, with the title tucked under it."),
  ("Cost", "Tabs show on the edge of a printed copy; in a PDF viewer they read as a contents strip.")])

css = CSS.replace("%FONT%", FONT)
blocks = "".join(f"""<div class="dir"><div class="fit">{pg}</div><div class="notes"><h2>{k} · {name}</h2><p class="one">{one}</p>
<table>{''.join(f'<tr><td>{a}</td><td>{b}</td></tr>' for a, b in prims)}</table></div></div>"""
                 for k, (name, one, pg, prims) in D.items())
(out / "pages.html").write_text(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Plux page systems</title><style>{css}</style></head><body><div class="wrap"><h1>Page systems, round 2</h1>
<p class="intro">Four ways to dress the inside pages. Same page in each: section 4, at 10 pt Allo, 1.15 leading, two columns. Pick one, or mix a head from one with a folio from another.</p>
{blocks}</div></body></html>""")
for k, (name, one, pg, prims) in D.items():
    (out / f"page-{k}.html").write_text(f"""<!doctype html><html><head><meta charset="utf-8"><style>{css}body{{padding:0;background:none}}</style></head><body>{pg}</body></html>""")
print("wrote pages.html")
