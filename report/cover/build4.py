"""Round 4: a different cover family built from the app's skill cards (the holo collectibles), with the team code lockup:
a small "TEAM CODE" set to the exact width of "5709" above it.

    python3 report/cover/build4.py        # writes report/cover/r4/covers.html and cover-N.html
"""
import base64, pathlib, re

here = pathlib.Path(__file__).resolve().parent
src, art, out = here / "src", here / "src" / "art", here / "r4"
out.mkdir(exist_ok=True)
b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
FONT = b64(src / "AlloVariable.woff2")
IMG = {p.stem: f"data:image/webp;base64,{b64(p)}" for p in art.glob("*.webp")}
m = (src / "mascot.svg").read_text()
m = re.sub(r"<title>.*?</title>", "", m).replace("<defs></defs>", '<defs></defs><rect x="142" y="226" width="336" height="236" rx="96" fill="#10141f"/>', 1)
IMG["mascot"] = "data:image/svg+xml;base64," + base64.b64encode(m.encode()).decode()
IMG["mark"] = "data:image/svg+xml;base64," + b64(art / "wordmark.svg")

FAM = {"build": "#e08a3c", "prod": "#d8a25e", "design": "#e58fa8", "code": "#7fa7e0", "quant": "#d9b44a", "sys": "#5fb8a6", "math": "#a98fd8"}
# The proof ladder, one card per rung: chalk, colour, faded, gold foil, full art (SkillCard.tsx).
LADDER = [("first_version", "A first version", "build", "new"), ("framing_a_problem", "Framing a problem", "prod", "progress"),
          ("getting_users", "Getting users", "prod", "shaky"), ("visual_hierarchy", "Visual hierarchy", "design", "proven"),
          ("pitching", "Pitching", "prod", "advanced")]
WORD = {"new": "Not started", "progress": "In progress", "shaky": "Shaky", "proven": "Proven", "advanced": "Proven · Advanced"}
LEVEL = {"new": 0, "progress": 1, "shaky": 1, "proven": 2, "advanced": 3}

def card(i, w, x, y, rot=0, z=1, shadow=True):
    sid, name, fam, proof = LADDER[i]
    col = FAM[fam]
    win = "top:4.5%;left:4.5%;right:4.5%;height:52%" if proof != "advanced" else "inset:0"
    pop = {"new": "top:6%;left:6%;right:6%;height:48%", "progress": "top:8%;left:9%;right:9%;height:44%",
           "shaky": "top:8%;left:9%;right:9%;height:44%", "proven": "top:-9%;left:-2%;right:-2%;height:64%",
           "advanced": "top:-13%;left:-7%;right:-7%;height:72%"}[proof]
    art_src = IMG[f"ch_{sid}"] if proof == "new" else IMG[f"skn_{sid}"]
    sky = "" if proof == "new" else f"background:url({IMG['bg_' + fam]}) center/cover;"
    faded = "filter:saturate(.45) brightness(.85);" if proof == "shaky" else ""
    pips = "".join(f'<i style="height:{h}%;{"background:" + col if n <= LEVEL[proof] else ""}"></i>' for n, h in ((1, 45), (2, 72), (3, 100)))
    foil = ""
    if proof in ("proven", "advanced"):
        foil = ('<div class="foil"></div><div class="glint"></div>' if proof == "proven" else '<div class="foil shard"></div><div class="glint"></div>')
    low = "" if proof == "advanced" else f"""<div class="low"><div class="moves">
      <div><i class="got{' on' if LEVEL[proof] >= 1 else ''}" style="--c:{col}"></i>Explain it in a sentence</div>
      <div><i class="got{' on' if LEVEL[proof] >= 2 else ''}" style="--c:{col}"></i>Use it on a fresh case</div></div>
      <div class="foot"><div><dt>Topics</dt><dd>1</dd></div><div><dt>Proven</dt><dd>{1 if LEVEL[proof] >= 2 else 0} of 1</dd></div><div><dt>Rung</dt><dd>{WORD[proof].split(' · ')[-1]}</dd></div></div></div>"""
    return f"""<div class="card p-{proof}" style="left:{x}mm;top:{y}mm;width:{w}mm;font-size:{w / 20:.2f}mm;transform:rotate({rot}deg);z-index:{z};--fam:{col}{'' if shadow else ';box-shadow:none'}">
  <div class="win" style="{win};{sky}{faded}"></div>{foil}
  <img class="pop" src="{art_src}" style="{pop};{faded}" alt="">
  <div class="plate{' full' if proof == 'advanced' else ''}"><b>{name}</b><span class="pips">{pips}</span></div>{low}</div>"""

CSS = """
@font-face{font-family:Allo;src:url(data:font/woff2;base64,%FONT%) format('woff2-variations');font-weight:100 900}
:root{--paper:#f4f1ec;--mute:rgb(244 241 236 / .6);--amber:#d8a25e}
*{box-sizing:border-box;margin:0;padding:0}
.cover{position:relative;width:210mm;height:297mm;overflow:hidden;color:var(--paper);font-family:Allo,system-ui,sans-serif;font-weight:430;
  isolation:isolate;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.a{position:absolute}
.h{font-weight:560;letter-spacing:-.025em;line-height:1.02}
.pm{display:inline-block;height:.86em;vertical-align:-.1em;margin:0 .06em 0 .1em}
.cap{font-size:9pt;font-weight:620;letter-spacing:.13em;text-transform:uppercase;color:var(--mute)}
img{display:block}
/* the skill card, after base/cards: matte stock, art window, the creature lifting off it, the plate, two checks, a foot */
.card{position:absolute;aspect-ratio:63/88;border-radius:2.4em;background:#1c1b19;
  box-shadow:inset 0 0 0 .08em rgb(255 255 255 / .07),0 1.4em 3em -.6em rgb(0 0 0 / .75),0 .3em .8em rgb(0 0 0 / .4)}
.card.p-new{background:#161917}
.card .win{position:absolute;border-radius:1.9em;overflow:hidden;box-shadow:inset 0 0 0 .06em rgb(0 0 0 / .4);background:#0e100f}
.card.p-advanced .win{border-radius:2.4em}
.card .pop{position:absolute;width:auto;margin:auto;object-fit:contain;object-position:center bottom;z-index:2;
  filter:drop-shadow(0 .6em .8em rgb(0 0 0 / .45))}
.card.p-new .pop{object-position:center;filter:none;opacity:.9}
.card .plate{position:absolute;left:7%;right:7%;top:calc(56.5% - 1.5em);height:3em;display:flex;align-items:center;gap:.8em;padding:0 1em;
  border-radius:.8em;background:#24221f;z-index:3;box-shadow:inset 0 0 0 .07em color-mix(in srgb,var(--fam) 40%,transparent),0 .4em 1em rgb(0 0 0 / .4)}
.card .plate.full{top:auto;bottom:6%;background:rgb(28 27 25 / .82);backdrop-filter:blur(.4em)}
.card .plate b{flex:1;min-width:0;font-size:1.5em;font-weight:760;letter-spacing:-.02em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.card .pips{display:flex;align-items:flex-end;gap:.22em;height:1.1em}
.card .pips i{width:.34em;border-radius:.1em;background:rgb(255 255 255 / .16)}
.card .low{position:absolute;left:7%;right:7%;top:63%;bottom:5%;display:flex;flex-direction:column;justify-content:space-between}
.card .moves div{display:flex;align-items:center;gap:.6em;font-size:1em;color:rgb(244 241 236 / .82);padding:.35em 0}
.card .got{flex:none;width:.78em;height:.78em;border-radius:50%;box-shadow:inset 0 0 0 .1em rgb(255 255 255 / .28)}
.card .got.on{background:var(--c);box-shadow:none}
.card .foot{display:grid;grid-template-columns:repeat(3,1fr);border-radius:.75em;background:rgb(0 0 0 / .28)}
.card .foot div{display:flex;flex-direction:column;align-items:center;gap:.15em;padding:.5em .3em .55em}
.card .foot div+div{box-shadow:inset .07em 0 rgb(255 255 255 / .07)}
.card .foot dt{font-size:.68em;color:rgb(244 241 236 / .45)}
.card .foot dd{font-size:.9em;font-weight:680}
/* the foil: gold sweep on proven, shards on advanced, a glint across both (a still frame of FoilCard) */
.card .foil{position:absolute;inset:0;border-radius:inherit;z-index:4;pointer-events:none;mix-blend-mode:color-dodge;opacity:.55;
  background:repeating-linear-gradient(115deg,transparent 0 1.1em,rgb(255 220 150 / .18) 1.1em 1.25em),
    linear-gradient(120deg,transparent 18%,rgb(255 214 140 / .55) 34%,rgb(170 230 255 / .45) 46%,rgb(255 170 220 / .45) 58%,transparent 76%)}
.card .foil.shard{opacity:.7;background:
    conic-gradient(from 30deg at 30% 40%,rgb(255 120 200 / .35),rgb(120 220 255 / .35),rgb(255 230 120 / .35),rgb(140 255 180 / .3),rgb(255 120 200 / .35)),
    repeating-linear-gradient(60deg,transparent 0 .9em,rgb(255 255 255 / .12) .9em 1em),repeating-linear-gradient(-30deg,transparent 0 1.3em,rgb(255 255 255 / .1) 1.3em 1.4em)}
.card .glint{position:absolute;inset:0;border-radius:inherit;z-index:5;pointer-events:none;mix-blend-mode:screen;
  background:linear-gradient(125deg,transparent 30%,rgb(255 255 255 / .22) 40%,transparent 48%)}
/* the team-code lockup: the label is stretched by script to the exact width of the number */
.code{position:absolute;display:inline-flex;flex-direction:column;align-items:flex-start}
.code .lab{font-size:9pt;font-weight:640;text-transform:uppercase;color:var(--mute);white-space:nowrap;line-height:1;margin-bottom:.12em}
.code .num{font-weight:640;letter-spacing:-.04em;line-height:.8;color:var(--amber)}
@page{size:A4;margin:0}
"""
FIT = """<script>
document.fonts.ready.then(()=>document.querySelectorAll('.code').forEach(c=>{
  const lab=c.querySelector('.lab'), num=c.querySelector('.num'); lab.style.letterSpacing='0px';
  const n=lab.textContent.length, gap=(num.getBoundingClientRect().width-lab.getBoundingClientRect().width)/(n-1);
  lab.style.letterSpacing=gap+'px'; lab.style.marginRight=(-gap)+'px';}));
</script>"""

def code(size, x=None, y=None, right=None, bottom=None):
    pos = ";".join(f"{k}:{v}mm" for k, v in (("left", x), ("top", y), ("right", right), ("bottom", bottom)) if v is not None)
    return f'<div class="code" style="{pos}"><span class="lab">Team code</span><span class="num" style="font-size:{size}mm">5709</span></div>'

PM = f'<img class="pm" src="{IMG["mascot"]}" alt="">'
MARK = lambda w, x, y: f'<img class="a" src="{IMG["mark"]}" style="left:{x}mm;top:{y}mm;width:{w}mm" alt="">'
C = {}

# 1 The hand: the five rungs fanned like cards held, rising from chalk to full art.
fan = "".join(card(i, 62, 74 + (i - 2) * 30, 128 + abs(i - 2) ** 1.6 * 4.5, rot=(i - 2) * 9, z=i + 1) for i in range(5))
C[1] = ("The hand", "#191a15", f"""
<div class="a" style="inset:0;background:radial-gradient(60% 40% at 50% 70%,rgb(216 162 94 / .16),transparent 70%)"></div>
<div class="a h" style="left:16mm;top:16mm;font-size:17mm">Learn it.<br>Prove it.</div>
{code(20, right=16, y=18)}
{fan}
<div class="a" style="left:0;right:0;bottom:16mm;display:flex;justify-content:space-between;padding:0 16mm;align-items:flex-end">
  <img src="{IMG['mark']}" style="width:40mm" alt=""><span class="cap">Five rungs of proof, one skill each</span></div>""")

# 2 The table: cards dropped on a dark table, overlapping at loose angles, the full-art one on top.
table = (card(0, 58, 8, 40, rot=-14, z=1) + card(2, 58, 128, 34, rot=11, z=2) + card(1, 58, 18, 150, rot=8, z=3)
         + card(3, 62, 120, 152, rot=-7, z=4) + card(4, 78, 66, 84, rot=-2, z=6))
C[2] = ("On the table", "#20211a", f"""
<div class="a" style="inset:0;background:radial-gradient(70% 50% at 50% 50%,rgb(255 255 255 / .04),transparent 70%)"></div>
{table}
<div class="a h" style="left:16mm;bottom:16mm;font-size:10mm;z-index:9">Plux{PM} plans the week,<br>teaches it, proves it.</div>
{code(15, right=16, bottom=16)}""")

# 3 The ladder: five cards stepping up the page, each a size bigger, chalk at the foot, full art at the top.
ladder = "".join(card(i, 38 + i * 6, 10 + i * 34, 196 - i * 38, rot=0, z=i + 1) for i in range(5))
C[3] = ("The ladder", "#141511", f"""
<div class="a h" style="left:16mm;top:16mm;font-size:13mm;max-width:110mm">Completed is not proven.</div>
{ladder}
{MARK(46, 16, 262)}
{code(18, right=16, bottom=16)}""")

# 4 One card, life size and then some: the advanced card fills the page, the lockup tucked under its corner.
C[4] = ("One card", "#11120f", f"""
<div class="a" style="inset:0;background:radial-gradient(55% 45% at 50% 48%,rgb(216 162 94 / .22),transparent 72%)"></div>
{card(4, 116, 40, 74, rot=-4, z=2)}
{card(3, 62, 128, 150, rot=10, z=3)}
<div class="a h" style="left:16mm;top:16mm;font-size:11mm">Plux{PM} plans the week,<br>teaches it, proves it.</div>
{MARK(44, 16, 266)}
{code(16, right=16, bottom=16)}""")

# 5 The row: a deck lined up straight across the page, bleeding off both edges, the lockup large and quiet.
row = "".join(card(i % 5, 54, -20 + k * 50, 104, rot=0, z=1) for k, i in enumerate([3, 0, 1, 4, 2]))
C[5] = ("The row", "#1c1d16", f"""
<div class="a h" style="left:16mm;top:16mm;font-size:12mm">A card is proven by a check,<br>never by saying so.</div>
{row}
{code(30, x=16, bottom=18)}
<img class="a" src="{IMG['mark']}" style="right:16mm;bottom:19mm;width:44mm" alt="">""")

css = CSS.replace("%FONT%", FONT)
SHELL = """body{background:#121310;color:#f4f1ec;font-family:Allo,system-ui;padding:24px 16px 64px}
.wrap{max-width:1500px;margin:0 auto}h1{font-weight:560;font-size:22px;margin-bottom:6px}
.intro{color:rgb(244 241 236 / .62);font-size:15px;margin-bottom:22px;max-width:72ch}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:26px 18px}
.fit{width:100%;aspect-ratio:210/297;overflow:hidden;border-radius:3px;container-type:inline-size}
.fit>section{zoom:calc(100cqw / 210mm)}figcaption{margin-top:8px;font-size:14px;color:rgb(244 241 236 / .62)}figcaption b{color:#f4f1ec}"""
covers = [(n, name, f'<section class="cover" style="background:{g}">{body}</section>') for n, (name, g, body) in C.items()]
figs = "".join(f'<figure><div class="fit">{pg}</div><figcaption><b>{n} · {name}</b></figcaption></figure>' for n, name, pg in covers)
(out / "covers.html").write_text(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Plux covers, cards</title><style>{css}{SHELL}</style></head><body><div class="wrap"><h1>Covers from the skill cards</h1>
<p class="intro">The app's holo skill cards, one per rung of proof: chalk, in progress, shaky, proven in gold foil, advanced in full art. “Team code” sits over 5709 at the same width.</p>
<div class="grid">{figs}</div></div>{FIT}</body></html>""")
for n, name, pg in covers:
    (out / f"cover-{n}.html").write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{css}body{{margin:0}}</style></head><body>{pg}{FIT}</body></html>')
print("ok")
