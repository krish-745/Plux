"""Build the end-term report cover: five A4 variations, one switcher page.

    python3 report/cover/build.py

Writes report/cover/cover-1.html … cover-5.html (one page each, for PDF export: open in Chrome,
print to PDF, A4, no margins, background graphics on) and report/cover/cover-variants.html (all five
with a switcher; the published artifact). Fonts are Allo (report-src/fonts), embedded as data URIs.
The mascot is docs/brand/svg/06_mascot.svg from v2-final-demo; the sky is the app's own shader (src/sky.js).
"""
import base64, pathlib, re

here = pathlib.Path(__file__).resolve().parent
fonts = here.parent.parent / "report-src" / "fonts"

FACES = {"AlloDisplay": "Allo-Display-28-720-60", "AlloLabel": "Allo-Label-14-640-60",
         "AlloText": "Allo-Text-14-420-40", "AlloNote": "Allo-Note-12-360-40", "AlloWord": "Allo-Wordmark-14-760-75"}
font_css = "\n".join(
    "@font-face{font-family:%s;src:url(data:font/ttf;base64,%s) format('truetype');font-display:block}"
    % (fam, base64.b64encode((fonts / f"{fn}.ttf").read_bytes()).decode()) for fam, fn in FACES.items())

svg = (here / "src" / "mascot.svg").read_text()
svg = re.sub(r'<svg [^>]*>', '<svg class="mascot-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640" role="img" aria-label="Plux">', svg, 1)
svg = svg.replace("<title>Plux mascot</title>", "<title>Plux</title>")
# The face is a hole in the head; fill it with the face ink so the sky never shows through it.
svg = svg.replace("<defs></defs>", '<defs></defs><rect x="142" y="226" width="336" height="236" rx="96" fill="var(--face)"/>', 1)
sky_js = (here / "src" / "sky.js").read_text()

CSS = r"""
/* Layout: one A4 page (210:297), every size in cqw so it scales on screen and prints at 210 mm. */
:root{
  --ground:#0b1220; --ink:#f4f1ec; --ink-2:rgb(244 241 236 / .62); --ink-3:rgb(244 241 236 / .38);
  --sky:#a9cdf7; --sky-2:#2f66b8; --stock:#2a2826; --stock-up:#33302d; --marigold:#c9742a; --lav:#c8b3d3;
  --pis:#bed599; --face:#10141f; --cream:#f6f0e4;
  --display:AlloDisplay,ui-sans-serif,system-ui,sans-serif; --label:AlloLabel,ui-sans-serif,system-ui,sans-serif;
  --text:AlloText,ui-sans-serif,system-ui,sans-serif; --note:AlloNote,ui-sans-serif,system-ui,sans-serif;
  --word:AlloWord,AlloDisplay,ui-sans-serif,sans-serif;
  color-scheme:dark;
}
.cover{position:relative;container-type:inline-size;aspect-ratio:210/297;width:100%;overflow:hidden;
  background:var(--ground);color:var(--ink);font-family:var(--text);isolation:isolate}
.cover *{box-sizing:border-box}
.cover canvas.sky{position:absolute;inset:0;width:100%;height:100%;display:block;z-index:-2}
.cover canvas.sky.nogl{background:radial-gradient(120% 70% at 50% 110%,#2f66b8,#14305f 45%,#0a1020 80%)}
.abs{position:absolute}
.mascot{position:absolute;aspect-ratio:1}
.mascot-svg{width:100%;height:100%;display:block;overflow:visible}
.word{font-family:var(--word);letter-spacing:-.01em;line-height:1}
.meta{font-family:var(--note);font-size:2.05cqw;letter-spacing:.06em;color:var(--ink-2);line-height:1.35}
.meta b{font-family:var(--label);font-weight:normal;color:var(--ink)}
.sep{display:inline-block;width:.5cqw;height:.5cqw;border-radius:50%;background:var(--ink-3);margin:0 1.6cqw;vertical-align:middle}

/* 1  Calm: the app's sky low on the page, the mascot lit from below, the name under it. */
.v1 .mascot{left:31cqw;top:33cqw;width:38cqw;filter:drop-shadow(0 2.4cqw 4cqw rgb(0 0 0 / .45))}
.v1 .under{left:14cqw;top:58cqw;width:72cqw;height:22cqw;border-radius:50%;
  background:radial-gradient(closest-side,rgb(169 205 247 / .34),rgb(47 102 184 / .12) 60%,transparent);filter:blur(2cqw)}
.v1 .name{left:0;right:0;top:78cqw;text-align:center;font-family:var(--display);font-size:17cqw;line-height:1;letter-spacing:-.02em}
.v1 .tag{left:18cqw;right:18cqw;top:99cqw;text-align:center;font-family:var(--text);font-size:3.1cqw;line-height:1.35;color:var(--ink-2);text-wrap:balance}
.v1 .top{left:8cqw;top:8cqw}
.v1 .bottom{left:8cqw;right:8cqw;bottom:7cqw;display:flex;justify-content:space-between;align-items:flex-end}
.v1 .team{font-family:var(--display);font-size:5.4cqw;color:var(--ink);letter-spacing:.01em}

/* 2  Listening: the voice glow as a wide blur ring on the dot-grid ground, the mascot inside it. */
.v2{--ground:#0d1316;background:radial-gradient(90% 60% at 50% 46%,#13202a,var(--ground) 70%)}
.v2 .dots{inset:0;z-index:-2;background-image:radial-gradient(rgb(244 241 236 / .13) .22cqw,transparent .26cqw);
  background-size:2.6cqw 2.6cqw;-webkit-mask-image:radial-gradient(70% 55% at 50% 46%,#000 20%,transparent 85%);mask-image:radial-gradient(70% 55% at 50% 46%,#000 20%,transparent 85%)}
.v2 .ring{left:9cqw;top:22cqw;width:82cqw;aspect-ratio:1;border-radius:50%;
  background:conic-gradient(from 210deg,#a9cdf7,#bed599,#2f66b8,#c8b3d3,#a9cdf7);filter:blur(5.5cqw);opacity:.55}
.v2 .ring2{left:17cqw;top:30cqw;width:66cqw;aspect-ratio:1;border-radius:50%;
  background:radial-gradient(closest-side,#0d1316 62%,rgb(13 19 22 / .0) 100%)}
.v2 .disc{left:23cqw;top:36cqw;width:54cqw;aspect-ratio:1;border-radius:50%;
  background:radial-gradient(70% 70% at 50% 30%,#1a2a35,#0b1114 75%);
  box-shadow:inset 0 .5cqw 0 rgb(255 255 255 / .09),inset 0 -5cqw 6cqw -4cqw rgb(169 205 247 / .28),0 3cqw 7cqw -2cqw rgb(0 0 0 / .7)}
.v2 .mascot{left:33cqw;top:44cqw;width:34cqw}
.v2 .brand{left:8cqw;top:8cqw;font-size:6.2cqw}
.v2 .brand i{font-style:normal;color:var(--sky)}
.v2 .wave{left:35cqw;right:35cqw;top:96cqw;display:flex;justify-content:center;align-items:center;gap:.9cqw;height:7cqw}
.v2 .wave span{width:.7cqw;border-radius:.4cqw;background:linear-gradient(var(--sky),var(--pis))}
.v2 .say{left:0;right:0;top:106cqw;text-align:center;font-family:var(--label);font-size:4.6cqw}
.v2 .say small{display:block;font-family:var(--note);font-size:2.4cqw;color:var(--ink-2);margin-top:1cqw;letter-spacing:.04em}
.v2 .num{right:7cqw;bottom:5.5cqw;font-family:var(--display);font-size:21cqw;line-height:.8;letter-spacing:-.03em;
  color:transparent;-webkit-text-stroke:.28cqw rgb(244 241 236 / .55)}
.v2 .foot{left:8cqw;bottom:7cqw;max-width:40cqw}
.v2 .foot .sep{display:none}
.v2 .foot b,.v2 .foot span.l{display:block}

/* 3  The pass: the card the student gets at onboarding, issued to the team, hanging over the sky. */
.v3 .strap{left:46.5cqw;top:-2cqw;width:7cqw;height:33cqw;background:linear-gradient(90deg,#15171c,#23262d 50%,#15171c);
  display:flex;flex-direction:column;align-items:center;justify-content:space-around;padding:2cqw 0;transform:rotate(-4deg);transform-origin:top center}
.v3 .strap span{writing-mode:vertical-rl;font-family:var(--word);font-size:2.6cqw;color:rgb(244 241 236 / .55)}
.v3 .clip{left:45cqw;top:28cqw;width:10cqw;height:5cqw;border-radius:1cqw;background:linear-gradient(#cfd3da,#7d838d);transform:rotate(-4deg);
  box-shadow:0 .6cqw 1.2cqw rgb(0 0 0 / .5)}
.v3 .card{left:17cqw;top:31cqw;width:66cqw;border-radius:3.4cqw;transform:rotate(-4deg);transform-origin:50% 0;
  background:linear-gradient(180deg,#34302c,#2a2826 40%,#1f1d1b);
  box-shadow:inset 0 .3cqw 0 rgb(255 255 255 / .12),0 0 0 .15cqw rgb(0 0 0 / .5),0 4cqw 8cqw -3cqw rgb(0 0 0 / .8),inset 0 -6cqw 7cqw -6cqw rgb(201 116 42 / .45);
  padding:6cqw 6cqw 5cqw;display:flex;flex-direction:column}
.v3 .hole{position:absolute;left:28cqw;top:2.6cqw;width:10cqw;height:1.8cqw;border-radius:1cqw;background:#121110;box-shadow:inset 0 .3cqw .5cqw rgb(0 0 0 / .8)}
.v3 .row{display:flex;justify-content:space-between;align-items:baseline}
.v3 .row .word{font-size:4.4cqw}
.v3 .avatar{width:26cqw;aspect-ratio:1;border-radius:50%;margin:6cqw auto 0;position:relative;
  background:radial-gradient(70% 70% at 50% 35%,#1d2a3c,#0c121c 80%);box-shadow:inset 0 .4cqw 0 rgb(255 255 255 / .1),0 0 0 .5cqw rgb(244 241 236 / .06)}
.v3 .avatar .mascot{left:3.5cqw;top:3cqw;width:19cqw}
.v3 .id{text-align:center;font-family:var(--display);font-size:14cqw;line-height:1;margin-top:4cqw;letter-spacing:-.01em}
.v3 .chips{display:flex;justify-content:center;gap:1.6cqw;margin-top:2.4cqw}
.v3 .chip{font-family:var(--label);font-size:2.2cqw;padding:.9cqw 2.2cqw;border-radius:1cqw;background:#1b1a18;color:var(--ink-2);
  box-shadow:inset 0 .25cqw .4cqw rgb(0 0 0 / .5),0 .15cqw 0 rgb(255 255 255 / .05)}
.v3 .quote{margin-top:6cqw;font-family:var(--label);font-size:3.6cqw;line-height:1.25;color:var(--ink)}
.v3 .quote q{quotes:"\201C" "\201D"}
.v3 .quote q::before{color:var(--marigold);font-size:6cqw;vertical-align:-1.2cqw;margin-right:.6cqw}
.v3 .quote q::after{content:""}
.v3 .cfoot{margin-top:4cqw;padding-top:3cqw;border-top:.15cqw solid rgb(244 241 236 / .1);display:flex;justify-content:space-between}
.v3 .cfoot .meta{font-size:1.9cqw}
.v3 .proof{display:flex;gap:.7cqw;margin-top:1cqw}
.v3 .proof i{width:2.2cqw;height:2.2cqw;border-radius:50%;border:.25cqw solid rgb(201 116 42 / .8)}
.v3 .proof i.on{background:var(--marigold)}
.v3 .below{left:8cqw;right:8cqw;bottom:5cqw;display:flex;justify-content:space-between;align-items:flex-end}

/* 4  The trail: Adobe's six-step journey as the week's tiles, climbing to the mascot. */
.v4 .name{left:8cqw;top:9cqw;font-family:var(--display);font-size:24cqw;line-height:.86;letter-spacing:-.03em}
.v4 .name small{display:block;font-family:var(--label);font-size:3.2cqw;letter-spacing:0;margin-top:2.5cqw;color:var(--ink-2);line-height:1.3;max-width:52cqw}
.v4 .mascot{right:7cqw;top:12cqw;width:30cqw;filter:drop-shadow(0 2cqw 3cqw rgb(0 0 0 / .5))}
.v4 svg.path{position:absolute;inset:0;width:100%;height:100%;z-index:-1}
.v4 .tile{position:absolute;width:23cqw;border-radius:1.6cqw;padding:1.8cqw 2cqw;font-family:var(--label);font-size:2.6cqw;line-height:1.15;
  color:#2b1505;background:linear-gradient(180deg,#f2a25a,#e07f2c 55%,#c9682a);
  box-shadow:inset 0 .3cqw 0 rgb(255 255 255 / .35),0 0 0 .15cqw rgb(0 0 0 / .35),0 1.6cqw 3cqw -1cqw rgb(0 0 0 / .6)}
.v4 .tile small{display:block;font-family:var(--note);font-size:1.9cqw;opacity:.8;margin-top:.5cqw}
.v4 .tile.lav{background:linear-gradient(180deg,#d9c8e2,#b89cc8);color:#241c2b}
.v4 .tile.gold{background:linear-gradient(180deg,#f3d58e,#d8a25e);color:#33290a}
.v4 .num{left:8cqw;bottom:7cqw;font-family:var(--display);font-size:9cqw;line-height:1}
.v4 .num small{display:block;font-family:var(--note);font-size:2.1cqw;color:var(--ink-2);letter-spacing:.05em;margin-top:1cqw}
.v4 .right{right:8cqw;bottom:7.6cqw;text-align:right}

/* 5  Editorial: the name too big for the page, the mascot over it, a warm glow, the type ramp as a rule. */
.v5{--ground:#0d0907}
.v5 .name{left:-4cqw;bottom:-11cqw;font-family:var(--display);font-size:66cqw;line-height:.8;letter-spacing:-.05em;color:var(--cream);z-index:0}
.v5 .mascot{left:12cqw;top:31cqw;width:70cqw;z-index:1;filter:drop-shadow(0 3cqw 5cqw rgb(0 0 0 / .55));transform:rotate(6deg)}
.v5 .mascot-svg path[fill="#f6f0e4"]{fill:#f9f3e6}
.v5 .ramp{left:0;right:0;top:25cqw;font-family:var(--label);font-size:2.6cqw;letter-spacing:.9cqw;white-space:nowrap;overflow:hidden;color:rgb(249 226 184 / .55)}
.v5 .head{left:8cqw;right:8cqw;top:8cqw;display:flex;justify-content:space-between;align-items:flex-start}
.v5 .head .meta{color:rgb(249 226 184 / .78)}
.v5 .kicker{font-family:var(--label);font-size:3.7cqw;line-height:1.2;max-width:56cqw;color:var(--ink)}
.v5 .vert{right:4.5cqw;top:40cqw;writing-mode:vertical-rl;font-family:var(--word);font-size:12cqw;line-height:1;color:var(--marigold);z-index:2;letter-spacing:.02em}
.v5 .vert small{font-family:var(--note);font-size:2.2cqw;color:rgb(249 226 184 / .7);letter-spacing:.2em;margin-top:2cqw}

@media print{
  @page{size:A4;margin:0}
  html,body{margin:0;padding:0;background:var(--ground)}
  .shell-ui{display:none!important}
  .stage{padding:0!important;display:block!important}
  .cover{width:210mm;height:297mm;aspect-ratio:auto;page-break-after:always}
}
@media (prefers-reduced-motion:reduce){.v2 .wave span{animation:none!important}}
"""

META = '<b>End-term report</b><span class="sep"></span>Inter IIT Tech Meet 15.0<span class="sep"></span>Adobe'
WAVE = "".join('<span style="height:%.1fcqw"></span>' % h for h in
               [1.2, 2.4, 3.8, 5.2, 6.4, 5.0, 6.8, 4.2, 5.8, 3.4, 2.2, 1.4])

V = {}
V[1] = ("Calm", "The app's sky low on the page, the mascot lit from below.",
 dict(th=0.40, low=0.9, crest=0.75), f"""
<div class="abs top meta">Personalised Learning Buddy for Students</div>
<div class="abs under"></div>
<div class="mascot">{svg}</div>
<div class="abs name">Plux</div>
<div class="abs tag">A learning buddy that plans, teaches and proves what a student can do.</div>
<div class="abs bottom"><div class="meta">{META}</div><div class="team">5709</div></div>""")

V[2] = ("Listening", "The voice glow as a wide blur ring on the dot grid.", None, f"""
<div class="abs dots"></div><div class="abs ring"></div><div class="abs ring2"></div><div class="abs disc"></div>
<div class="mascot">{svg}</div>
<div class="abs brand word">{{<i>plux</i>}}</div>
<div class="abs wave">{WAVE}</div>
<div class="abs say">I plan, teach and prove.<small>Plux, the learning buddy</small></div>
<div class="abs foot meta"><b>End-term report</b><span class="l">Inter IIT Tech Meet 15.0</span><span class="l">Adobe</span></div>
<div class="abs num">5709</div>""")

V[3] = ("The pass", "The onboarding pass, issued to the team, hanging over the sky.",
 dict(th=0.30, low=0.2, crest=0.8, t0=63), f"""
<div class="abs strap"><span>{{plux}}</span><span>{{plux}}</span><span>{{plux}}</span></div>
<div class="abs clip"></div>
<div class="abs card"><div class="hole"></div>
  <div class="row"><span class="word">{{plux}}</span><span class="meta">2026&ndash;27 &middot; odd sem</span></div>
  <div class="avatar"><div class="mascot">{svg}</div></div>
  <div class="id">5709</div>
  <div class="chips"><span class="chip">Team</span><span class="chip">End-term report</span></div>
  <div class="quote"><q>Plux, a buddy that proves what you know.</q></div>
  <div class="cfoot"><div><div class="meta">Heading for</div><div class="meta"><b>Inter IIT Tech Meet 15.0</b></div></div>
  <div style="text-align:right"><div class="meta">Proof-days</div><div class="proof"><i class="on"></i><i class="on"></i><i class="on"></i><i class="on"></i><i class="on"></i></div></div></div>
</div>
<div class="abs below"><div class="meta"></div><div class="meta">Personalised Learning Buddy for Students<span class="sep"></span><b>Adobe</b></div></div>""")

TILES = [("Assess", "a short placement", 9, 104, ""), ("Personalise", "a plan that is theirs", 33, 92, "lav"),
         ("Learn", "lessons from notes", 12, 79, ""), ("Practise", "checks at their level", 38, 67, "lav"),
         ("Adapt", "the week re-plans", 20, 55, ""), ("Prove", "fresh, unaided, timed", 50, 45, "gold")]
tiles = "".join(f'<div class="tile {c}" style="left:{x}cqw;top:{y}cqw">{t}<small>{s}</small></div>' for t, s, x, y, c in TILES)
V[4] = ("The trail", "Adobe's six-step journey as week tiles, climbing to the mascot.",
 dict(th=0.36, low=0.75, crest=0.7, t0=21), f"""
<svg class="path" viewBox="0 0 100 141.4" preserveAspectRatio="none" aria-hidden="true">
  <path d="M20 112 C 46 108, 48 100, 44 97 S 20 88, 23 84 S 50 75, 49 72 S 28 63, 31 60 S 62 56, 62 50 S 78 40, 78 30"
    fill="none" stroke="rgb(244 241 236 / .35)" stroke-width=".35" stroke-dasharray="1.2 1.4" stroke-linecap="round"/></svg>
<div class="abs name">Plux<small>A learning buddy that plans, teaches and proves what a student can do.</small></div>
<div class="mascot">{svg}</div>
{tiles}
<div class="abs num">5709<small>END-TERM REPORT</small></div>
<div class="abs right meta">Inter IIT Tech Meet 15.0<br><b>Adobe</b></div>""")

V[5] = ("Editorial", "The name too big for the page, the mascot over it, a warm glow.",
 dict(tones=['#0d0907', '#3a1d0c', '#b8622a', '#f6d7a4'], th=0.32, low=0.5, crest=0.85, t0=12, wind=0.3), f"""
<div class="abs head"><div class="kicker">A learning buddy that plans, teaches and proves.</div><div class="meta" style="text-align:right">{'<b>End-term report</b><br>Inter IIT Tech Meet 15.0<br>Adobe'}</div></div>
<div class="abs ramp">{' .·:-=+*#%#*+=-:·. ' * 8}</div>
<div class="mascot">{svg}</div>
<div class="abs name">Plux</div>
<div class="abs vert">5709<small>TEAM</small></div>""")


def page(n, sky):
    _, _, opts, body = V[n]
    canvas = '<canvas class="sky" aria-hidden="true"></canvas>' if opts is not None else ""
    import json
    data = f' data-sky=\'{json.dumps(opts)}\'' if opts is not None else ""
    return f'<section class="cover v{n}"{data} aria-label="Cover variation {n}">{canvas}{body}\n</section>'

BOOT = """<script>
(function(){
  function boot(){document.querySelectorAll('.cover[data-sky]').forEach(function(s){
    if(s.dataset.on)return;var c=s.querySelector('canvas.sky');if(!c||s.closest('[hidden]'))return;
    s.dataset.on='1';window.mountSky(c,JSON.parse(s.dataset.sky));});}
  window.bootSky=boot;
  if(document.fonts&&document.fonts.ready)document.fonts.ready.then(boot);else boot();
  setTimeout(boot,400);
  var w=document.querySelectorAll('.v2 .wave span');
  if(!matchMedia('(prefers-reduced-motion: reduce)').matches)w.forEach(function(s,i){
    s.animate([{transform:'scaleY(.55)'},{transform:'scaleY(1)'},{transform:'scaleY(.7)'}],{duration:1400+i*90,iterations:Infinity,direction:'alternate',easing:'ease-in-out'});});
})();
</script>"""

# Standalone pages: a full document per cover, sized to one A4 page.
for n in V:
    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Plux cover {n}</title>
<style>{font_css}{CSS}
html,body{{margin:0;background:#05070b}}
.stage{{min-height:100vh;display:grid;place-items:center;padding:24px}}
.stage .cover{{width:min(100%, calc((100vh - 48px) * 210 / 297))}}
</style></head><body><div class="stage">{page(n, True)}</div>
<script>{sky_js}</script>{BOOT}</body></html>
"""
    (here / f"cover-{n}.html").write_text(doc)

# The switcher page (published as an artifact: content only, the skeleton is added at publish).
buttons = "".join(
    f'<button type="button" id="pick-{n}" class="pick" data-n="{n}" aria-pressed="{str(n == 1).lower()}"><b>{n}</b> {V[n][0]}</button>'
    for n in V)
pages = "".join(f'<div class="slot" data-n="{n}"{"" if n == 1 else " hidden"}>{page(n, True)}</div>' for n in V)
notes = "".join(f'<p class="note" data-n="{n}"{"" if n == 1 else " hidden"}>{V[n][1]}</p>' for n in V)
variants = f"""<title>Plux cover</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>{font_css}{CSS}
body{{background:#05070b;color:#f4f1ec;font-family:var(--text)}}
.shell-ui{{display:flex;flex-wrap:wrap;gap:12px 20px;align-items:center;justify-content:space-between;
  padding-block:14px 10px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
.shell-ui h1{{font-family:var(--label);font-size:15px;font-weight:normal;margin:0;letter-spacing:.01em}}
.shell-ui h1 span{{color:rgb(244 241 236 / .55);font-family:var(--note)}}
.picks{{display:flex;flex-wrap:wrap;gap:6px}}
.pick{{font:13px var(--label);color:rgb(244 241 236 / .7);background:#1b1a18;border:0;border-radius:8px;padding:7px 11px;cursor:pointer;
  box-shadow:inset 0 1px 0 rgb(255 255 255 / .07),0 0 0 1px rgb(0 0 0 / .4)}}
.pick b{{font-weight:normal;color:rgb(244 241 236 / .45);margin-right:4px}}
.pick[aria-pressed="true"]{{background:#f4f1ec;color:#1a1612}}
.pick[aria-pressed="true"] b{{color:#8a8178}}
.pick:focus-visible{{outline:2px solid #d8a25e;outline-offset:2px}}
.note{{margin:0;font:13px var(--note);color:rgb(244 241 236 / .6);flex-basis:100%}}
.stage{{display:grid;place-items:center;padding-block:4px 24px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
.slot{{width:min(100%, calc((100vh - 130px) * 210 / 297));min-width:0}}
.slot .cover{{box-shadow:0 30px 80px -30px rgb(0 0 0 / .9),0 0 0 1px rgb(255 255 255 / .06)}}
</style>
<header class="shell-ui"><h1>Plux cover <span>&middot; five variations, A4</span></h1>
<div class="picks" role="group" aria-label="Variation">{buttons}</div>{notes}</header>
<main class="stage">{pages}</main>
<script>{sky_js}</script>{BOOT}
<script>
(function(){{
  var picks=document.querySelectorAll('.pick');
  function show(n){{
    document.querySelectorAll('.slot,.note').forEach(function(e){{e.hidden=e.dataset.n!==String(n);}});
    picks.forEach(function(b){{b.setAttribute('aria-pressed',String(b.dataset.n===String(n)));}});
    window.bootSky&&window.bootSky();
    try{{history.replaceState(null,'','#v'+n);}}catch(e){{}}
  }}
  picks.forEach(function(b){{b.addEventListener('click',function(){{show(b.dataset.n);}});}});
  addEventListener('keydown',function(e){{var k=parseInt(e.key,10);if(k>=1&&k<=5)show(k);}});
  var m=/^#v([1-5])$/.exec(location.hash);if(m)show(m[1]);
  addEventListener('hashchange',function(){{var m=/^#v([1-5])$/.exec(location.hash);if(m)show(m[1]);}});
}})();
</script>
"""
(here / "cover-variants.html").write_text(variants)
print("wrote", ", ".join(f"cover-{n}.html" for n in V), "and cover-variants.html")
