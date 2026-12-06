"""Round 3: five takes on cover 6 (torn painted skies, the skill-card clay animals, the mascot set inline after "Plux"),
and five page systems native to it.

    python3 report/cover/build3.py        # writes report/cover/r3/covers.html, pages.html, cover-N.html, page-N.html
"""
import base64, pathlib, re

here = pathlib.Path(__file__).resolve().parent
root = here.parent.parent
src, art, out = here / "src", here / "src" / "art", here / "r3"
out.mkdir(exist_ok=True)
b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
FONT = b64(src / "AlloVariable.woff2")
IMG = {p.stem: f"data:image/webp;base64,{b64(p)}" for p in art.glob("*.webp")}
m = (src / "mascot.svg").read_text()
m = re.sub(r"<title>.*?</title>", "", m).replace("<defs></defs>", '<defs></defs><rect x="142" y="226" width="336" height="236" rx="96" fill="#10141f"/>', 1)
IMG["mascot"] = "data:image/svg+xml;base64," + base64.b64encode(m.encode()).decode()
wm = (art / "wordmark.svg").read_text()
IMG["mark"] = "data:image/svg+xml;base64," + base64.b64encode(wm.encode()).decode()
IMG["mark_ink"] = "data:image/svg+xml;base64," + base64.b64encode(wm.replace("#f4f1ec", "#1b1a17").encode()).decode()
SHOT = "data:image/jpeg;base64," + b64(root / "report-src/img/demo/walkthrough-s037-04d-approved.jpg")

GROUND = "#1c1d16"
CSS = """
@font-face{font-family:Allo;src:url(data:font/woff2;base64,%FONT%) format('woff2-variations');font-weight:100 900}
:root{--paper:#f4f1ec;--mute:rgb(244 241 236 / .6);--amber:#d8a25e;--ink:#1b1a17;--ink2:#5f5c55;--rule:#e2ded5;--sheet:#fbfaf7}
*{box-sizing:border-box;margin:0;padding:0}
.cover,.page{position:relative;width:210mm;height:297mm;overflow:hidden;font-family:Allo,system-ui,sans-serif;isolation:isolate;
  -webkit-print-color-adjust:exact;print-color-adjust:exact}
.cover{color:var(--paper);background:%GROUND%;font-weight:430}
.a{position:absolute}
.h{font-weight:560;letter-spacing:-.025em;line-height:1.04}
.h .pm{display:inline-block;height:.86em;width:auto;vertical-align:-.1em;margin:0 .06em 0 .1em}
.small{font-size:10pt;color:var(--mute);line-height:1.35}
.cap{font-size:9pt;font-weight:620;letter-spacing:.13em;text-transform:uppercase}
img{display:block}
svg{display:block;overflow:visible}
@page{size:A4;margin:0}
"""

_seed = [100]
def panel(sky, who=None, w=84, h=104, x=0, y=0, rot=0, cx=0.1, cy=0.18, cw=0.8, rough=16, fray=5, z=0):
    """A torn painted panel, w x h mm at (x, y), turned rot degrees; `who` stands in it."""
    _seed[0] += 1
    s, sd = 4, _seed[0]
    W, H = w * s, h * s
    inner = f'<image href="{IMG["bg_" + sky]}" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice"/>'
    if who:
        inner += f'<image href="{IMG["sk_" + who]}" x="{W * cx}" y="{H * cy}" width="{W * cw}" height="{W * cw}"/>'
    return f"""<svg class="a" style="left:{x}mm;top:{y}mm;transform:rotate({rot}deg);z-index:{z}" width="{w}mm" height="{h}mm" viewBox="0 0 {W} {H}" aria-hidden="true">
<defs><filter id="f{sd}" x="-4%" y="-4%" width="108%" height="108%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency="0.011" numOctaves="3" seed="{sd}" result="c"/>
<feDisplacementMap in="SourceGraphic" in2="c" scale="{rough * s}" xChannelSelector="R" yChannelSelector="G" result="a"/>
<feTurbulence type="fractalNoise" baseFrequency="0.22" numOctaves="2" seed="{sd + 7}" result="n"/>
<feDisplacementMap in="a" in2="n" scale="{fray * s}" xChannelSelector="G" yChannelSelector="R"/></filter>
<mask id="m{sd}"><rect x="{7 * s}" y="{7 * s}" width="{W - 14 * s}" height="{H - 14 * s}" fill="#fff" filter="url(#f{sd})"/></mask></defs>
<g mask="url(#m{sd})">{inner}</g></svg>"""

PM = f'<img class="pm" src="{IMG["mascot"]}" alt="">'
LINE = f"Plux{PM} plans a student's week,<br>teaches it, and proves<br>what they know."
MARK = lambda w, x, y, extra="": f'<img class="a" src="{IMG["mark"]}" style="left:{x}mm;top:{y}mm;width:{w}mm;{extra}" alt="">'

C = {}
# 1 The original three, new animals: the owl reviewing, the peacock showing off its hierarchy, the rabbit on the clock.
C[1] = ("Three panels, new cast", f"""
<div class="a h" style="left:14mm;right:14mm;top:16mm;text-align:center;font-size:11.5mm">{LINE}</div>
{panel("design", "code_review", x=-16, y=98, rot=-13)}
{panel("sys", "visual_hierarchy", x=58, y=92, rot=-3)}
{panel("quant", "timed_sets", x=134, y=100, rot=-9, cy=.14)}
{MARK(120, 14, 236)}
<div class="a h" style="right:14mm;bottom:19mm;font-size:16mm;color:var(--amber)">5709</div>""")

# 2 Five in a row: a wave of small panels across the middle, each tilted its own way.
five = [("math", "first_version", -12, 112, -8), ("code", "q_mental_arithmetic", 30, 100, 5), ("design", "scheduling", 72, 110, -4),
        ("quant", "search_trees", 114, 98, 7), ("build", "unit_economics", 156, 108, -6)]
C[2] = ("Five in a row", f"""
<div class="a h" style="left:16mm;right:16mm;top:18mm;font-size:12.5mm">{LINE}</div>
{''.join(panel(s, w_, w=66, h=82, x=x, y=y, rot=r, cy=.16) for s, w_, x, y, r in five)}
<div class="a small" style="left:16mm;top:205mm;max-width:120mm;font-size:12pt">Five of the 53 skills a student can prove, each with its own card.</div>
{MARK(70, 16, 250)}
<div class="a" style="right:16mm;bottom:18mm;text-align:right"><div class="h" style="font-size:13mm;color:var(--amber)">5709</div><div class="cap" style="color:var(--mute)">End-term report</div></div>""")

# 3 The cascade: three panels dealt down the page like cards, the line at the foot.
C[3] = ("Dealt", f"""
{MARK(52, 16, 16)}
<div class="a cap" style="right:16mm;top:19mm;color:var(--mute)">Team 5709</div>
{panel("code", "f_market_sizing", w=110, h=92, x=4, y=34, rot=-6, cx=.08, cy=.12, cw=.84)}
{panel("quant", "metrics", w=96, h=110, x=96, y=82, rot=5, cx=.12, cy=.1, cw=.78)}
{panel("build", "u_gs_prelims", w=104, h=92, x=26, y=146, rot=-3, cx=.12, cy=.08, cw=.76)}
<div class="a h" style="left:16mm;right:16mm;bottom:16mm;font-size:10.5mm">{LINE}</div>""")

# 4 One big sky: the rooster's wall, one panel bleeding off the left and the foot, two small ones pinned to it.
C[4] = ("One big, two small", f"""
<div class="a h" style="left:16mm;right:16mm;top:16mm;font-size:12mm">{LINE}</div>
{panel("prod", "databases", w=170, h=170, x=-20, y=118, rot=-4, cx=.14, cy=.1, cw=.62, rough=22)}
{panel("design", "statistics", w=62, h=74, x=132, y=96, rot=8, cy=.14)}
{panel("math", "prototyping", w=62, h=74, x=140, y=168, rot=-6, cy=.14)}
<div class="a" style="right:16mm;bottom:16mm;text-align:right"><img src="{IMG['mark']}" style="width:46mm;margin-left:auto" alt="">
<div class="cap" style="color:var(--mute);margin-top:3mm">Team 5709 · End-term report</div></div>""")

# 5 The journey: Adobe's six steps, one animal each, two rows of torn skies, a word under each.
steps = [("Assess", "sys", "code_review"), ("Personalise", "code", "framing_a_problem"), ("Learn", "design", "h_research_and_sop"),
         ("Practise", "quant", "q_mental_arithmetic"), ("Adapt", "build", "mock_rounds"), ("Prove", "prod", "visual_hierarchy")]
cells = ""
for i, (word, s, w_) in enumerate(steps):
    x, y = 12 + (i % 3) * 63, 82 + (i // 3) * 86
    cells += panel(s, w_, w=60, h=72, x=x, y=y, rot=(-4, 3, -2, 4, -3, 2)[i], cy=.12)
    cells += f'<div class="a cap" style="left:{x + 8}mm;top:{y + 70}mm;color:var(--mute)"><span style="color:var(--amber)">{i + 1}</span> {word}</div>'
C[5] = ("The journey", f"""
<div class="a h" style="left:16mm;right:16mm;top:16mm;font-size:11mm">{LINE}</div>
{cells}
{MARK(64, 16, 258)}
<div class="a h" style="right:16mm;bottom:17mm;font-size:13mm;color:var(--amber)">5709</div>""")

# ---- page systems ----
SECTIONS = [("Problem", "design", "customer_interviews"), ("Data", "sys", "databases"), ("Personalisation", "code", "framing_a_problem"),
            ("Adaptation", "build", "mock_rounds"), ("Mastery", "math", "timed_sets"), ("Experience", "quant", "getting_users"),
            ("Engineering", "exam", "h_gate_cs"), ("Evaluation", "prod", "evaluating_model")]
SEC = 4
NAME, SKY, WHO = SECTIONS[SEC - 1]

BODY = """
<p class="lede">A plan earns trust when it moves for the right reasons and holds still for the wrong ones. Every change
is a new plan version, tied to the event that caused it, and it can be undone.</p>
<h3>Adobe's eight cases, on three students</h3>
<p>The brief names the changes a buddy must handle: fewer hours, electives and credit headroom, CGPA across a line, a
catalogue change, a quiz gone wrong or right, a new goal, and an edit that cannot be met. We ran all eight on each of
our three students, one reset per case, and recorded the plan before and after.</p>
<figure><img src="%SHOT%" alt=""><figcaption>One sentence keeps Saturday free; the week keeps all 480 minutes.</figcaption></figure>
<p>Twenty-one of the 24 re-plan from the student's own data. The other three are the infeasible edit, and Plux refuses
it on all three students: dropping a compulsory course returns 422 with the course named. The plan does not change.</p>
<h3>One sentence moves the week</h3>
<p>S037 types “I have a hackathon this Saturday, can you move my plan around it?” The agent proposes a change as a card;
nothing moves until the student approves. After Approve, Saturday is kept free, its 1 h 8 of study moves to Friday and
Sunday, and the week still holds 8 h of 8 h.</p>
<p>The model's part is small: it reads the sentence and proposes a busy-day change. Code computes the new week, and only
the student's Approve applies it. With the model down, marking the day busy by hand gives the same result.</p>
<h3>Interest versus grades</h3>
<p>Interests and goals choose what to aim at; only tested answers change mastery. When the two drift apart, Plux says so,
offers two paths and their cost, and lets the student choose.</p>
<h3>Overrides and the impossible</h3>
<p>A rejected course is excluded from every later plan. When a request cannot be met, Plux relaxes the student's own rules
before programme preferences and never relaxes an institute rule. If it is still infeasible, Plux names the blocking rule
and offers the nearest plan that passes the verifier.</p>
<h3>Tested one change at a time</h3>
<p>Metamorphic tests change one input on 132 students and check the direction. Fewer hours lowered the load in 97 of 97
cases; a better prerequisite score moved the plan forward in 97 of 97; a goal switch changed the plan in 132 of 132.</p>
""".replace("%SHOT%", SHOT)

PCSS = """
.page{background:var(--sheet);color:var(--ink);font-size:10pt;line-height:1.15;font-weight:420}
.page .text{position:absolute;left:var(--l,17mm);right:var(--r,17mm);top:var(--top,24mm);bottom:var(--bot,20mm);column-count:2;column-gap:7mm;column-fill:auto}
.page p{margin-bottom:5pt;hyphens:auto;text-align:left}
.page .lede{font-weight:540;font-size:12pt;line-height:1.22;margin-bottom:8pt}
.page h3{font-weight:660;font-size:11pt;letter-spacing:-.005em;margin:9pt 0 3pt;break-after:avoid}
.page figure{break-inside:avoid;margin:6pt 0 8pt}
.page figure img{width:100%;aspect-ratio:16/10;object-fit:cover;object-position:top;border-radius:1.2mm;display:block}
.page figcaption{font-size:10pt;color:var(--ink2);margin-top:3pt;font-weight:400;text-align:center}
.page .pm{display:inline-block;height:1.05em;vertical-align:-.2em;margin:0 .1em}
"""

def page(body, chrome, **v):
    style = ";".join(f"--{k}:{val}" for k, val in v.items())
    return f'<section class="page" style="{style}">{chrome}<div class="text">{body}</div></section>'

def meter(n, tot=8):
    return "".join(f'<i style="display:inline-block;width:3.2mm;height:3.2mm;border-radius:.6mm;margin-left:1mm;'
                   f'background:{"var(--amber)" if i == n - 1 else ("#1b1a17" if i < n - 1 else "rgb(27 26 23 / .14)")}"></i>' for i in range(tot))

PM_INK = f'<img class="pm" src="{IMG["mascot"]}" alt="">'
P = {}

# 1 Torn corner: the section's sky, torn, hangs over the outer top corner with its animal; small head, folio with the mascot.
P[1] = ("Torn corner",
 "Each section's sky hangs off the outer top corner, torn and tilted, with that section's animal standing in it. The title sits beside it in ink. Running pages keep a small torn chip of the same sky in the corner.",
 page(BODY,
  f'<div class="a" style="left:17mm;top:20mm;max-width:118mm"><div class="cap" style="color:var(--ink2)">Section 4 · 15% of the score</div>'
  f'<div style="font-weight:640;font-size:32pt;letter-spacing:-.03em;line-height:1;margin-top:2mm">{NAME}</div></div>'
  + panel(SKY, WHO, w=70, h=70, x=140, y=-8, rot=8, cx=.1, cy=.16, cw=.76)
  + f'<div class="a" style="left:17mm;right:17mm;bottom:9mm;display:flex;justify-content:space-between;align-items:center;font-size:10pt;color:var(--ink2)">'
    f'<span>Plux{PM_INK} End-term report</span><b style="color:var(--ink);font-weight:640">9</b></div>', top="62mm"))

# 2 Dark head: the opener's top third is the cover's ground, one tilted panel and the title in paper; a torn sky strip as the foot.
P[2] = ("Dark head",
 "The opener's top third is the cover: dark ground, the title in paper, one tilted panel with the animal. Every page's foot is a thin torn strip of the section's sky, so the colour carries through the section.",
 page(BODY,
  f'<div class="a" style="left:0;right:0;top:0;height:78mm;background:{GROUND}"></div>'
  + panel(SKY, WHO, w=70, h=80, x=128, y=4, rot=6, cy=.14)
  + f'<div class="a" style="left:17mm;top:20mm;color:var(--paper)"><div class="cap" style="color:var(--mute)">Section 4 · 15% of the score</div>'
    f'<div style="font-weight:620;font-size:34pt;letter-spacing:-.03em;line-height:1;margin-top:3mm">{NAME}</div>'
    f'<div style="font-size:11pt;color:var(--mute);margin-top:4mm;max-width:92mm;line-height:1.3">Moves for the right reasons, holds still for the wrong ones.</div></div>'
  + panel(SKY, None, w=240, h=22, x=-15, y=285, rough=10, fray=4)
  + f'<div class="a" style="right:17mm;bottom:12mm;font-weight:640;color:var(--ink)">9</div>', top="88mm", bot="24mm"))

# 3 Animal in the margin: a slim outer margin holds the section's animal on its swatch; the head and folio live there too.
P[3] = ("Animal margin",
 "A wider outer margin carries the section: its animal on a torn swatch at the top, the name under it, the folio at the foot. The text block stays a clean two columns beside it.",
 page('<div style="column-span:all;margin-bottom:5mm"><div style="font-weight:640;font-size:26pt;letter-spacing:-.03em;line-height:1">'
      f'<span style="color:var(--amber)">04</span> {NAME}</div></div>' + BODY,
  panel(SKY, WHO, w=40, h=46, x=166, y=12, rot=-5, cx=.06, cy=.12, cw=.9)
  + f'<div class="a" style="left:168mm;top:62mm;width:32mm"><div class="cap" style="color:var(--ink2)">04</div><div style="font-weight:640;font-size:11pt">{NAME}</div></div>'
  + '<div class="a" style="left:168mm;bottom:12mm;font-weight:700;font-size:16pt">9</div>'
  + f'<div class="a" style="left:17mm;bottom:12mm;font-size:10pt;color:var(--ink2)">Plux{PM_INK} Team 5709</div>', r="48mm", top="18mm"))

# 4 Painted edge: the outer edge is a full-height torn strip of the section's sky; the animal sits at its foot.
P[4] = ("Painted edge",
 "The outer edge of every page is a torn strip of the section's sky, full height; the section number runs down it and the animal stands at its foot. Closed, the book's edge shows the sections in colour.",
 page('<div style="column-span:all;margin-bottom:5mm"><div class="cap" style="color:var(--ink2)">Section 4</div>'
      f'<div style="font-weight:640;font-size:28pt;letter-spacing:-.03em;line-height:1;margin-top:1.5mm">{NAME}</div></div>' + BODY,
  panel(SKY, None, w=40, h=320, x=186, y=-12, rough=12, fray=4)
  + f'<div class="a" style="left:197mm;top:22mm;writing-mode:vertical-rl;color:var(--paper);font-weight:640;font-size:10pt;letter-spacing:.18em;text-transform:uppercase">04 · {NAME}</div>'
  + f'<img class="a" src="{IMG["sk_" + WHO]}" style="left:177mm;bottom:12mm;width:32mm" alt="">'
  + '<div class="a" style="left:17mm;right:36mm;bottom:10mm;display:flex;justify-content:space-between;font-size:10pt;color:var(--ink2)">'
    f'<span>Plux{PM_INK} End-term report</span><b style="color:var(--ink);font-weight:640">9</b></div>', r="30mm", top="18mm"))

# 5 Cast list: the head is a row of all eight section animals, small; the current one sits on its sky, the rest wait in grey.
cast = "".join(
    (panel(s, w_, w=22, h=22, x=17 + i * 22, y=4, rot=(-4, 3)[i % 2], cx=.04, cy=.06, cw=.92, rough=6, fray=2) if i == SEC - 1 else
     f'<img class="a" src="{IMG["sk_" + w_]}" style="left:{21 + i * 22}mm;top:8mm;width:14mm;filter:grayscale(1);opacity:.35" alt="">')
    for i, (n_, s, w_) in enumerate(SECTIONS))
P[5] = ("Cast list",
 "Across the top of every page, the eight section animals in a row: the current one on its painted sky, the rest in grey. It is a contents strip you can read at a glance; the folio counts the same eight with a meter.",
 page('<div style="column-span:all;margin-bottom:5mm;display:flex;align-items:baseline;justify-content:space-between">'
      f'<div style="font-weight:640;font-size:28pt;letter-spacing:-.03em;line-height:1">{NAME}</div><div class="cap" style="color:var(--ink2)">Section 4 · 15% of the score</div></div>' + BODY,
  cast + '<div class="a" style="left:17mm;right:17mm;top:28mm;border-top:.3mm solid var(--rule)"></div>'
  + f'<div class="a" style="left:17mm;right:17mm;bottom:10mm;display:flex;justify-content:space-between;align-items:center;font-size:10pt;color:var(--ink2)">'
    f'<span>Plux{PM_INK} Team 5709</span><span style="display:flex;align-items:center;gap:2mm"><b style="color:var(--ink);font-weight:640">9</b><span>{meter(SEC)}</span></span></div>', top="34mm"))

css = CSS.replace("%FONT%", FONT).replace("%GROUND%", GROUND) + PCSS
SHELL = """
body{background:#121310;color:#f4f1ec;font-family:Allo,system-ui;padding:24px 16px 64px}
.wrap{max-width:1500px;margin:0 auto}
h1{font-weight:560;font-size:22px;margin-bottom:6px}.intro{color:rgb(244 241 236 / .62);font-size:15px;margin-bottom:22px;max-width:70ch}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:26px 18px}
.fit{width:100%;aspect-ratio:210/297;overflow:hidden;border-radius:3px;container-type:inline-size}
.fit>section{zoom:calc(100cqw / 210mm)}
figcaption{margin-top:8px;font-size:14px;color:rgb(244 241 236 / .62);line-height:1.35}figcaption b{color:#f4f1ec}
"""
def sheet(title, intro, items):
    figs = "".join(f'<figure><div class="fit">{pg}</div><figcaption><b>{n} · {name}</b>{("<br>" + one) if one else ""}</figcaption></figure>' for n, name, one, pg in items)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>{css}{SHELL}</style></head><body><div class="wrap"><h1>{title}</h1><p class="intro">{intro}</p><div class="grid">{figs}</div></div></body></html>"""

covers = [(n, name, "", f'<section class="cover">{body}</section>') for n, (name, body) in C.items()]
pages = [(n, name, one, pg) for n, (name, one, pg) in P.items()]
(out / "covers.html").write_text(sheet("Cover 6, five ways", "Torn skies and the skill-card animals; the mascot sits in the line, right after “Plux”.", covers))
(out / "pages.html").write_text(sheet("Page systems for cover 6", "Five ways to carry the cover inside. Each section gets its own sky and animal; shown on section 4.", pages))
for n, name, _, pg in covers:
    (out / f"cover-{n}.html").write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{css}body{{margin:0}}</style></head><body>{pg}</body></html>')
for n, name, _, pg in pages:
    (out / f"page-{n}.html").write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{css}body{{margin:0}}</style></head><body>{pg}</body></html>')
print("ok")
