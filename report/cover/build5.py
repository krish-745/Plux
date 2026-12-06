"""Round 5: cover 2 (the table) with cover 4's glow, five experimental covers, five inside-page treatments.
    python3 report/cover/build5.py      # writes report/cover/r5/
"""
import pathlib, sys, io, contextlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
with contextlib.redirect_stdout(io.StringIO()):
    import build3 as b3, build4 as b4
from build4 import card, code, IMG, PM

out = pathlib.Path(__file__).resolve().parent / "r5"
out.mkdir(exist_ok=True)
GLOW = lambda at, a=.30, size="60% 42%": f'<div class="a" style="inset:0;background:radial-gradient({size} at {at},rgb(216 162 94 / {a}),transparent 72%)"></div>'
MARK = lambda w, pos: f'<img class="a" src="{IMG["mark"]}" style="{pos};width:{w}mm" alt="">'
TABLE = (card(0, 58, 8, 40, rot=-14, z=1) + card(2, 58, 128, 34, rot=11, z=2) + card(1, 58, 18, 150, rot=8, z=3)
         + card(3, 62, 120, 152, rot=-7, z=4) + card(4, 78, 66, 84, rot=-2, z=6))
LINE = f'Plux{PM} plans the week,<br>teaches it, proves it.'
C = {}
C[1] = ("Table, glow below", "#141511", GLOW("50% 100%", .34, "75% 38%") + TABLE
        + f'<div class="a h" style="left:16mm;bottom:16mm;font-size:10mm;z-index:9">{LINE}</div>' + code(15, right=16, bottom=16))
C[2] = ("Table, glow above", "#141511", GLOW("50% 0%", .30, "80% 34%") + TABLE
        + f'<div class="a h" style="left:16mm;bottom:16mm;font-size:10mm;z-index:9">{LINE}</div>' + code(15, right=16, bottom=16))

# 3 Pack: a foil pack torn open at the top, the five rungs spilling out of it.
pack = """<div class="a" style="left:52mm;top:150mm;width:106mm;height:132mm;border-radius:3mm;z-index:1;overflow:hidden;
  background:linear-gradient(160deg,#2a2722,#14130f);box-shadow:0 14mm 28mm -8mm rgb(0 0 0 / .8),inset 0 0 0 .4mm rgb(255 255 255 / .06)">
  <div class="foil shard" style="position:absolute;inset:0;opacity:.45;mix-blend-mode:color-dodge;background:conic-gradient(from 30deg at 30% 40%,rgb(255 120 200 / .35),rgb(120 220 255 / .35),rgb(255 230 120 / .35),rgb(140 255 180 / .3),rgb(255 120 200 / .35))"></div>
  <img src="%M%" style="position:absolute;left:18mm;top:58mm;width:70mm"></div>
<div class="a" style="left:52mm;top:146mm;width:106mm;height:8mm;z-index:2;background:#141511;clip-path:polygon(0 0,100% 0,100% 40%,92% 70%,84% 35%,75% 80%,66% 30%,57% 75%,48% 40%,39% 85%,30% 35%,21% 70%,12% 30%,4% 75%,0 50%)"></div>""".replace("%M%", IMG["mark"])
spill = "".join(card(i, 50, 78 + (i - 2) * 22, 96 - abs(i - 2) * 10, rot=(i - 2) * 12, z=0) for i in range(5))
C[3] = ("Pack", "#141511", GLOW("50% 52%", .26) + spill + pack
        + f'<div class="a h" style="left:16mm;top:16mm;font-size:13mm">Five rungs.<br>One skill.</div>' + code(16, right=16, y=18))

# 4 Backs: a wall of chalk card backs, one turned over in full colour.
wall = ""
for r in range(5):
    for c in range(4):
        x, y = 14 + c * 47, 52 + r * 46
        if (r, c) == (2, 1):
            continue
        wall += (f'<div class="a" style="left:{x}mm;top:{y}mm;width:42mm;height:42mm;border-radius:3mm;background:#191a17;overflow:hidden;'
                 f'box-shadow:inset 0 0 0 .3mm rgb(255 255 255 / .05)"><img src="{IMG["ch_" + ["first_version","framing_a_problem","getting_users","visual_hierarchy","pitching","unit_economics"][(r * 4 + c) % 6]]}" '
                 f'style="width:100%;height:100%;object-fit:contain;opacity:.32"></div>')
C[4] = ("The wall", "#0f100d", wall + card(4, 50, 57, 132, rot=-5, z=5) + GLOW("38% 55%", .22, "40% 30%")
        + f'<div class="a h" style="left:16mm;top:16mm;font-size:12mm">One of these is proven.</div>' + MARK(40, "left:16mm;bottom:14mm") + code(14, right=16, bottom=14))

# 5 Macro: one card far too big, only the rooster and the foil left on the page.
C[5] = ("Macro card", "#0f100d", card(4, 300, -50, -30, rot=-8, z=1)
        + '<div class="a" style="inset:0;background:linear-gradient(180deg,transparent 60%,#0f100d 86%);z-index:7"></div>'
        + f'<div class="a h" style="left:16mm;bottom:30mm;font-size:12mm;z-index:8">{LINE}</div>' + MARK(40, "left:16mm;bottom:14mm;z-index:8")
        + f'<div style="position:relative;z-index:9">{code(14, right=16, bottom=14)}</div>')

# 6 Deck: the five stacked, offset straight down like a deck spread on a counter, gold on top.
deck = "".join(card(i, 92, 59 - i * 2, 210 - i * 34, z=i + 1) for i in range(5))
C[6] = ("Deck", "#141511", GLOW("50% 40%", .28) + deck + f'<div class="a h" style="left:16mm;top:16mm;font-size:11mm;z-index:9">{LINE}</div>' + code(15, right=16, y=18))

# 7 Orbit: the cards round the mascot, like a hand dealt around a table.
import math
orbit = "".join(card(i, 44, 83 + 70 * math.cos(math.radians(-90 + i * 72)), 120 + 70 * math.sin(math.radians(-90 + i * 72)),
                     rot=i * 72, z=i + 1) for i in range(5))
C[7] = ("Orbit", "#121310", GLOW("50% 54%", .32, "45% 32%") + orbit
        + f'<img class="a" src="{IMG["mascot"]}" style="left:85mm;top:130mm;width:40mm;z-index:9">'
        + f'<div class="a h" style="left:16mm;top:16mm;font-size:11mm">Learn it. Prove it.</div>' + MARK(40, "left:16mm;bottom:14mm") + code(14, right=16, bottom=14))

# ---------- inside pages ----------
panel, SHOT, NAME, SKY, WHO = b3.panel, b3.SHOT, "Adaptation", "build", "mock_rounds"
ACC = "#c86a1e"
def T(acc=ACC):
    k = lambda s: f'<b class="k" style="color:{acc}">{s}</b>'
    return dict(k=k)

def body(acc, fig, dark=False, pull=None, lead=True):
    k = lambda s: f'<b class="k" style="color:{acc}">{s}</b>'
    h = lambda s, n=None: f'<h3 style="color:{acc}">{f"<span class=n>{n}</span>" if n else ""}{s}</h3>'
    return f"""
<p class="lede">A plan earns trust when it moves for the right reasons and holds still for the wrong ones. Every change is a
new plan version, tied to its cause, and it can be undone.</p>
{h("Adobe's eight cases", "4.1")}
<p>{"<b>We ran all eight on each of our three students</b>, " if lead else "We ran all eight on each of our three students, "}one reset per case: fewer hours, electives, CGPA across a
line, a catalogue change, a quiz gone wrong or right, a new goal, and an edit that cannot be met.</p>
{pull or ""}
<p>{k("21 of 24")} re-plan from the student's own data. The other {k("3")} are the infeasible edit, refused with the rule named:
dropping a compulsory course returns 422. The plan does not change.</p>
{fig}
{h("One sentence moves the week", "4.2")}
<p>S037 types “I have a hackathon this Saturday, can you move my plan around it?” The agent proposes a card; nothing moves
until Approve. Saturday is kept free, its {k("1 h 8")} moves to Friday and Sunday, and the week still holds {k("8 h of 8 h")}.</p>
<p>The model only reads the sentence. Code computes the week, and only the student's Approve applies it.</p>
{h("Interest versus grades", "4.3")}
<p>Goals choose what to aim at; only tested answers change mastery. When they drift apart, Plux offers two paths and their cost.</p>
{h("Overrides and the impossible", "4.4")}
<p>A rejected course stays out of every later plan. Plux relaxes the student's own rules first and never an institute rule;
if still infeasible, it names the blocking rule and offers the nearest valid plan.</p>
{h("Tested one change at a time", "4.5")}
<p>One input changed on 132 students: fewer hours lowered the load in {k("97 of 97")}; a goal switch changed the plan in {k("132 of 132")}.</p>"""

FIG_MAT = f'<figure class="mat"><img src="{SHOT}" alt=""></figure>'
FIG_CAP = f'<figure><img src="{SHOT}" alt=""><figcaption>One sentence keeps Saturday free.</figcaption></figure>'
PCSS = """
.pg{position:relative;width:210mm;height:297mm;overflow:hidden;font-family:Allo,system-ui,sans-serif;font-size:10pt;line-height:1.15;font-weight:420;
  -webkit-print-color-adjust:exact;print-color-adjust:exact;background:#fbfaf7;color:#1b1a17}
.pg .a{position:absolute}
.pg .tx{position:absolute;left:17mm;right:17mm;top:var(--top);bottom:18mm;column-count:var(--cols,2);column-gap:7mm;column-fill:auto}
.pg p{margin-bottom:5pt}
.pg .lede{font-size:12.5pt;line-height:1.22;font-weight:540;margin-bottom:9pt}
.pg h3{font-size:11pt;font-weight:680;margin:10pt 0 3pt;break-after:avoid;letter-spacing:-.005em}
.pg h3 .n{font-size:9pt;font-weight:620;opacity:.55;margin-right:2mm;letter-spacing:.04em}
.pg .k{font-weight:680}
.pg figure{break-inside:avoid;margin:7pt 0 8pt}
.pg figure img{width:100%;aspect-ratio:16/10;object-fit:cover;object-position:top;border-radius:1.2mm;display:block}
.pg figcaption{font-size:10pt;color:#6a675f;margin-top:3pt;text-align:center}
.pg figure.mat{background:#1c1d16;padding:3mm;border-radius:2mm}
.pg .ttl{font-weight:640;letter-spacing:-.03em;line-height:1}
.pg .pull{break-inside:avoid;margin:8pt 0;padding:3mm 0;border-top:.4mm solid currentColor;border-bottom:.25mm solid rgb(0 0 0 / .1)}
.pg .pull b{display:block;font-size:26pt;font-weight:700;letter-spacing:-.04em;line-height:1}
.pg .pull span{font-size:10pt;opacity:.75}
"""
pull = lambda acc: f'<div class="pull" style="color:{acc}"><b>21 / 24</b><span style="color:#1b1a17">re-plan; 3 refused with the rule named</span></div>'
head = lambda dark=False, h=46: (f'<div class="a" style="left:17mm;top:{h - 26}mm;font-size:24pt" class="ttl"><span class="ttl" style="color:{"#f4f1ec" if dark else "#1b1a17"}">{NAME}</span></div>'
                                 + panel(SKY, WHO, w=44, h=44, x=158, y=-4, rot=8, cx=.08, cy=.12, cw=.84)
                                 + f'<div class="a" style="left:17mm;right:17mm;top:{h}mm;border-top:.3mm solid {"rgb(244 241 236 / .18)" if dark else "#e2ded5"}"></div>')
P = {}
# 1 Accent: one section colour for heads and key numbers; screenshot on a dark mat; a pull stat.
P[1] = ("Accent", head() + f'<div class="tx" style="--top:52mm">{body(ACC, FIG_MAT, pull=pull(ACC))}</div>')
# 2 Dark: the whole page on the cover's ground; amber heads, paper text, mint numbers.
FIG_DARK = FIG_CAP.replace("<figcaption>", '<figcaption style="color:rgb(244 241 236 / .55)">')
PULL_DARK = pull("#8fd3a6").replace("color:#1b1a17", "color:#f4f1ec")
P[2] = ("Dark page", '<div class="a" style="inset:0;background:#1c1d16"></div>' + GLOW("100% 0%", .18, "60% 30%") + head(True)
        + f'<div class="tx" style="--top:52mm;color:rgb(244 241 236 / .86)">{body("#e9a65c", FIG_DARK, pull=PULL_DARK)}</div>')
# 3 Sidenotes: a wide reading column and a narrow side rail for numbers and the screenshot.
side = f"""<div class="a" style="left:142mm;right:17mm;top:52mm">
  <div style="font-size:26pt;font-weight:700;letter-spacing:-.04em;color:{ACC};line-height:1">21/24</div><div style="font-size:10pt;color:#6a675f;margin-bottom:6mm">cases re-plan</div>
  <div style="font-size:26pt;font-weight:700;letter-spacing:-.04em;color:{ACC};line-height:1">97/97</div><div style="font-size:10pt;color:#6a675f;margin-bottom:6mm">fewer hours, lower load</div>
  <img src="{SHOT}" style="width:100%;aspect-ratio:4/5;object-fit:cover;object-position:left top;border-radius:1.2mm"><div style="font-size:10pt;color:#6a675f;margin-top:2mm">The proposal card, then the week.</div></div>"""
P[3] = ("Side rail", head() + side + f'<div class="tx" style="--top:52mm;right:76mm;--cols:1">{body(ACC, "")}</div>')
# 4 Magazine: the lede set big across the page, a drop cap, a torn sky strip as the divider.
mag = body(ACC, FIG_MAT).replace('<p class="lede">A plan earns trust when it moves for the right reasons and holds still for the wrong ones. Every change is a\nnew plan version, tied to its cause, and it can be undone.</p>', "")
P[4] = ("Magazine", head(h=40)
        + f'<div class="a" style="left:17mm;right:17mm;top:46mm;font-size:19pt;line-height:1.12;font-weight:560;letter-spacing:-.015em">A plan earns trust when it moves for the <span style="color:{ACC}">right reasons</span> and holds still for the wrong ones.</div>'
        + panel(SKY, None, w=240, h=14, x=-15, y=72, rough=8, fray=3)
        + f'<div class="tx" style="--top:88mm">{mag}</div>')
# 5 Card grammar: each subsection head sits on a card plate; results as the card's foot row.
cardbody = body(ACC, FIG_MAT).replace('<h3 style="color:#c86a1e">', '<h3 class="plate">')
foot = f"""<div style="break-inside:avoid;display:grid;grid-template-columns:repeat(3,1fr);background:#1c1d16;color:#f4f1ec;border-radius:2mm;margin:6pt 0;text-align:center">
 <div style="padding:2mm"><div style="font-size:9pt;opacity:.55">Re-plan</div><b style="font-size:14pt">21</b></div>
 <div style="padding:2mm;box-shadow:inset .2mm 0 rgb(255 255 255 / .1)"><div style="font-size:9pt;opacity:.55">Refused</div><b style="font-size:14pt;color:#e9a65c">3</b></div>
 <div style="padding:2mm;box-shadow:inset .2mm 0 rgb(255 255 255 / .1)"><div style="font-size:9pt;opacity:.55">Students</div><b style="font-size:14pt">3</b></div></div>"""
P[5] = ("Card grammar", head() + '<style>.pg h3.plate{display:flex;align-items:center;gap:2mm;background:#24221f;color:#f4f1ec;padding:1.6mm 2.6mm;border-radius:1.6mm;box-shadow:inset 0 0 0 .25mm rgb(200 106 30 / .55)}.pg h3.plate .n{color:#e9a65c;opacity:1}</style>'
        + f'<div class="tx" style="--top:52mm">{cardbody.replace("<p>"+ "<b class", "<p><b class", 1).replace(pull(ACC), "")}</div>'.replace("{fig}", "").replace('<figure class="mat">', foot + '<figure class="mat">', 1))

css = b4.CSS.replace("%FONT%", b4.FONT) + PCSS
SHELL = b4.SHELL if hasattr(b4, "SHELL") else ""
def sheet(title, items):
    figs = "".join(f'<figure><div class="fit">{pg}</div><figcaption><b>{n} · {name}</b></figcaption></figure>' for n, name, pg in items)
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{css}{SHELL}</style></head><body><div class="wrap"><h1>{title}</h1><div class="grid">{figs}</div></div>{b4.FIT}</body></html>'
covers = [(n, name, f'<section class="cover" style="background:{g}">{body_}</section>') for n, (name, g, body_) in C.items()]
pages = [(n, name, f'<section class="pg">{pg}</section>') for n, (name, pg) in P.items()]
(out / "covers.html").write_text(sheet("Covers, round 5", covers))
(out / "pages.html").write_text(sheet("Inside pages, round 5", pages))
for kind, items in (("cover", covers), ("page", pages)):
    for n, name, pg in items:
        (out / f"{kind}-{n}.html").write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{css}body{{margin:0}}</style></head><body>{pg}{b4.FIT}</body></html>')
print("ok")
