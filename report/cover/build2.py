"""Round 2 covers: eight static A4 posters, no shader, no ASCII. Everything drawn here is the app's own material:
the pass is drawn by the app's badge code (src/pass.js, bundled from frontend/src/base/pass), the painted skies are the
card backgrounds, the creatures are the skill-card clay art, the type is AlloVariable.

    python3 report/cover/build2.py          # writes report/cover/r2/cover-N.html and index.html
"""
import base64, pathlib, re, json

here = pathlib.Path(__file__).resolve().parent
src, art, out = here / "src", here / "src" / "art", here / "r2"
out.mkdir(exist_ok=True)

b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
FONT = b64(src / "AlloVariable.woff2")
PASS_JS = (src / "pass.js").read_text()
IMG = {p.stem: f"data:image/webp;base64,{b64(p)}" for p in art.glob("*.webp")}

mascot = (src / "mascot.svg").read_text()
mascot = re.sub(r"<title>.*?</title>", "", mascot)
mascot = mascot.replace("<defs></defs>", '<defs></defs><rect x="142" y="226" width="336" height="236" rx="96" fill="#10141f"/>', 1)
IMG["mascot"] = "data:image/svg+xml;base64," + base64.b64encode(mascot.encode()).decode()
logo_ink = (art / "wordmark.svg").read_text()  # the braced {plux} mark, from the app's mark.ts
IMG["logo_ink"] = "data:image/svg+xml;base64," + base64.b64encode(logo_ink.encode()).decode()

CSS = """
@font-face{font-family:Allo;src:url(data:font/woff2;base64,%FONT%) format('woff2-variations');font-weight:100 900}
:root{--paper:#f4f1ec;--mute:rgb(244 241 236 / .56);--amber:#d8a25e;--mint:#8fd3a6}
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:#0e0e0c}
.cover{position:relative;width:210mm;height:297mm;overflow:hidden;color:var(--paper);font-family:Allo,system-ui,sans-serif;
  font-weight:430;isolation:isolate;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.a{position:absolute}
.h{font-weight:560;letter-spacing:-.025em;line-height:.98}
.small{font-size:10pt;font-weight:430;letter-spacing:.005em;color:var(--mute);line-height:1.35}
.cap{font-size:9pt;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:var(--mute)}
img{display:block}
svg{display:block;overflow:visible}
@page{size:A4;margin:0}
@media print{html,body{background:none}.cover{break-after:page}}
"""

def brush(w, h, inner, seed, rough=16, fray=5, inset=7):
    """A painted panel with a rough, dry-brush edge, w x h mm. The edge is a rect pushed about by two noise fields."""
    s = 4  # svg units per mm, so the noise has detail
    W, H = w * s, h * s
    return f"""<svg width="{w}mm" height="{h}mm" viewBox="0 0 {W} {H}" aria-hidden="true">
<defs><filter id="f{seed}" x="-4%" y="-4%" width="108%" height="108%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency="0.011" numOctaves="3" seed="{seed}" result="c"/>
<feDisplacementMap in="SourceGraphic" in2="c" scale="{rough * s}" xChannelSelector="R" yChannelSelector="G" result="a"/>
<feTurbulence type="fractalNoise" baseFrequency="0.22" numOctaves="2" seed="{seed + 7}" result="n"/>
<feDisplacementMap in="a" in2="n" scale="{fray * s}" xChannelSelector="G" yChannelSelector="R"/></filter>
<mask id="m{seed}"><rect x="{inset * s}" y="{inset * s}" width="{W - 2 * inset * s}" height="{H - 2 * inset * s}" fill="#fff" filter="url(#f{seed})"/></mask></defs>
<g mask="url(#m{seed})">{inner(W, H)}</g></svg>"""

def sky(name, extra=""):
    return lambda W, H: f'<image href="{IMG[name]}" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice"/>{extra}'

def pic(name, x, y, w, rot=0, extra=""):
    return f'<img class="a" src="{IMG[name]}" style="left:{x}mm;top:{y}mm;width:{w}mm;transform:rotate({rot}deg);{extra}" alt="">'

PASS_FACE = dict(name="5709", line="Team · End-term report", intro="Plans the week, teaches it, and proves what you know.",
                 tags=["Plan", "Teach", "Prove"], teach=dict(topic="21 of 24 re-plan", proven=True, label="Adobe's cases"),
                 heading="Learning Buddy · Adobe", term="Inter IIT 15.0", days=dict(kept=5, target=5))
DOTS = ["#8fd3a6"] * 21 + ["#d8a25e"] * 3
PASS_BACK = dict(line="Learn it. Prove it.", dots=DOTS, count=dict(n=21, words="of Adobe's 24 changes re-plan; 3 are refused"),
                 facts=["3.3% false proofs", "0 of 20 invented"])

V = {}

# 1 The pass, issued: the real card, straight on, the strap running off the top edge.
V[1] = ("Pass, issued", "#151513", """
<div class="a" style="inset:0;background:radial-gradient(70% 38% at 50% 104%,rgb(216 162 94 / .34),transparent 70%)"></div>
<div class="a strap" style="left:96mm;top:-4mm;width:18mm;height:70mm"></div>
<div class="a" style="left:92mm;top:60mm;width:26mm;height:9mm;border-radius:1.6mm;background:linear-gradient(#55585e,#2a2c30);box-shadow:0 1mm 2mm rgb(0 0 0 / .6)"></div>
<img class="a pass-front" style="left:43mm;top:64mm;width:124mm;border-radius:5mm;box-shadow:0 0 0 .3mm rgb(0 0 0 / .6),0 14mm 22mm -6mm rgb(0 0 0 / .8)" alt="">
<div class="a h" style="left:16mm;bottom:16mm;font-size:15mm">Learn it.<br>Prove it.</div>
<div class="a small" style="right:16mm;bottom:17mm;text-align:right">End-term report<br>Inter IIT Tech Meet 15.0 · Adobe</div>
""")

# 2 Two sides: the headline over the front and back of the pass, the back's field is Adobe's 24 cases.
V[2] = ("Two sides", "#3b3f12", """
<div class="a h" style="left:16mm;top:16mm;font-size:19mm">Every change,<br>re-planned.</div>
<img class="a" src="%MASCOT%" style="right:14mm;top:15mm;width:22mm" alt="">
<img class="a pass-back" style="left:18mm;top:92mm;width:104mm;border-radius:4.2mm;transform:rotate(-7deg);box-shadow:0 12mm 20mm -6mm rgb(0 0 0 / .7)" alt="">
<img class="a pass-front" style="left:92mm;top:112mm;width:104mm;border-radius:4.2mm;transform:rotate(5deg);box-shadow:0 12mm 20mm -6mm rgb(0 0 0 / .75)" alt="">
<div class="a small" style="left:16mm;bottom:15mm">Team 5709 · End-term report</div>
<div class="a small" style="right:16mm;bottom:15mm">Inter IIT Tech Meet 15.0 · Adobe</div>
""")

# 3 Macro: the pass far too big for the page, cut by the edges; only the number and the quote survive.
V[3] = ("Pass, macro", "#0f0f0e", """
<img class="a pass-front" style="left:-38mm;top:-30mm;width:300mm;transform:rotate(-9deg);transform-origin:0 0;border-radius:12mm;filter:saturate(1.05)" alt="">
<div class="a" style="inset:0;background:linear-gradient(180deg,transparent 62%,rgb(15 15 14 / .92) 84%)"></div>
<img class="a" src="%LOGO_INK%" style="left:14mm;bottom:14mm;width:44mm" alt="">
<div class="a small" style="right:16mm;bottom:16mm;text-align:right">End-term report · Adobe</div>
""")

# 4 Painted window: logotype, two-line claim, a dusk sky with the mascot standing in it, one grey line.
V[4] = ("Painted window", "#1f2019", """
<img class="a" src="%LOGO_INK%" style="left:84mm;top:18mm;width:42mm" alt="">
<div class="a h" style="left:0;right:0;top:46mm;text-align:center;font-size:21mm">A buddy that<br>proves it.</div>
<div class="a" style="left:15mm;top:108mm">%BRUSH4%</div>
<div class="a small" style="left:0;right:0;bottom:22mm;text-align:center;font-size:12.5pt">Plux plans a student's week, teaches it,<br>and checks what they can really do.</div>
<div class="a cap" style="left:0;right:0;bottom:12mm;text-align:center">Team 5709 · End-term report</div>
""")

# 5 Olive: a question and its answer, the painted panel bleeding off two edges, the rooster on its crates.
V[5] = ("Olive", "#40440f", """
<div class="a h" style="left:16mm;top:16mm;font-size:18.5mm">Behind?<br>It moves<br>the week.</div>
<img class="a" src="%MASCOT%" style="right:15mm;top:16mm;width:24mm" alt="">
<div class="a" style="left:22mm;top:118mm">%BRUSH5%</div>
<img class="a" src="%LOGO_INK%" style="left:70mm;bottom:22mm;width:48mm" alt="">
""")

# 6 Three panels: one sentence, three tilted skies with three creatures, the logotype huge at the foot.
V[6] = ("Three panels", "#1c1d16", """
<div class="a h" style="left:14mm;right:14mm;top:16mm;text-align:center;font-size:11.5mm;line-height:1.05">Plux plans a student's week,<br>teaches it, and proves<br>what they know.</div>
<div class="a" style="left:-16mm;top:98mm;transform:rotate(-13deg)">%BRUSH6A%</div>
<div class="a" style="left:58mm;top:92mm;transform:rotate(-3deg)">%BRUSH6B%</div>
<div class="a" style="left:134mm;top:100mm;transform:rotate(-9deg)">%BRUSH6C%</div>
<img class="a" src="%LOGO_INK%" style="left:14mm;bottom:15mm;width:120mm" alt="">
<div class="a h" style="right:14mm;bottom:19mm;font-size:16mm;color:var(--amber)">5709</div>
""")

# 7 Chalk: the brief's own distinction, on the board, drawn over by the chalk version of a skill card.
V[7] = ("Chalk", "#161815", """
<div class="a" style="inset:0;background:radial-gradient(80% 55% at 40% 45%,rgb(255 255 255 / .05),transparent 70%)"></div>
<img class="a" src="%CH_GRAPHS%" style="left:40mm;top:96mm;width:170mm;opacity:.85" alt="">
<div class="a h" style="left:16mm;top:18mm;font-size:24mm;line-height:.92">Proven,<br><span style="color:rgb(244 241 236 / .34)">not</span><br><span style="color:rgb(244 241 236 / .34)">completed.</span></div>
<div class="a" style="left:16mm;bottom:16mm;display:flex;gap:10mm;align-items:flex-end">
  <div><div class="h" style="font-size:12mm;color:var(--mint)">3.3%</div><div class="small">of proofs fail the next<br>three new questions</div></div>
  <div><div class="h" style="font-size:12mm;color:rgb(244 241 236 / .4)">7.1%</div><div class="small">for “completed”</div></div></div>
<img class="a" src="%LOGO_INK%" style="right:16mm;bottom:17mm;width:34mm" alt="">
""")

# 8 Twenty-four: a data poster. Each tile is one of Adobe's changes on one student; three are refused.
TILES = "".join(
    f'<div style="border-radius:1.6mm;{("background:#8fd3a6" if i not in (5, 13, 21) else "border:.6mm solid #d8a25e")}"></div>'
    for i in range(24))
TILES = "".join(
    f'<div class="cap" style="align-self:center">{who}</div>' + "".join(
        f'<div style="border-radius:1.6mm;{("background:#8fd3a6" if c < 7 else "border:.6mm solid #d8a25e")}"></div>' for c in range(8))
    for who in ("N01", "C011", "S037"))
HEADS = '<div></div>' + "".join(f'<div class="cap" style="text-align:center">{c}</div>' for c in range(1, 9))
V[8] = ("Twenty-four", "#121311", f"""
<div class="a h" style="left:16mm;top:16mm;font-size:44mm;letter-spacing:-.05em;line-height:.82">21<span style="color:rgb(244 241 236 / .28)">/24</span></div>
<div class="a small" style="left:17mm;top:58mm;font-size:12.5pt;max-width:120mm">Adobe's eight changes, on three students.<br>Twenty-one re-plan. Three are refused, with the rule named.</div>
<div class="a" style="left:16mm;right:16mm;top:92mm;display:grid;grid-template-columns:14mm repeat(8,1fr);grid-template-rows:6mm repeat(3,36mm);gap:3mm">{HEADS}{TILES}</div>
<div class="a small" style="left:34mm;top:222mm">Cases 1 to 7 re-plan from the student's own data. Case 8, an edit that cannot be met, is refused.</div>
<img class="a" src="%MASCOT%" style="left:16mm;bottom:15mm;width:20mm" alt="">
<div class="a h" style="left:40mm;bottom:17mm;font-size:12mm">Plux</div>
<div class="a small" style="right:16mm;bottom:17mm;text-align:right">Team 5709 · End-term report<br>Inter IIT Tech Meet 15.0 · Adobe</div>
""")

BR = {
    "%BRUSH4%": brush(180, 140, sky("bg_prod", f'<image href="{IMG["mascot"]}" x="{180*4*0.33}" y="{140*4*0.36}" width="{180*4*0.34}" height="{180*4*0.34}"/>'), 3),
    "%BRUSH5%": brush(200, 190, sky("bg_build", f'<image href="{IMG["sk_pitching"]}" x="{200*4*0.46}" y="{190*4*0.18}" width="{200*4*0.5}" height="{200*4*0.5}"/>'), 11, rough=20),
    "%BRUSH6A%": brush(84, 104, sky("bg_code", f'<image href="{IMG["sk_getting_users"]}" x="40" y="90" width="300" height="300"/>'), 21),
    "%BRUSH6B%": brush(84, 104, sky("bg_design", f'<image href="{IMG["sk_graphs"]}" x="30" y="80" width="300" height="300"/>'), 22),
    "%BRUSH6C%": brush(84, 104, sky("bg_quant", f'<image href="{IMG["sk_pitching"]}" x="40" y="70" width="290" height="290"/>'), 23),
    "%MASCOT%": IMG["mascot"], "%LOGO_INK%": IMG["logo_ink"], "%CH_GRAPHS%": IMG["ch_graphs"],
}

BOOT = """<script>%PASS_JS%</script><script>
(async function(){
  const P = window.PluxPass, face = %FACE%, back = %BACK%;
  await document.fonts.load('700 64px Allo'); await P.fontsReady();
  const f = P.front(face, '#d8a25e'), b = P.back(back), s = P.strap();
  document.querySelectorAll('.pass-front').forEach(i => i.src = f);
  document.querySelectorAll('.pass-back').forEach(i => i.src = b);
  document.querySelectorAll('.strap').forEach(d => {
    d.style.background = `url(${s}) center/auto 100% repeat-x`; d.style.transform = 'rotate(90deg)';
    d.style.width = '70mm'; d.style.height = '18mm'; d.style.left = '70mm'; d.style.top = '22mm'; });
  document.body.dataset.ready = '1';
})();
</script>"""

def fill(s):
    for k, v in BR.items():
        s = s.replace(k, v)
    return s

css = CSS.replace("%FONT%", FONT)
boot = BOOT.replace("%PASS_JS%", PASS_JS).replace("%FACE%", json.dumps(PASS_FACE)).replace("%BACK%", json.dumps(PASS_BACK))

def cover(n):
    name, ground, body = V[n]
    return f'<section class="cover" style="background:{ground}" aria-label="{name}">{fill(body)}</section>'

for n in V:
    (out / f"cover-{n}.html").write_text(f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Plux cover {n}</title><style>{css}</style></head>
<body>{cover(n)}{boot}</body></html>""")

cards = "".join(f'<figure><div class="fit">{cover(n)}</div><figcaption><b>{n}</b> {V[n][0]}</figcaption></figure>' for n in V)
(out / "index.html").write_text(f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Plux covers</title><style>{css}
body{{padding:24px 16px 60px;font-family:Allo,system-ui;color:#f4f1ec}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:28px 20px;max-width:1500px;margin:0 auto}}
figure .fit{{width:100%;aspect-ratio:210/297;overflow:hidden;border-radius:4px;container-type:inline-size}}
figure .fit .cover{{zoom:calc(100cqw / 210mm)}}
@supports not (zoom:calc(1px / 1px)){{figure .fit .cover{{zoom:.42}}}}
figcaption{{margin-top:8px;font-size:14px;color:rgb(244 241 236 / .62)}} figcaption b{{color:#f4f1ec;margin-right:6px}}
h1{{font-weight:560;font-size:22px;max-width:1500px;margin:0 auto 18px}}
</style></head><body><h1>Covers, round 2</h1><div class="grid">{cards}</div>{boot}</body></html>""")
print("wrote", len(V), "covers to", out)
