"""Round 6: covers from the app's real cards and packs (rendered by frontend/src/base/cards, captured as PNG into src/real),
and five design-forward inside pages on the torn-corner opener.
    python3 report/cover/build6.py      # writes report/cover/r6/
"""
import base64, pathlib, sys, io, contextlib
here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(here))
with contextlib.redirect_stdout(io.StringIO()):
    import build3 as b3, build4 as b4
out = here / "r6"; out.mkdir(exist_ok=True)
REAL = here / "src" / "real"
_cache = {}
def R(name):
    if name not in _cache:
        _cache[name] = "data:image/png;base64," + base64.b64encode((REAL / f"{name}.png").read_bytes()).decode()
    return _cache[name]
IMG, PM, code = b4.IMG, b4.PM, b4.code
def img(name, w, x, y, rot=0, z=1, extra=""):
    return f'<img class="a" src="{R(name)}" style="left:{x}mm;top:{y}mm;width:{w}mm;transform:rotate({rot}deg);z-index:{z};{extra}" alt="">'
GLOW = lambda at, a=.3, size="60% 42%": f'<div class="a" style="inset:0;background:radial-gradient({size} at {at},rgb(216 162 94 / {a}),transparent 72%)"></div>'
MARK = lambda w, pos: f'<img class="a" src="{IMG["mark"]}" style="{pos};width:{w}mm;z-index:12" alt="">'
small_code = lambda **k: code(9, **k).replace('class="code" style="', 'class="code" style="z-index:12;', 1)
GLASS_BOTTOM = ('<div class="a" style="left:0;right:0;bottom:0;height:78mm;z-index:10;backdrop-filter:blur(5mm) saturate(.8);-webkit-backdrop-filter:blur(5mm);'
                'background:linear-gradient(180deg,rgb(15 16 13 / 0),rgb(15 16 13 / .55) 45%,rgb(15 16 13 / .9));'
                '-webkit-mask-image:linear-gradient(180deg,transparent,#000 40%);mask-image:linear-gradient(180deg,transparent,#000 40%)"></div>')
GLASS_CORNER = ('<div class="a" style="right:0;bottom:0;width:150mm;height:110mm;z-index:10;backdrop-filter:blur(6mm);-webkit-backdrop-filter:blur(6mm);'
                'background:radial-gradient(100% 100% at 100% 100%,rgb(15 16 13 / .92),rgb(15 16 13 / .5) 55%,transparent 80%);'
                '-webkit-mask-image:radial-gradient(100% 100% at 100% 100%,#000 45%,transparent 80%);mask-image:radial-gradient(100% 100% at 100% 100%,#000 45%,transparent 80%)"></div>')
NEW = ["first_version", "framing_a_problem", "getting_users", "visual_hierarchy", "pitching", "picking_a_segment", "mock_rounds",
       "q_mental_arithmetic", "graphs", "databases", "unit_economics", "case_study"]

def wall(hot=(1, 1), hot_card="card-mock_rounds-advanced", cols=4, rows=4, top=46):
    s = ""
    for r in range(rows):
        for c in range(cols):
            if (r, c) == hot:
                continue
            s += img(f"card-{NEW[(r * cols + c) % 12]}-new", 54, -2 + c * 52, top + r * 66, z=1, extra="opacity:.5")
    hx, hy = -2 + hot[1] * 52, top + hot[0] * 66
    return s + GLOW(f"{(hx + 27) / 2.1:.0f}% {(hy + 36) / 2.97:.0f}%", .28, "38% 26%") + img(hot_card, 62, hx - 4, hy - 6, rot=-3, z=5)

C = {}
C[1] = ("Wall, glass foot", "#0f100d", wall()
        + f'<div class="a h" style="left:16mm;top:16mm;font-size:12mm;z-index:12">Chalk, until you prove it.</div>'
        + GLASS_BOTTOM + MARK(40, "left:16mm;bottom:15mm") + small_code(right=16, bottom=15))
C[2] = ("Wall, glass corner", "#0f100d", wall(hot=(1, 2), hot_card="card-q_mental_arithmetic-advanced")
        + f'<div class="a h" style="left:16mm;top:16mm;font-size:12mm;z-index:12">Every card starts as chalk.</div>'
        + GLASS_CORNER + MARK(40, "right:16mm;bottom:30mm") + small_code(right=16, bottom=15))
# 3 Deck: the five rungs dealt in a slant, chalk at the back, full art in front.
rungs = ["card-first_version-new", "card-framing_a_problem-progress", "card-getting_users-shaky", "card-graphs-proven", "card-pitching-advanced"]
deck = "".join(img(n, 70 + i * 6, 4 + i * 26, 150 - i * 22, rot=-10 + i * 4, z=i + 1) for i, n in enumerate(rungs))
C[3] = ("Deck, dealt", "#141511", GLOW("70% 45%", .30, "55% 40%") + deck
        + f'<div class="a h" style="left:16mm;top:16mm;font-size:13mm;z-index:12">Learn it.<br>Prove it.</div>'
        + MARK(40, "left:16mm;bottom:15mm") + small_code(right=16, bottom=15))
# 4 The pack: the real gold pouch, its card rising out of the top.
C[4] = ("Proof opens the pack", "#12131a", GLOW("50% 46%", .32, "50% 34%")
        + img("card-pitching-advanced", 96, 57, 58, rot=-4, z=2)
        + img("pack-gold-pitching", 120, 45, 150, z=3)
        + f'<div class="a h" style="left:16mm;top:16mm;font-size:12mm;z-index:12">Proof opens the pack.</div>'
        + MARK(40, "left:16mm;bottom:15mm") + small_code(right=16, bottom=15))
# 5 The shelf: three packs and what came out of one.
C[5] = ("Shelf", "#12131a", GLOW("50% 60%", .22, "70% 30%")
        + img("pack-bronze-framing_a_problem", 74, 4, 122, rot=-6, z=1) + img("pack-silver-visual_hierarchy", 74, 132, 122, rot=6, z=1)
        + img("pack-gold-pitching", 86, 62, 110, z=2) + img("card-databases-advanced", 62, 74, 36, rot=-3, z=3)
        + f'<div class="a h" style="left:16mm;top:16mm;font-size:11mm;z-index:12;max-width:60mm">Earned,<br>one proof<br>at a time.</div>'
        + GLASS_BOTTOM.replace("78mm", "48mm") + MARK(40, "left:16mm;bottom:15mm") + small_code(right=16, bottom=15))

# ---------------- inside pages ----------------
ACC, ACC2 = "#c2611a", "rgb(194 97 26 / .55)"
SHOT = b3.SHOT
panel = b3.panel
TORN = lambda: panel("build", "mock_rounds", w=70, h=70, x=140, y=-8, rot=8, cx=.1, cy=.16, cw=.76)
CHIP = lambda: panel("build", "mock_rounds", w=34, h=34, x=172, y=-4, rot=8, cx=.06, cy=.1, cw=.88, rough=8, fray=3)
TITLE = lambda y=22: f'<div class="a ttl" style="left:17mm;top:{y}mm;font-size:24pt">Adaptation</div>'
LEDE = lambda top, size=19: (f'<div class="a" style="left:17mm;width:122mm;top:{top}mm;font-size:{size}pt;line-height:1.12;font-weight:560;letter-spacing:-.015em">'
                             f'A plan earns trust when it moves for the <span style="color:{ACC}">right reasons</span> and holds still for the wrong ones.</div>')
P_ = lambda t: f"<p>{t}</p>"
k = lambda s: f'<b style="color:{ACC};font-weight:680">{s}</b>'
H = lambda n, t: f'<h3><span class="n">{n}</span>{t}</h3>'
FIG = f'<figure><img src="{SHOT}" alt=""></figure>'
TXT = [
    H("4.1", "Adobe's eight cases") + P_(f"We ran all eight on each of three students, one reset per case. {k('21 of 24')} re-plan from the student's own data; the other {k('3')} are refused with the rule named."),
    H("4.2", "One sentence moves the week") + P_(f"A hackathon on Saturday: the agent proposes a card, nothing moves until Approve, and the week still holds {k('8 h of 8 h')}."),
    H("4.3", "Interest versus grades") + P_("Goals choose what to aim at; only tested answers change mastery. When they drift apart, Plux offers two paths and their cost."),
    H("4.4", "Overrides and the impossible") + P_("A rejected course stays out. Plux relaxes the student's own rules first and never an institute rule, then names what blocks."),
    H("4.5", "Tested one change at a time") + P_(f"One input changed on 132 students: fewer hours lowered the load in {k('97 of 97')}; a goal switch moved the plan in {k('132 of 132')}."),
]
FILL = P_("Each change is a new plan version, tied to the event that caused it, with what moved and why, and it can be undone from the history.")
def cols(*parts, top, l=17, r=17, n=2):
    return f'<div class="tx" style="--top:{top}mm;left:{l}mm;right:{r}mm;--cols:{n}">{"".join(parts)}</div>'
FOOT = f'<div class="a" style="left:17mm;right:17mm;bottom:10mm;display:flex;justify-content:space-between;font-size:10pt;color:#6a675f"><span>Plux{PM} End-term report</span><b style="color:#1b1a17">9</b></div>'

P = {}
P[1] = ("Opener", TORN() + TITLE() + LEDE(40) + cols(TXT[0], FIG, TXT[1], FILL, TXT[2], TXT[3], TXT[4], FILL, top=72) + FOOT)
idx = "".join(f'<div style="display:flex;gap:3mm;align-items:baseline;margin-bottom:2.4mm"><b style="color:{ACC};font-size:13pt;font-weight:700;width:10mm">{n}</b><span style="font-size:11pt;font-weight:560">{t}</span></div>'
              for n, t in [("4.1", "Adobe's eight cases"), ("4.2", "One sentence moves the week"), ("4.3", "Interest versus grades"), ("4.4", "Overrides and the impossible"), ("4.5", "Tested one change at a time")])
P[2] = ("Opener with index", TORN() + TITLE() + LEDE(40, 17)
        + f'<div class="a" style="left:17mm;top:66mm;width:86mm">{idx}</div>'
        + f'<img class="a" src="{SHOT}" style="left:110mm;top:66mm;width:83mm;aspect-ratio:16/10;object-fit:cover;object-position:top;border-radius:1.4mm" alt="">'
        + cols(TXT[0], TXT[1], FILL, TXT[2], TXT[3], top=128) + FOOT)
stat = lambda n, l: f'<div><div style="font-size:34pt;font-weight:700;letter-spacing:-.045em;line-height:.9;color:{ACC}">{n}</div><div style="font-size:10pt;color:#5f5c55;margin-top:1.5mm">{l}</div></div>'
P[3] = ("Opener with numbers", TORN() + TITLE() + LEDE(40)
        + f'<div class="a" style="left:17mm;right:17mm;top:70mm;display:grid;grid-template-columns:repeat(3,1fr);gap:6mm">'
        + stat("21/24", "Adobe's cases re-plan") + stat("97/97", "fewer hours, lighter week") + stat("0", "institute rules relaxed") + '</div>'
        + cols(TXT[0], TXT[1], FIG, TXT[2], TXT[3], TXT[4], top=98) + FOOT)
P[4] = ("Opener with hero shot", TORN() + TITLE() + LEDE(40)
        + f'<img class="a" src="{SHOT}" style="left:17mm;right:17mm;top:70mm;width:176mm;height:96mm;object-fit:cover;object-position:top;border-radius:1.6mm" alt="">'
        + cols(TXT[0], TXT[1], TXT[2], TXT[3], top=174) + FOOT)
P[5] = ("Running page", CHIP()
        + f'<div class="a" style="left:17mm;top:12mm;font-size:10pt;font-weight:640;color:{ACC}">4 · Adaptation</div>'
        + cols(TXT[2], FILL, TXT[3], FILL, top=26)
        + f'<div class="a" style="left:17mm;right:17mm;top:118mm;font-size:21pt;line-height:1.1;font-weight:560;letter-spacing:-.02em">Plux never switches a goal <span style="color:{ACC}">on its own</span>. It shows both paths and their cost.</div>'
        + cols(TXT[4], FIG, FILL, TXT[0], top=150) + FOOT)

PCSS = """
.pg{position:relative;width:210mm;height:297mm;overflow:hidden;font-family:Allo,system-ui,sans-serif;font-size:10pt;line-height:1.15;font-weight:420;background:#fbfaf7;color:#1b1a17;
  -webkit-print-color-adjust:exact;print-color-adjust:exact}
.pg .a{position:absolute}.pg .ttl{font-weight:640;letter-spacing:-.03em;line-height:1}
.pg .tx{position:absolute;top:var(--top);bottom:20mm;column-count:var(--cols,2);column-gap:7mm;column-fill:balance}
.pg p{margin-bottom:5pt}
.pg h3{font-size:11.5pt;font-weight:680;margin:9pt 0 3pt;break-after:avoid;color:%ACC%;letter-spacing:-.01em}
.pg h3:first-child{margin-top:0}
.pg h3 .n{font-size:10pt;font-weight:600;color:%ACC2%;margin-right:2.2mm}
.pg figure{break-inside:avoid;margin:6pt 0 8pt}
.pg figure img{width:100%;aspect-ratio:16/10;object-fit:cover;object-position:top;border-radius:1.4mm;display:block}
""".replace("%ACC%", ACC).replace("%ACC2%", ACC2)
css = b4.CSS.replace("%FONT%", b4.FONT) + PCSS
def sheet(title, items):
    figs = "".join(f'<figure><div class="fit">{pg}</div><figcaption><b>{n} · {name}</b></figcaption></figure>' for n, name, pg in items)
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{css}{b4.SHELL}</style></head><body><div class="wrap"><h1>{title}</h1><div class="grid">{figs}</div></div>{b4.FIT}</body></html>'
covers = [(n, name, f'<section class="cover" style="background:{g}">{body}</section>') for n, (name, g, body) in C.items()]
pages = [(n, name, f'<section class="pg">{pg}</section>') for n, (name, pg) in P.items()]
(out / "covers.html").write_text(sheet("Covers from the real cards and packs", covers))
(out / "pages.html").write_text(sheet("Inside pages, design first", pages))
for kind, items in (("cover", covers), ("page", pages)):
    for n, name, pg in items:
        (out / f"{kind}-{n}.html").write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{css}body{{margin:0}}</style></head><body>{pg}{b4.FIT}</body></html>')
print("ok", sorted(_cache))
