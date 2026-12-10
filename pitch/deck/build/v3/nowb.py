"""v3 Lane B (nowb): the product story on the Walnut desk. 6 (four speeds), 12 (proof gates), 13 (proof predicts),
the engineering bento. Every body is one stage (1696 x 750) drawn on the desk; colours come only from the v3 tokens
via assets/v3/nowb.css.

Motion (assets/v3/motion.js reads data-step / data-m / data-d; bespoke moves are CSS keyframes in nowb.css gated on
html.present … .m-shown). The final frame of every build is the static design, so print and PNG are unchanged.
  6   arrive: the key is set down, the answer ring writes itself round · → proof ring · → week ring · → semester ring
  12  arrive: Practising card set down · → a token of it walks through gate 1, the check lands · → gate 2 · → gate 3,
      a pause, the token walks into the Proven card, which is set down
  13-15  arrive: rules or steps rise one by one · → results rise
  20  arrive: tiles cascade; the 88 half-cents fill in as $0.46 counts up; runs 2 and 3 print, identical to run 1"""
import math, random, re
from pathlib import Path
import samples as SMP

D = Path(__file__).resolve().parents[2]
W, H = 1696, 750
T_LOOP = 'Plux updates one plan at four speeds.'
T_PROOF = 'A skill counts as proven only after a fresh, unaided check.'
T_PRED = 'Plux’s proof predicts a later test better than other rules.'
T_ENG = 'One laptop, half a rupee a turn, the same plan every time.'


def M(kind=None, step=None, d=None, **kw):
    """Motion attributes for one actor."""
    a = ''
    if step is not None: a += f' data-step="{step}"'
    if kind: a += f' data-m="{kind}"'
    if d is not None: a += f' data-d="{d}"'
    for k, v in kw.items(): a += f' data-{k}="{v}"'
    return a


def ic(name, x, y, size, cls=''):
    """A product icon placed inside an SVG stage."""
    s = SMP.icon(name, size, 2.2, cls)
    return s.replace('<svg ', f'<svg x="{x}" y="{y}" ', 1)


def mascot(x, y, size):
    """The product mascot, recoloured from tokens (body = ground ink on a paper key, cap tassel = accent)."""
    s = re.sub(r'<title>.*?</title>', '', (D / 'assets/brand/mascot.svg').read_text())
    s = s.replace('fill="#d8a25e"', 'class="m-a"').replace('fill="#f6f0e4"', 'class="m-b"')
    return re.sub(r'<svg [^>]*?viewBox', f'<svg x="{x}" y="{y}" width="{size}" height="{size}" class="nb-mascot" viewBox', s, 1)


def stage(svg, html='', cls=''):
    return (f'<div class="nb-st {cls}"><svg class="nb-svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet">'
            f'<defs><marker id="nb-tip" viewBox="0 0 12 12" refX="8" refY="6" markerWidth="12" markerHeight="12" '
            f'markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M2 2 L9 6 L2 10" class="nb-tip"/></marker></defs>'
            f'{svg}</svg>{html}</div>')


def lap(cx, cy, r):
    """A full circle as a path that starts at 12 o'clock and runs clockwise, so it draws the way the ticks sweep."""
    return f'M{cx} {cy - r} A{r} {r} 0 1 1 {cx - 0.01} {cy - r}'


# ── The product's real cards (Lane E captures). Swap the source here, nowhere else.
CARDS = 'assets/ui/cards/{skill}-{state}@2x.png'
_BOX = {}


def card(skill, state, cx, cy, w, attrs='', cls='nb-card'):
    """A real card as an SVG <image>, placed so its body (not its glow or the art that lifts out of the frame) is w wide
    and centred on (cx, cy). Body = 720 x 1006 px in the 2x capture; the PNG adds transparent padding around it."""
    from PIL import Image
    src = CARDS.format(skill=skill, state=state)
    if src not in _BOX:
        im = Image.open(D / src)
        x0, _, x1, y1 = im.split()[-1].point(lambda v: 255 if v > 200 else 0).getbbox()
        _BOX[src] = (im.width, im.height, x0, y1 - 1006 * (x1 - x0) / 720, x1 - x0)
    iw, ih, bx, by, bw = _BOX[src]
    k = w / bw
    bh = 1006 / 720 * w
    return (f'<image class="{cls}"{attrs} href="{src}" x="{cx - w / 2 - bx * k:.1f}" y="{cy - bh / 2 - by * k:.1f}" '
            f'width="{iw * k:.1f}" height="{ih * k:.1f}"/>')


# ── 6 · Four speeds. Concentric rings; how densely a ring is marked is how often it updates (one lap = a semester).
def loop():
    cx, cy = 848, 372
    R = dict(answer=118, proof=196, week=274, sem=352)

    def ticks(r, n, half, cls):
        o = ''
        for i in range(n):
            a = math.radians(-90 + i * 360 / n)
            o += (f'<line class="{cls}" x1="{cx + (r - half) * math.cos(a):.1f}" y1="{cy + (r - half) * math.sin(a):.1f}" '
                  f'x2="{cx + (r + half) * math.cos(a):.1f}" y2="{cy + (r + half) * math.sin(a):.1f}"/>')
        return o

    dots = ''.join(f'<circle class="lp-proof" cx="{cx + R["proof"] * math.cos(math.radians(-90 + i * 360 / 112)):.1f}" '
                   f'cy="{cy + R["proof"] * math.sin(math.radians(-90 + i * 360 / 112)):.1f}" r="3.4"/>' for i in range(112))
    # one beat per speed, inner to outer: (step, ring drawing, ring delay)
    rings = {
        'answer': (0, ticks(R['answer'], 200, 8, 'lp-ans'), 420),
        'proof': (1, dots, 0),
        'week': (2, f'<path class="lp-hair" d="{lap(cx, cy, R["week"])}"/>' + ticks(R['week'], 16, 12, 'lp-week'), 0),
        'sem': (3, f'<path class="lp-hair" d="{lap(cx, cy, R["sem"])}"/>', 0),
    }
    s = []
    for k in ('sem', 'week', 'proof', 'answer'):
        st, body, d = rings[k]
        s.append(f'<g class="lp-ring"{M("draw", st or None, d)}>{body}</g>')
    s.append(f'<circle class="lp-sem-k"{M("mark", 3, 820)} cx="{cx}" cy="{cy - R["sem"]}" r="10"/>')
    # the plan at the centre: the app key with the mascot, set down first
    s.append(f'<g{M("place", d=0)}><rect class="lp-key" x="{cx - 70}" y="{cy - 70}" width="140" height="140" rx="32"/>'
             f'{mascot(cx - 50, cy - 52, 100)}</g>')
    calls = [  # ring, side, leader y, ring class, name, pace, what it changes, the evidence
        ('answer', 'l', 300, 'c-ans', 'Every answer', '', 'Picks the next question.', '<b>7 in 10</b> target chance of a right answer'),
        ('proof', 'l', 500, 'c-proof', 'Every proof', '', 'Marks a skill proven, or lets it lapse.', '<b>9 in 10</b> right on questions they’d never seen'),
        ('week', 'r', 214, 'c-week', 'Every week', '', 'Re-splits the week’s free time.', '<b>40%</b> of normal study time is for the goal'),
        ('sem', 'r', 528, 'c-sem', 'Every semester', '', 'Picks courses within every rule.', '<b>100%</b> of 169 plans follow every rule'),
    ]
    html = ''
    for ring, side, ly, c, name, pace, what, ev in calls:
        st, _, d0 = rings[ring]
        st = st or None
        r = R[ring]
        dx = math.sqrt(r * r - (ly - cy) ** 2)
        kx = cx - dx if side == 'l' else cx + dx
        ex = 452 if side == 'l' else 1244
        s.append(f'<g{M("fade", st, d0 + 520)}><line class="lp-lead {c}" x1="{ex}" y1="{ly}" x2="{kx:.1f}" y2="{ly}"/>'
                 f'<circle class="lp-knot {c}" cx="{kx:.1f}" cy="{ly}" r="8"/></g>')
        pos = f'right:{W - 432}px' if side == 'l' else 'left:1264px'
        html += (f'<div class="lp-c {c} {side}"{M("rise", st, d0 + 580)} style="{pos};top:{ly - 20}px">'
                 f'<div class="lp-n"><b>{name}</b></div>'  # no pace labels: the data lead found them confusing
                 f'<div class="lp-w">{what}</div><div class="lp-e">{ev}</div></div>')
    return stage(''.join(s), html, 'nb-loop')


# ── 12 · The proof gate. Three gates tick left to right, then the card comes out proven.
def proof():
    y = 330
    s = []
    s.append(f'<line class="pg-walk" x1="300" y1="{y}" x2="1330" y2="{y}" marker-end="url(#nb-tip)"/>')
    gates = [
        (490, 'pen', 'A clean pass', 'Right, with no hints.'),
        (820, 'card-pair', 'Another clean pass', 'On another kind of question.'),
        (1150, 'spark', 'A fresh question', 'One it has never seen, alone.'),
    ]
    html = ''
    for k, (x, icon, head, sub) in enumerate(gates, 1):
        r, top, bot = 54, y - 96, y + 120
        s.append(f'<path class="pg-arch" d="M{x - r} {bot} V{top} A{r} {r} 0 0 1 {x + r} {top} V{bot}"/>')
        s.append(f'<line class="pg-sill" x1="{x - r - 18}" y1="{bot}" x2="{x + r + 18}" y2="{bot}"/>')
        s.append(ic(icon, x - 22, top - 30, 44, 'pg-ic'))
        s.append(f'<g class="pg-check"{M("mark", k, 560)}><circle class="pg-pass" cx="{x}" cy="{y}" r="17"/>'
                 f'<path class="pg-pass-t" d="M{x - 7} {y} l5 5 l10 -10"/></g>')
        html += f'<div class="pg-lab" style="left:{x - 155}px;top:{bot + 30}px"><b>{head}</b><span>{sub}</span></div>'
    # the card, before and after
    s.append(card('recursion', 'progress', 133, y, 246, M('place', d=0), 'pg-card'))
    s.append(card('recursion', 'proven', 1525, y, 330, M('place', 3, 1000), 'pg-card'))
    html += ('<div class="pg-state" style="left:10px;width:246px;top:518px">In progress</div>'
             f'<div class="pg-state on"{M("mark", 3, 1340)} style="left:1360px;width:330px;top:578px">Proven</div>')
    return stage(''.join(s), html, 'nb-proof')


# ── 13 to 15 · Mastery evidence: the rules, then how each test was run and what it found.
def rules():
    rows = [('Just finished the work', '', 'Only counts answers. Right or wrong does not matter.',
             'As many questions answered as the typical student on that topic.', False),
            ('The 70% rule', '', 'Works out the share of answers right on the first try.',
             '70% or more, after at least 3 answers.', False),
            ('Textbook method', 'Bayesian Knowledge Tracing', 'Keeps the chance that the skill is learned. A right answer raises it, a wrong one lowers it, allowing for lucky guesses and slips.',
             'That chance reaches 95%.', False),
            ('Our first version', 'a running score', 'One score, like a chess rating. A hard question answered right lifts it more. Retries, hints and very slow answers earn less.',
             'The score reaches 75%, then passes the two checks.', False),
            ('Plux proof', 'our model today', 'Estimates the student’s level from how hard each question was. Retries, hints and help earn less. Old answers fade.',
             '80% sure a typical question would be right 7 times in 10, then passes the two checks.', True)]
    h = '<div class="mr-row mr-th"><span>Rule</span><span>What it does with each answer</span><span>When it says “done”</span></div>'
    for i, (name, tag, how, done, us) in enumerate(rows):
        sub = f'<span>{tag}</span>' if tag else ''
        h += (f'<div class="mr-row{" us" if us else ""}"{M("rise", 1, 80 + i * 70)}><div class="mr-name"><b>{name}</b>{sub}</div>'
              f'<p>{how}</p><p>{done}</p></div>')
    h += ('<div class="mr-foot"><b>The two checks</b> (last two rules): first, 2 different questions right on the first try with no help. '
          'Then the next question, also right on the first try with no help.</div>')
    return stage('', f'<div class="mr">{h}</div>', 'nb-pred')


def steps(items):
    return '<div class="ms-steps">' + ''.join(
        f'<div class="ms-step"{M("rise", 1, 80 + i * 90)}><i>{i + 1}</i><b>{h}</b><p>{d}</p></div>'
        for i, (h, d) in enumerate(items)) + '</div>'


def test_pass():
    h = steps([('The data', 'CodeBench: 748 students learning Python. 3,491 cases of one student on one topic.'),
               ('The rule reads homework', 'Only that student’s homework on the topic, one answer at a time. It ends with a score.'),
               ('A later test', 'The student then sat a test on that topic. 70% or more is a pass.'),
               ('Compare pairs', 'Take one who passed and one who failed. Did the rule score the passer higher?')])
    h += '<div class="ms-q">Out of 100 such pairs, how many did each rule get in the right order?</div>'
    for i, (name, v, us) in enumerate([('Plux proof', 64, True), ('Our first version', 57, False),
                                       ('The 70% rule', 56, False), ('Textbook method', 55, False)]):
        h += (f'<div class="ms-bar{" us" if us else ""}"{M("rise", 2, 80 + i * 80)}><b>{name}</b>'
              f'<div class="ms-track"><u style="width:{v}%"></u><em></em></div><span>{v}</span></div>')
    h += ('<div class="ms-foot">White line at 50 = tossing a coin. Question difficulty and the textbook method’s settings are '
          'learned from other students, never the ones being scored.</div>')
    return stage('', f'<div class="ms">{h}</div>', 'nb-pred')


def test_done():
    h = steps([('Replay old records', 'Give each rule a student’s real answers, one at a time, in the order they happened.'),
               ('Wait for “done”', 'Note the first moment the rule says the student has learned the skill.'),
               ('Look ahead', 'Take the next 2 or 3 questions the student had not seen before.'),
               ('Was “done” wrong?', 'It was wrong if the student got fewer than half of them right on the first try.')])
    h += ('<div class="md-row md-th"><span>Dataset</span><span>Out of 100 “done”, wrong:<br>just finished the work</span>'
          '<span class="us">Out of 100 “done”, wrong:<br>Plux proof</span>'
          '<span>Skills marked “done”<br>finished work / Plux</span></div>')
    rows = [('Databases', 'DBE-KT22 · 1,261 students', '7', '3', '88% / 34%'),
            ('Algebra', 'KDD Cup 2010 · 342 students', '14', '5', '64% / 59%'),
            ('Programming', 'CodeBench · 748 students', '37', '23', '61% / 58%')]
    for i, (name, ds, old, us, cov) in enumerate(rows):
        h += (f'<div class="md-row"{M("rise", 2, 80 + i * 90)}><div class="md-name"><b>{name}</b><span>{ds}</span></div>'
              f'<div class="md-n">{old}</div><div class="md-n us">{us}</div><div class="md-c">{cov}</div></div>')
    h += '<div class="ms-foot">Lower is better. Plux is stricter, so it marks fewer skills “done”, mostly in databases.</div>'
    return stage('', f'<div class="ms">{h}</div>', 'nb-pred')


# ── Bento recap: every tile is one claim, drawn.
def bento():
    rnd = random.Random(5709)
    # A · one laptop: one command brings the whole stack up
    lap_ = ('<svg viewBox="0 0 456 318" class="bt-svg lap">'
            '<rect class="lt-lid" x="40" y="6" width="376" height="252" rx="18"/>'
            '<rect class="lt-scr" x="56" y="22" width="344" height="220" rx="6"/>'
            '<path class="lt-base" d="M6 272 H450 L436 294 Q432 300 422 300 H34 Q24 300 20 294 Z"/>'
            '<text class="lt-cmd" x="78" y="64">› one command</text>')
    for i, lab in enumerate(['agent', 'solver + verifier', 'learning engine', 'database']):
        y = 98 + i * 36
        lap_ += (f'<g{M("fade", d=520 + i * 90)}><path class="lt-ok" d="M80 {y} l5 5 l10 -10"/>'
                 f'<text class="lt-line" x="106" y="{y + 6}">{lab}</text></g>')
    lap_ += '</svg>'
    A = (f'<div class="bt bt-a"{M("rise", d=0)}><div class="bt-h">{SMP.icon("servers", 26, 2.2)}<span>One laptop</span></div>'
         f'<div class="bt-lap">{lap_}</div>'
         f'<div class="bt-c">One command starts it all. No GPU.</div></div>')
    # B · half a cent a turn: one half-cent, times 88 real turns, makes 46 cents
    t = 0.0357                                   # chord offset: the left part holds 52.3 % of the coin's area
    h = math.sqrt(1 - t * t)
    coin = lambda cx, cy, r, cls='': (f'<circle class="cn-rim {cls}" cx="{cx}" cy="{cy}" r="{r}"/>'
                                      f'<path class="cn-half {cls}" d="M{cx + t * r:.2f} {cy - h * r:.2f} '
                                      f'A{r} {r} 0 1 0 {cx + t * r:.2f} {cy + h * r:.2f} Z"/>')
    cost = '<svg viewBox="0 0 1000 250" class="bt-svg">' + coin(104, 104, 96, 'big')
    cost += '<text class="cn-l" x="104" y="244" text-anchor="middle">0.52¢ a turn</text>'
    cost += '<text class="cn-op" x="268" y="124" text-anchor="middle">×</text>'
    cost += f'<g{M("draw", d=560)}>' + ''.join(coin(336 + (i % 11) * 26, 18 + (i // 11) * 24.5, 9.5) for i in range(88)) + '</g>'
    cost += '<text class="cn-l" x="466" y="244" text-anchor="middle">88 real turns</text>'
    cost += '<text class="cn-op" x="686" y="124" text-anchor="middle">=</text>'
    cost += f'<text class="cn-sum"{M("count", d=560)} x="868" y="134" text-anchor="middle">$0.46</text>'
    cost += '<text class="cn-l" x="868" y="244" text-anchor="middle">in all</text></svg>'
    B = (f'<div class="bt bt-b"{M("rise", d=70)}><div class="bt-h">{SMP.icon("tag", 26, 2.2)}<span>About half a cent a turn</span></div>'
         f'<div class="bt-v">{cost}</div></div>')
    # C · same plan every time: run 1 is there; runs 2 and 3 print beneath it, mark for mark
    widths = [rnd.choice((2, 2, 3, 5, 7)) for _ in range(96)]
    gaps = [rnd.choice((3, 4, 6)) for _ in range(96)]
    bar = ''
    for r in range(3):
        x, y = 86, 4 + r * 50
        d = (None, 1100, 1500)[r]
        bar += f'<text class="bc-l"{M("fade", d=d) if d else ""} x="0" y="{y + 26}">Run {r + 1}</text>'
        bar += f'<g class="bc-run"{M("pop", d=d) if d else ""}>'
        for w_, g in zip(widths, gaps):
            bar += f'<rect class="bc-b" x="{x}" y="{y}" width="{w_}" height="36"/>'
            x += w_ + g
        bar += '</g>'
    bar_w = 86 + sum(widths) + sum(gaps)
    C = (f'<div class="bt bt-c3"{M("rise", d=129)}><div class="bt-h">{SMP.icon("lock", 26, 2.2)}<span>The same plan</span></div>'
         f'<div class="bt-v"><svg viewBox="0 0 {bar_w} 144" class="bt-svg">{bar}</svg></div>'
         f'<div class="bt-c">Byte for byte, on every re-run.</div></div>')
    return f'<div class="nb-bento">{A}{B}{C}</div>'


# ── 8 · One card over time. Height = how strong the proof is; it climbs to Advanced, a missed review pulls it down,
#     and one re-check decides: passed keeps the proof, failed goes back to practice.
T_LAPSE = 'A proof can get stronger. It can also lapse.'


def lapse():
    W8 = 196                                   # card body width
    BH = 1006 / 720 * W8
    sy = lambda st: 470 - (st - 0.4) * 350     # proof strength → height on the desk (the product's own weights)
    # one clock, left to right: everything is on step 1 and only the delays order it
    path = [  # x, strength, real state, product label, step, delay
        (120, 0.4, 'progress', 'In progress', None, 0),
        (455, 1.0, 'proven', 'Proven', 1, 560),
        (795, 1.2, 'advanced', 'Advanced', 1, 1360),
        (1120, 0.7, 'shaky', 'Shaky', 1, 2160),
    ]
    events = [  # what moved the card: head, detail, rising?
        ('Passes the proof check', 'two passes, then a fresh one', True),
        ('Hard question, timed set', 'the proof gets stronger', True),
        ('Fails a review when it’s due', 'the card turns shaky', False),
    ]
    AX = 652
    s, html = [], ''
    s.append(f'<line class="lc-axis" x1="0" y1="{AX}" x2="{W}" y2="{AX}"/>')
    s.append(f'<text class="lc-time" x="{W}" y="{AX - 14}" text-anchor="end">time →</text>')
    for i, (a, b) in enumerate(zip(path, path[1:])):
        (x1, s1, *_), (x2, s2, _, _, st, d) = a, b
        y1, y2 = sy(s1), sy(s2)
        xa, xb = x1 + W8 / 2 + 10, x2 - W8 / 2 - 10
        head, sub, up = events[i]
        dd = d - 500                            # the trace runs ahead of the card it reaches
        s.append(f'<path class="lc-trace {"up" if up else "down"}"{M("draw", st, dd)} '
                 f'd="M{xa:.0f} {y1:.0f} C{xa + 70:.0f} {y1:.0f} {xb - 70:.0f} {y2:.0f} {xb:.0f} {y2:.0f}"/>')
        mx, my = (xa + xb) / 2, (y1 + y2) / 2
        s.append(f'<g{M("fade", st, dd + 260)}><line class="lc-pin" x1="{mx:.0f}" y1="{my + 12:.0f}" x2="{mx:.0f}" y2="{AX}"/>'
                 f'<circle class="lc-knot {"up" if up else "down"}" cx="{mx:.0f}" cy="{my:.0f}" r="7"/>'
                 f'<circle class="lc-foot" cx="{mx:.0f}" cy="{AX}" r="4"/></g>')
        html += (f'<div class="lc-ev"{M("rise", st, dd + 300)} style="left:{mx - 160:.0f}px;top:{AX + 16}px">'
                 f'<b>{head}</b><span>{sub}</span></div>')
    for x, stg, state, lab, st, d in path:
        cy = sy(stg)
        s.append(card('recursion', state, x, cy, W8, M('place', st, d)))
        html += (f'<div class="lc-st {state}"{M("fade", st, d + 120)} style="left:{x - 120}px;top:{cy - BH / 2 - 44:.0f}px">'
                 f'{lab}</div>')
    # the re-check forks: two smaller cards, one above the other, so both fit over the axis
    WF, XF = 172, 1608
    x0, y0, xb = path[3][0] + W8 / 2 + 10, sy(path[3][1]), XF - WF / 2 - 10
    fx = x0 + 32                                # where the path splits
    s.append(f'<g{M("fade", 1, 2660)}><path class="lc-trace fork" d="M{x0:.0f} {y0:.0f}H{fx:.0f}"/>'
             f'<line class="lc-pin" x1="{fx:.0f}" y1="{y0 + 12:.0f}" x2="{fx:.0f}" y2="{AX}"/>'
             f'<circle class="lc-foot" cx="{fx:.0f}" cy="{AX}" r="4"/></g>')
    html += (f'<div class="lc-ev"{M("rise", 1, 2700)} style="left:{fx - 160:.0f}px;top:{AX + 16}px">'
             '<b>One fresh re-check</b><span>pass keeps it, fail means practice</span></div>')
    for y, way, state, lab, d in [(200, 'up', 'proven', 'Passed: Proven', 3300), (482, 'down', 'progress', 'Failed: In progress', 3300)]:
        s.append(f'<path class="lc-trace {way}"{M("draw", 1, d - 400)} '
                 f'd="M{fx:.0f} {y0:.0f} C{fx + 40:.0f} {y0:.0f} {fx + 24:.0f} {y} {fx + 72:.0f} {y} H{xb:.0f}"/>')
        s.append(card('recursion', state, XF, y, WF, M('place', 1, d)))
        s.append(f'<text class="lc-way {way}"{M("fade", 1, d - 200)} x="{xb:.0f}" y="{y - 16 if way == "up" else y + 32}" '
                 f'text-anchor="end">{lab}</text>')  # on its arrow, on the side the curve doesn't come from
    s.append(f'<circle class="lc-knot fork"{M("fade", 1, 2660)} cx="{fx:.0f}" cy="{y0:.0f}" r="7"/>')
    return stage(''.join(s), html, 'nb-lapse')


BODIES = {T_LOOP: loop(), T_LAPSE: lapse(), T_PROOF: proof(), T_PRED: rules()}   # T_ENG (slide 20) moved to lane bnt
TITLES = {T_PRED: 'We tested five ways to decide “this student has learned it”.'}
AFTER = {T_PRED: [
    {'title': 'Test 1: Plux is best at picking who passes a later test.', 'body': test_pass(), 'track': 'Mastery', 'cls': 'nowb'},
    {'title': 'Test 2: Plux’s “done” is wrong less often than finishing the work.', 'body': test_done(), 'track': 'Mastery', 'cls': 'nowb'}]}
CLS = {t: 'nowb' for t in BODIES}
TRACK = {T_LOOP: 'Adaptation'}
