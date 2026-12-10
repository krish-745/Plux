"""Design samples: Then → Now → Next as three materials from the product itself.

Then = chalk on slate (the board's Virgil hand). Now = the Night desk (paper you act on, card stock for context,
amber for the one thing that is now). Next = Develop (what isn't true yet is still dither: ASCII toner in Allo).
Writes deck/samples.html. Run: python3 build/samples.py
"""
import re
from pathlib import Path

D = Path(__file__).resolve().parent.parent
ICONS = D / 'assets/icons'


def icon(name, size=28, sw=2.5, cls=''):
    s = (ICONS / f'{name}.svg').read_text()
    s = re.sub(r'width="24" height="24"', f'width="{size}" height="{size}" class="ic {cls}"', s, 1)
    return s.replace('stroke-width="2.5"', f'stroke-width="{sw}"')


MASCOT_SVG = (D / 'assets/brand/mascot.svg').read_text()
import base64
MASCOT_URI = 'data:image/png;base64,' + base64.b64encode((D / 'assets/ascii/mascot_src.png').read_bytes()).decode()


def chalk_mascot(h):
    s = re.sub(r'<title>.*?</title>', '', MASCOT_SVG)
    s = re.sub(r'fill="#[0-9a-f]{6}"', 'fill="none"', s)
    s = s.replace('<svg ', f'<svg class="chalk-mascot" style="height:{h}px;width:{h}px" ', 1)
    return s


TRACKS = [('Problem', 'quotes'), ('Data', 'database'), ('Personalisation', 'user'), ('Adaptation', 'cycle'), ('Mastery', 'flag'),
          ('Experience', 'sunrise'), ('Engineering', 'servers'), ('Product', 'pack'), ('Appendix', 'book')]


def topnav(active):
    li = ''
    for name, ic in TRACKS:
        on = name == active
        li += (f'<li><span class="tn{" on" if on else ""}">{icon(ic, 22)}'
               f'{f"<b>{name}</b>" if on else ""}</span></li>')
    return f'<nav class="topnav"><ul>{li}</ul></nav>'


slides = []
BODIES = {}


def slide(body, era, title=None, nav=None, sub=None, cls='', pg=None):
    if title: BODIES[title] = body
    head = ''
    if title:
        head = f'<header class="head"><h1>{title}</h1>{f"<p class=sub>{sub}</p>" if sub else ""}</header>'
    n = pg or str(len(slides) + 1)
    foot = f'<footer class="foot"><span class="mark">{{<b>plux</b>}}</span><span>{n}</span></footer>'
    slides.append(f'<section class="slide era-{era} {cls}">{topnav(nav) if nav else ""}{head}<div class="body">{body}</div>{foot}</section>')


# ── 0 · the system, on one page ────────────────────────────────────────────
slide('''<div class="sys">
  <div class="sys-col era-then"><div class="era-tag">Then</div><div class="sys-name">Chalk</div>
    <div class="sys-rule">The old way, drawn by hand on slate. Struck out when it fails. Virgil, the board's own hand.</div>
    <div class="sys-demo"><span class="hand big-hand">plan v1</span><span class="hand strike-chalk">dropped</span></div></div>
  <div class="sys-col era-now"><div class="era-tag">Now</div><div class="sys-name">Paper on the desk</div>
    <div class="sys-rule">What Plux does today. Paper for the one thing you act on, card stock for context, amber for now.</div>
    <div class="sys-demo"><div class="paper-card" style="padding:28px 34px;transform:rotate(-1.2deg)"><div class="pc-lab">Proven</div><div class="pc-num" style="font-size:96px">3.3%</div></div><div class="stock" style="padding:22px 26px"><div class="lab">Context</div><div style="font-size:34px;font-weight:700">card stock</div></div></div></div>
  <div class="sys-col era-next"><div class="era-tag">Next</div><div class="sys-name">Develop</div>
    <div class="sys-rule">What isn't true yet is still dither. It develops into ink when it ships. The product's own ASCII toner.</div>
    <div class="sys-demo"><canvas class="ascii-text" data-text="soon" data-h="210"></canvas></div></div>
</div>''', 'sys', cls='bleed', pg='Key')

# ── THEN ───────────────────────────────────────────────────────────────────
slide(f'''<div class="opener-then">{chalk_mascot(520)}<div><div class="hand op-word">Then</div>
  <div class="hand op-line">How students plan today.</div></div></div>''', 'then', cls='bleed')

boxes = ''
for i in range(30):
    x, y = 30 + (i % 10) * 92, 30 + (i // 10) * 112
    if i >= 27:      # no plan at all
        boxes += f'<rect class="ck-dash" x="{x}" y="{y}" width="64" height="78" rx="6"/>'
        continue
    boxes += (f'<rect class="ck" x="{x}" y="{y}" width="64" height="78" rx="6"/>'
              f'<path class="ck-thin" d="M{x+12} {y+22}h40M{x+12} {y+38}h32M{x+12} {y+54}h36"/>')
    if i < 21:       # dropped
        boxes += f'<path class="ck-x" d="M{x-6} {y-4}L{x+70} {y+84}M{x+70} {y-2}L{x-4} {y+82}"/>'
slide(f'''<div class="row grow" style="gap:90px;align-items:center">
  <div class="col" style="gap:26px">
    <svg class="chalk" viewBox="0 0 960 360" width="960">{boxes}</svg>
    <div class="row" style="gap:64px;margin-top:10px">
      <div><div class="hand n-hand">27</div><div class="hand cap-hand">of 30 made a plan</div></div>
      <div><div class="hand n-hand amber-chalk">21</div><div class="hand cap-hand">dropped it</div></div>
    </div></div>
  <div class="col" style="flex:1;gap:22px">
    <div class="hand quote-hand">“I’m hoping<br>for the best.”</div>
    <div class="cap-chalk">Third-year student, on placement prep</div></div>
</div>''', 'then', title='Two in three students dropped a study plan.')

# ── NOW ────────────────────────────────────────────────────────────────────
slide(f'''<div class="opener-now"><div class="app-tile"><img src="assets/brand/mascot.svg" alt=""></div>
  <div><div class="op-word now-word">Now</div><div class="op-line now-line">One plan, updated at four speeds.</div></div></div>''', 'now', cls='bleed')


RINGS = [('answer', 'Every answer', 95, 'var(--amber)', '70%', 'chance of success the next question aims for'),
         ('proof', 'Every proof', 165, 'var(--pis)', '3.3%', 'of badges didn’t hold up'),
         ('week', 'Every week', 235, 'var(--paper)', '29 → 21', 'sessions a week when free hours halved'),
         ('sem', 'Every semester', 305, 'rgb(244 241 236 / .5)', '169/169', 'plans pass every institute rule')]
import math
CX, CY = 848, 360
# where each leader leaves its ring (degrees) and where its callout sits (x, y, side)
POS = {'answer': (0, 1250, 300, 'r'), 'proof': (-42, 1200, 40, 'r'), 'week': (205, 70, 130, 'l'), 'sem': (152, 70, 470, 'l')}
svg = [f'<svg class="rings" viewBox="0 0 1696 720" width="1696" height="720">']
for k, name, r, col, *_ in RINGS[::-1]:
    svg.append(f'<circle cx="{CX}" cy="{CY}" r="{r}" style="stroke:{col}"/>')
calls = ''
for k, name, r, col, num, cap in RINGS:
    a, x, y, side = POS[k]
    px, py = CX + r * math.cos(math.radians(a)), CY + r * math.sin(math.radians(a))
    ex = x if side == 'r' else x + 400
    ey = y + 95
    svg.append(f'<path class="leader" d="M{px:.0f} {py:.0f} L{ex} {ey}" style="stroke:{col}"/><circle class="knot" cx="{px:.0f}" cy="{py:.0f}" r="9" style="fill:{col}"/>')
    calls += f'<div class="stock call" style="left:{x}px;top:{y}px"><div class="call-k"><i style="background:{col}"></i>{name}</div><div class="call-n">{num}</div><div class="call-c">{cap}</div></div>'
svg.append('</svg>')
slide(f'''<div class="loopstage">{''.join(svg)}<div class="core"><img src="assets/brand/mascot.svg" alt=""></div>{calls}</div>''',
      'now', title='Plux updates one plan at four speeds, from every answer to every semester.', nav='Adaptation')

rows = [('check', '99.5%', 'Blind solvers agree with the key', 'They never saw it'),
        ('book', '96.9%', 'Past-paper keys verified', 'Against the official answers'),
        ('card-pair', '99.6%', 'Have no exact duplicate', 'Across 17,147 questions'),
        ('user', '6,166', 'Keys read by a person', '174 wrong keys caught')]
rl = ''.join(f'''<div class="bare-row">{icon(i, 40, 2.2, 'soft-ic')}<div class="br-num">{n}</div>
  <div class="br-txt"><div class="br-cap">{c}</div><div class="br-sub">{s}</div></div></div>''' for i, n, c, s in rows)
slide(f'''<div class="row grow" style="gap:110px;align-items:center">
  <div class="paper-card dq-card"><div class="pc-lab">Answer keys that pass an independent check</div>
    <div class="pc-num">99%</div><div class="pc-foot">16,973 of 17,147 questions</div>
    <div class="stamp">{icon('check', 54, 3)}<span>checked</span></div></div>
  <div class="bare-list">{rl}</div>
</div>''', 'now', title='99% of answer keys pass an independent check.', nav='Data')

on_rows = [('Review schedule', 'Fixed ladder', '0.645', 'Memory model', '0.551', 'Won in our own simulator, came last on real data.'),
           ('Next-question picker', 'Old opener', '0.440', 'Ability model', '0.429', 'Its hand-over fired on 14 of 299,566 answers.'),
           ('New-question difficulty', 'Nightly reset', '0.475', 'Whole-bank anchor', '0.440', 'The reset erased what each new question had learned.')]
orow = ''.join(f'''<div class="on-row"><div class="on-what">{w}</div>
  <div class="slate-strip"><div class="hand on-oldname">{a}</div><div class="hand on-old">{av}</div></div>
  <div class="on-arr">{icon('arrow', 44, 2.5)}</div>
  <div class="paper-card on-new"><div class="pc-lab">{b}</div><div class="on-newv">{bv}</div></div>
  <div class="on-why">{why}</div></div>''' for w, a, av, b, bv, why in on_rows)
slide(f'''<div class="col grow" style="gap:26px;justify-content:center">
  <div class="lab" style="font-size:22px">Prediction error on real student answers · lower is better</div>{orow}</div>''',
      'now', title='We replaced our own first ideas after testing them on real students.', nav='Mastery')

dots = ''.join(f'<i style="--d:{i}"></i>' for i in range(88))
stack = ''.join(f'<div class="lt-row">{icon(ic, 24)}<span>{t}</span></div>' for ic, t in [
    ('spark', 'Agent'), ('route', 'Solver + verifier'), ('cycle', 'Learning engine'), ('database', 'Postgres, the only store')])
plan = ''.join(f'<i class="b{c}"></i>' for c in '12312231')
slide(f'''<div class="bento2">
  <div class="stock b-laptop"><div class="b-head">{icon('servers', 30)}<span>One laptop</span></div>
    <div class="laptop"><div class="lt-screen">{stack}</div><div class="lt-base"></div></div>
    <div class="b-big">0 <small>GPUs</small></div><div class="b-cap">One docker compose up runs all of it.</div></div>
  <div class="paper-card b-cost"><div class="row" style="justify-content:space-between;align-items:flex-start">
      <div><div class="pc-lab">Cost per real agent turn</div><div class="pc-num" style="font-size:200px">$0.0052</div></div>
      <div class="half-cent"><span>½¢</span></div></div>
    <div class="turns">{dots}</div><div class="pc-foot">88 real turns. $0.46 in total.</div></div>
  <div class="stock b-same"><div class="b-head">{icon('lock', 30)}<span>Same plan every time</span></div>
    <div class="runs"><div class="run"><span>Run 1</span><div class="strip">{plan}</div></div><div class="run"><span>Run 2</span><div class="strip">{plan}</div></div></div>
    <div class="b-cap">Byte for byte, on every re-run.</div></div>
  <div class="stock b-fast"><div class="b-head">{icon('clock', 30)}<span>Fast on a laptop</span></div>
    <div class="b-big">3.7<small>s</small></div>
    <div class="lat"><div class="lat-bar"><i style="left:{3.7/8*100:.1f}%"><b>avg</b></i><i class="p95" style="left:{7.1/8*100:.1f}%"><b>p95 7.1 s</b></i></div></div>
    <div class="b-cap">An average real turn.</div></div>
</div>''', 'now', title='Plux runs on one laptop, costs half a cent a turn, and gives the same plan every time.', nav='Engineering')

def st(n, name, mark=''):
    return f'<figure class="cs cs-{n}"><div class="cs-name">{name}</div><img src="assets/cards/states/{n}.png" alt="">{mark}</figure>'
def arr(txt, cls=''):
    return f'<div class="cs-arr {cls}"><span>{txt}</span><svg viewBox="0 0 120 20"><path d="M2 10H112M102 3L114 10L102 17"/></svg></div>'
slide(f'''<div class="ladder">
  <div class="ld-row">{st('new', 'Not started')}{arr('first answer<br>that counts')}{st('practising', 'In progress')}{arr('80% sure, two passes,<br>last answer right')}{st('proven', 'Proven')}{arr('a hard question<br>and a timed set')}{st('advanced', 'Advanced')}</div>
  <div class="ld-low"><div class="ld-claim">{st('claimed', 'You said so')}<p>A claim only sets the starting guess. It counts for nothing.</p></div>
    <div class="ld-shaky">{st('shaky', 'Shaky')}<p>When a review falls due, Proven turns Shaky. Pass it and it’s Proven again; miss it and the proof starts over.</p></div></div>
</div>''', 'now', title='A skill card stays chalk until the student proves the skill, then it turns to colour.', nav='Mastery')

# ── NEXT ───────────────────────────────────────────────────────────────────
slide(f'''<div class="opener-next"><canvas class="ascii-img" data-src="{MASCOT_URI}" data-cols="92"></canvas>
  <div><canvas class="ascii-text" data-text="Next" data-h="300"></canvas><div class="op-line next-line">What still slips, and where this goes.</div></div></div>''', 'next', cls='bleed')

nx = [('sprout', 'Cold start', 'Day one is a guess.', '0.539', 'picker log loss before any answer, vs 0.540 for chance', 'A short placement check before the first plan.'),
      ('cycle', 'Forgetting', 'Some students barely forget.', '0.551', 'memory model vs 0.544 for a flat guess', 'The nightly guard refuses weights that switch forgetting off.'),
      ('scan', 'Transcripts', 'Blurry photos break reading.', '27.5%', 'fields read right on a heavily blurred photo', 'Ask for a re-take instead of guessing.')]
cols = ''.join(f'''<div class="nx-col"><canvas class="ascii-icon" data-icon="{ic}"></canvas>
  <div class="lab">{k}</div><div class="nx-t">{t}</div><div class="nx-n">{n}</div><div class="nx-c">{c}</div>
  <div class="nx-fix"><span>Fix</span>{fx}</div></div>''' for ic, k, t, n, c, fx in nx)
slide(f'<div class="row grow nx">{cols}</div>', 'next', title='Three things Plux still gets wrong, and what we do about each.')

if __name__ == '__main__':
    ICON_SRC = {n: (ICONS / f'{n}.svg').read_text() for n in ['sprout', 'cycle', 'scan']}
    import json
    html = (D / 'build/samples_template.html').read_text()
    html = html.replace('__SLIDES__', '\n'.join(slides)).replace('__ICONS__', json.dumps(ICON_SRC))
    (D / 'samples.html').write_text(html)
    print(f'samples.html: {len(slides)} slides')
