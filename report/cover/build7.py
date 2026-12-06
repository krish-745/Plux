"""Round 7: the wall cover (clean chalk tiles, every drawing normalised to one size, a real full-art card in the glow,
a deep glass foot), three copy options; the numbers opener on a short dark head and a dark foot, plus its running page.
    python3 report/cover/build7.py      # writes report/cover/r7/
"""
import base64, pathlib, sys, io, contextlib
here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(here))
with contextlib.redirect_stdout(io.StringIO()):
    import build3 as b3, build4 as b4, build6 as b6
out = here / "r7"; out.mkdir(exist_ok=True)
CH = here / "src" / "chalk"
b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
chalk = lambda n: "data:image/png;base64," + b64(CH / f"{n}.png")
IMG, PM, R = b4.IMG, b4.PM, b6.R

DRAW = ["first_version", "framing_a_problem", "getting_users", "visual_hierarchy", "picking_a_segment", "graphs", "databases",
        "unit_economics", "case_study", "q_mental_arithmetic", "networks", "probability", "prototyping", "metrics", "scheduling",
        "search_trees", "statistics", "timed_sets", "recursion", "laws_of_ux", "q_estimation", "wireframing"]
GROUND = "#0f100d"
# the card families' hues, very faint, so the wall carries a little colour without competing with the hero
HUES = ["rgb(127 167 224 / .13)", "rgb(229 143 168 / .12)", "rgb(95 184 166 / .12)", "rgb(217 180 74 / .12)", "rgb(169 143 216 / .13)", "rgb(224 138 60 / .12)", "rgb(143 211 166 / .11)"]

def wall(hero, hero_at=(2, 1), cols=4, rows=5, top=40, tile=42, gap=4.4):
    left = (210 - cols * tile - (cols - 1) * gap) / 2
    s, i = "", 0
    for r in range(rows):
        for c in range(cols):
            x, y = left + c * (tile + gap), top + r * (tile + gap)
            if (r, c) == hero_at:
                hx, hy = x, y
                continue
            hue = HUES[i % len(HUES)]
            s += (f'<div class="a" style="left:{x:.1f}mm;top:{y:.1f}mm;width:{tile}mm;height:{tile}mm;border-radius:2.6mm;'
                  f'background:radial-gradient(90% 90% at 50% 100%,{hue},transparent 75%),#181915;'
                  f'box-shadow:inset 0 0 0 .25mm rgb(255 255 255 / .045)"><img src="{chalk(DRAW[i % len(DRAW)])}" style="width:100%;height:100%;opacity:.34" alt=""></div>')
            i += 1
    cx, cy = hx + tile / 2, hy + tile / 2
    glow = f'<div class="a" style="inset:0;z-index:2;background:radial-gradient(66mm 58mm at {cx:.0f}mm {cy:.0f}mm,rgb(216 162 94 / .40),transparent 75%)"></div>'
    w = 76
    return s + glow + f'<img class="a" src="{R(hero)}" style="left:{cx - w / 2:.1f}mm;top:{cy - w * 1.31 / 2:.1f}mm;width:{w}mm;transform:rotate(-3deg);z-index:5" alt="">'

def glass(h=96):
    """A progressive glass foot: stacked blur layers, each stronger and masked lower, so the blur ramps up with no edge;
    a light dark tint under the type, warmed faintly by the hero's glow."""
    layers = ""
    for i, (blur, a0, a1) in enumerate([(0.4, 0, 30), (0.9, 15, 50), (1.8, 35, 70), (3.2, 55, 100)]):
        m = f"linear-gradient(180deg,transparent {a0}%,#000 {a1}%)"
        layers += (f'<div class="a" style="left:0;right:0;bottom:0;height:{h}mm;z-index:{8 + i};backdrop-filter:blur({blur}mm);-webkit-backdrop-filter:blur({blur}mm);'
                   f'-webkit-mask-image:{m};mask-image:{m}"></div>')
    tint = (f'<div class="a" style="left:0;right:0;bottom:0;height:{h}mm;z-index:12;pointer-events:none;'
            f'background:linear-gradient(180deg,rgb(15 16 13 / 0),rgb(15 16 13 / .28) 45%,rgb(15 16 13 / .72)),'
            f'radial-gradient(60% 70% at 18% 100%,rgb(216 162 94 / .20),transparent 70%),radial-gradient(55% 60% at 92% 100%,rgb(127 167 224 / .16),transparent 70%)"></div>')
    return layers + tint

def foot():
    return (f'<img class="a" src="{IMG["mark"]}" style="left:16mm;bottom:22mm;width:44mm;z-index:14" alt="">'
            f'<div class="a cap" style="left:16.6mm;bottom:15mm;z-index:14">End-term report</div>'
            + b4.code(9, right=16, bottom=15).replace('class="code" style="', 'class="code" style="z-index:14;', 1))

COPY = [("Chalk, until you prove it.", "card-pitching-advanced"),
        ("Every skill starts as a sketch.", "card-mock_rounds-advanced"),
        ("Proven, not just completed.", "card-pitching-advanced")]
C = {n + 1: (t, f'<section class="cover" style="background:{GROUND}">'
                f'<div class="a h" style="left:16mm;top:15mm;font-size:12mm;z-index:12">{t}</div>{wall(hero)}{glass()}{foot()}</section>')
     for n, (t, hero) in enumerate(COPY)}

# ---------------- the numbers opener, dark head and dark foot ----------------
ACC, ACC_D = "#c2611a", "#eda461"
DARK = "#1c1d16"
HEAD = 58
stat = lambda n, l: (f'<div><div style="font-size:30pt;font-weight:700;letter-spacing:-.045em;line-height:.9;color:{ACC}">{n}</div>'
                     f'<div style="font-size:10pt;color:#4f4c46;margin-top:1.6mm;line-height:1.2">{l}</div></div>')
k = lambda s: f'<b style="color:{ACC};font-weight:680">{s}</b>'
H = lambda n, t: f'<h3><span class="n">{n}</span>{t}</h3>'
P_ = lambda t: f"<p>{t}</p>"
TXT = [H("4.1", "Adobe's eight cases") + P_(f"Eight changes, three students, one reset per case: {k('24')} runs. {k('21')} re-plan from the student's own data; {k('3')} are refused with the rule named (422, 409)."),
       H("4.2", "One sentence moves the week") + P_(f"Hackathon on Saturday: {k('1 h 8')} moves to Friday and Sunday. The week still holds {k('480 of 480')} minutes; nothing moves until Approve."),
       H("4.3", "Hours down, week down") + P_(f"C011 cuts {k('5 h')} to {k('2 h')}: the week drops from {k('300')} to {k('119')} minutes and keeps every course."),
       H("4.4", "Interest versus grades") + P_(f"A mismatch is flagged after {k('4')} tested answers if the chance of reaching the goal level falls below {k('20%')}."),
       H("4.5", "Tested one change at a time") + P_(f"On {k('132')} students: fewer hours lowered the load {k('97 of 97')}; a better score moved the plan forward {k('97 of 97')}; a goal switch changed it {k('132 of 132')}.")]
FIG = f'<figure><img src="{b3.SHOT}" alt=""></figure>'
FOOTBAR = (f'<div class="a" style="left:0;right:0;bottom:0;height:13mm;background:{DARK};display:flex;align-items:center;justify-content:space-between;padding:0 17mm;'
           f'font-size:10pt;color:rgb(244 241 236 / .62)"><span style="display:flex;align-items:center;gap:2.4mm"><img src="{IMG["mark"]}" style="height:3.6mm" alt="">End-term report</span>'
           f'<span style="display:flex;gap:6mm;align-items:center"><span>4 · Adaptation</span><b style="color:#f4f1ec;font-weight:640">9</b></span></div>')
def opener(stats):
    return (f'<div class="a" style="left:0;right:0;top:0;height:{HEAD}mm;background:{DARK}"></div>'
            f'<div class="a" style="inset:0 0 auto 0;height:{HEAD}mm;background:radial-gradient(60% 90% at 88% 0%,rgb(216 162 94 / .16),transparent 70%)"></div>'
            + b3.panel("build", "mock_rounds", w=66, h=66, x=142, y=-4, rot=7, cx=.1, cy=.14, cw=.78)
            + f'<div class="a" style="left:17mm;top:14mm;color:#f4f1ec"><div style="font-size:10pt;font-weight:640;color:{ACC_D};letter-spacing:.02em">Section 4</div>'
              f'<div style="font-weight:640;font-size:24pt;letter-spacing:-.03em;line-height:1;margin-top:1.5mm">Adaptation</div></div>'
            + f'<div class="a" style="left:17mm;width:118mm;top:32mm;font-size:16pt;line-height:1.15;font-weight:560;letter-spacing:-.015em;color:#f4f1ec">'
              f'A plan earns trust when it moves for the <span style="color:{ACC_D}">right reasons</span> and holds still for the wrong ones.</div>'
            + f'<div class="a" style="left:17mm;right:17mm;top:{HEAD + 7}mm;display:grid;grid-template-columns:repeat({len(stats)},1fr);gap:5mm">'
            + "".join(stat(n, l) for n, l in stats) + "</div>")
STATS = [("21/24", "Adobe's cases re-plan"), ("3", "refused, rule named"), ("480/480", "minutes kept after a hackathon"), ("97/97", "fewer hours, lighter week")]
P = {1: ("Opener, numbers", opener(STATS) + b6.cols(TXT[0], TXT[1], FIG, TXT[2], TXT[3], TXT[4], top=HEAD + 27).replace("bottom:20mm", "") + FOOTBAR)}
P[2] = ("Running page", f'<div class="a" style="left:0;right:0;top:0;height:13mm;background:{DARK};display:flex;align-items:center;justify-content:space-between;padding:0 44mm 0 17mm;'
        f'font-size:10pt;color:rgb(244 241 236 / .62)"><span><b style="color:{ACC_D};font-weight:640">4</b>&nbsp; Adaptation</span><span>Team 5709</span></div>'
        + b3.panel("build", "mock_rounds", w=30, h=30, x=176, y=-3, rot=8, cx=.05, cy=.08, cw=.9, rough=8, fray=3)
        + f'<div class="a" style="left:17mm;right:17mm;top:22mm;display:grid;grid-template-columns:repeat(3,1fr);gap:5mm">'
        + stat("132", "students, one change each") + stat("97/97", "fewer hours, lower load") + stat("0", "institute rules relaxed") + "</div>"
        + b6.cols(TXT[3], TXT[4], FIG, TXT[0], TXT[2], top=46) + FOOTBAR.replace("9</b>", "10</b>"))

PCSS = b6.PCSS + ".pg .tx{bottom:20mm}"
css = b4.CSS.replace("%FONT%", b4.FONT) + PCSS
def sheet(title, items):
    figs = "".join(f'<figure><div class="fit">{pg}</div><figcaption><b>{n} · {name}</b></figcaption></figure>' for n, name, pg in items)
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{css}{b4.SHELL}</style></head><body><div class="wrap"><h1>{title}</h1><div class="grid">{figs}</div></div>{b4.FIT}</body></html>'
covers = [(n, t, body) for n, (t, body) in C.items()]
pages = [(n, name, f'<section class="pg">{pg}</section>') for n, (name, pg) in P.items()]
(out / "covers.html").write_text(sheet("The wall, three lines", covers))
(out / "pages.html").write_text(sheet("Numbers opener, dark head and foot", pages))
for kind, items in (("cover", covers), ("page", pages)):
    for n, name, pg in items:
        (out / f"{kind}-{n}.html").write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{css}body{{margin:0}}</style></head><body>{pg}{b4.FIT}</body></html>')
# FROZEN cover (product lead's pick, 6 Dec): copy 1's line on copy 2's hero card
FINAL = (f'<section class="cover" style="background:{GROUND}"><div class="a h" style="left:16mm;top:15mm;font-size:12mm;z-index:12">Chalk, until you prove it.</div>'
         f'{wall("card-mock_rounds-advanced")}{glass()}{foot()}</section>')
(out / "cover-final.html").write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{css}body{{margin:0}}@page{{size:210mm 297mm;margin:0}}</style></head><body>{FINAL}{b4.FIT}</body></html>')
print("ok")
