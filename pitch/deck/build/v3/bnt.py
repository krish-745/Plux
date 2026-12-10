"""v3 lane bnt: the bento run. One bento per part of the product, then one for Plux itself.
Order in the main deck (after 'One machine runs it all…'): Personalisation · Mastery · Data · Engineering (slide 20,
moved here from nowb) · Product · Design · Plux. One grid system (6 columns × 4 rows, 18px gaps, matte stock tiles),
one hero tile per bento, every other tile = one fact + one picture of it. Real product UI only as clean 2× element
captures (assets/ui, assets/v3/bnt), shown at or below their CSS size, never stretched. Numbers: deck facts only.
Motion: tiles rise in a §6 cascade (biggest first); bars grow, dots place, the hero number counts."""
import math, random, re
from pathlib import Path
import samples as SMP

D = Path(__file__).resolve().parents[2]

T_SYS = 'One machine runs it all. Only one call ever leaves it.'
T_ENG = 'One laptop, half a rupee a turn, the same plan every time.'
T_PER = 'Every plan starts from the student’s own record, goal and week.'
T_MAS = 'A skill is proven by a fresh check, and the proof is kept fresh.'
T_DAT = '17,147 questions, with 99% of answer keys confirmed by machine or person.'
T_PRO = 'Four places to work: Today, the plan, Arena and the notebook.'
T_DES = 'Plux teaches out loud, asks before changes, and points to a person when it matters.'
T_PLX = 'Plux plans the week, proves each skill and explains every change.'


def M(kind=None, d=None, step=None):
    a = ''
    if step is not None: a += f' data-step="{step}"'
    if kind: a += f' data-m="{kind}"'
    if d is not None: a += f' data-d="{d}"'
    return a


def ic(name, size=26):
    return SMP.icon(name, size, 2.2)


def logo(name, size=40):
    s = (D / f'assets/v3/bnt/logo/{name}.svg').read_text()
    s = re.sub(r'<title>.*?</title>', '', s)
    return s.replace('<svg ', f'<svg width="{size}" height="{size}" class="bn-logo" fill="currentColor" ', 1)


def mascot(size):
    s = re.sub(r'<title>.*?</title>', '', (D / 'assets/brand/mascot.svg').read_text())
    s = s.replace('fill="#d8a25e"', 'class="m-a"').replace('fill="#f6f0e4"', 'class="m-b"')
    return re.sub(r'<svg [^>]*?viewBox', f'<svg width="{size}" height="{size}" class="bn-mascot" viewBox', s, 1)


_n = [0]


def tile(area, inner, cls=''):
    """One bento tile. area = 'row / col / row2 / col2' on the 4 × 6 grid. Tiles cascade in source order."""
    d = 60 * _n[0] if _n[0] < 8 else 420
    _n[0] += 1
    return f'<div class="bn-t {cls}" style="grid-area:{area}"{M("rise", d)}>{inner}</div>'


def head(icon, label):
    return f'<div class="bn-h">{ic(icon, 22)}<span class="lbl-eyebrow">{label}</span></div>'


def say(text, cls=''):
    return f'<p class="bn-say {cls}">{text}</p>'


def cap(text):
    return f'<p class="bn-cap lbl-caption">{text}</p>'


def grid(*tiles, cls=''):
    return f'<div class="bn {cls}">{"".join(tiles)}</div>'


def img(src, w, cls='', alt=''):
    """A real UI capture at a fixed CSS width (≤ its 1× size); height follows the PNG, so it can never distort."""
    return f'<img class="bn-img {cls}" src="{src}" alt="{alt}" style="width:{w}px">'


def arc(cx, cy, r, a0, a1):
    """An arc from fraction a0 to a1 of a full turn, clockwise from 12 o'clock, as a plain path (no transform),
    so the draw motion and fill-box origins can't move it."""
    p = lambda f: (cx + r * math.sin(2 * math.pi * f), cy - r * math.cos(2 * math.pi * f))
    (x0, y0), (x1, y1) = p(a0), p(min(a1, a0 + 0.9999))
    return f'M{x0:.2f} {y0:.2f} A{r} {r} 0 {1 if a1 - a0 > 0.5 else 0} 1 {x1:.2f} {y1:.2f}'


def svg(vb, inner, cls=''):
    return f'<svg class="bn-svg {cls}" viewBox="{vb}" preserveAspectRatio="xMidYMid meet">{inner}</svg>'


# ── Personalisation ──────────────────────────────────────────────────────────────────────────────────────────────
def personal():
    _n[0] = 0
    t = []
    t.append(tile('1 / 1 / 4 / 3',
        head('clock', 'Today') + f'<div class="bn-fig">{img("assets/v3/bnt/tonight@2x.png", 360)}</div>'
        + say('Tonight’s step is sized to tonight’s free time.'), 'bn-hero'))
    hb = (f'<text class="mb-l" x="0" y="24">8 hours</text>'
          f'<rect class="mb-mute"{M("grow", 420)} x="110" y="4" width="300" height="26" rx="8"/>'
          f'<text class="mb-n" x="424" y="25">480 min, 93 items</text>'
          f'<text class="mb-l" x="0" y="70">4 hours</text>'
          f'<rect class="mb-acc"{M("grow", 500)} x="110" y="50" width="150" height="26" rx="8"/>'
          f'<text class="mb-n" x="274" y="71">240 min, 45 items</text>')
    t.append(tile('4 / 1 / 5 / 3', '<p class="lbl-eyebrow">Hours cut in half, plan re-made</p><div class="bn-fig">'
                  + svg('0 0 660 80', hb) + '</div>', 'flat'))
    t.append(tile('1 / 3 / 5 / 5',
        head('scan', 'Transcript') + f'<div class="bn-fig bn-fade">{img("assets/ui/transcript_review@2x.png", 380, "top")}</div>'
        + say('Plux reads the real transcript. The student confirms every row.')))
    # 40 / 60 ring: the normal-day split
    ring = (f'<circle class="rg-bg" cx="90" cy="90" r="74"/>'
            f'<path class="rg-co" d="{arc(90, 90, 74, 0.415, 0.985)}"/>'
            f'<path class="rg-go"{M("draw", 300)} d="{arc(90, 90, 74, 0.015, 0.385)}"/>'
            f'<text class="rg-n" x="90" y="104" text-anchor="middle">40%</text>')
    t.append(tile('1 / 5 / 3 / 7',
        head('flag', 'The week') + '<div class="bn-row">' + svg('0 0 180 180', ring, 'ring')
        + '<div class="bn-legend"><p><i class="k-go"></i>for the goal</p><p><i class="k-co"></i>for coursework</p></div></div>'
        + cap('On a normal study day. Exam weeks shift it.')))
    rows = [('Fewer hours', 3), ('A course moved', 3), ('A new goal', 3), ('A topic answered right', 3)]
    bars = ''
    for i, (lab, n) in enumerate(rows):
        y = i * 46
        bars += (f'<text class="mb-l" x="0" y="{y + 22}">{lab}</text>'
                 f'<rect class="mb-bg" x="250" y="{y + 6}" width="230" height="22" rx="11"/>'
                 f'<rect class="mb-v"{M("grow", 380 + i * 70)} x="250" y="{y + 6}" width="230" height="22" rx="11"/>'
                 f'<text class="mb-n" x="500" y="{y + 23}">{n} of {n}</text>')
    t.append(tile('3 / 5 / 5 / 7',
        head('cycle', 'Change one thing') + '<div class="bn-fig">' + svg('0 0 600 180', bars) + '</div>'
        + cap('Change one input for 3 students, and the plan responds.')))
    return grid(*t, cls='bn-per')


# ── Mastery evaluation ───────────────────────────────────────────────────────────────────────────────────────────
def mastery():
    _n[0] = 0
    t = []
    states = [('new', 'Not started'), ('progress', 'In progress'), ('shaky', 'Shaky'), ('proven', 'Proven'), ('advanced', 'Advanced')]
    row = ''.join(f'<figure class="sc-c {k}"{M("rise", 260 + i * 70)}><img src="assets/ui/cards/recursion-{k}@2x.png" alt="">'
                  f'<figcaption>{lab}</figcaption></figure>' for i, (k, lab) in enumerate(states))
    t.append(tile('1 / 1 / 3 / 5',
        head('card-pair', 'The skill card') + f'<div class="bn-fig sc-row">{row}</div>'
        + say('One card per skill. Proven is the rare state.'), 'bn-hero'))
    marks = ''
    for i, (lab, cls) in enumerate([('Clean pass', 'ok'), ('Clean pass', 'ok'), ('Unseen, alone', 'gold')]):
        x = 30 + i * 150
        marks += (f'<g{M("place", 300 + i * 120)}><circle class="pm-{cls}" cx="{x + 40}" cy="46" r="38"/>'
                  + (f'<path class="pm-tick" d="M{x + 24} 47 l11 11 l22 -24"/>' if cls == 'ok' else
                     f'<path class="pm-star" d="M{x + 40} 24 l6 15 l16 1 l-12 10 l4 16 l-14 -9 l-14 9 l4 -16 l-12 -10 l16 -1 z"/>')
                  + f'<text class="pm-l" x="{x + 40}" y="118" text-anchor="middle">{lab}</text></g>')
    t.append(tile('1 / 5 / 3 / 7',
        head('check', 'The proof rule') + '<div class="bn-fig">' + svg('0 0 480 130', marks) + '</div>'
        + cap('Two clean passes, and one question it has never seen, answered alone.')))
    # predicts a later test: three rules on one scale, Plux highest
    sc = lambda v: 20 + (v - 0.50) / 0.16 * 400
    pts = [('Textbook rule', 0.554, 'mute'), ('Our first rule', 0.571, 'mute'), ('Plux proof', 0.636, 'acc')]
    ax = (f'<line class="ax" x1="20" y1="70" x2="420" y2="70"/>'
          f'<text class="ax-t" x="20" y="104">0.50</text><text class="ax-t" x="420" y="104" text-anchor="end">0.66</text>')
    for i, (lab, v, cls) in enumerate(pts):
        x = sc(v)
        ax += (f'<g{M("place", 360 + i * 90)}><circle class="dt-{cls}" cx="{x:.1f}" cy="70" r="{13 if cls == "acc" else 9}"/>'
               + (f'<text class="dt-v" x="{x:.1f}" y="40" text-anchor="middle">Plux</text>' if cls == 'acc' else '') + '</g>')
    ax += f'<text class="ax-t" x="{(sc(0.554) + sc(0.571)) / 2:.1f}" y="40" text-anchor="middle">other rules</text>'
    t.append(tile('3 / 1 / 5 / 3',
        head('bar-chart', 'Prediction') + '<div class="bn-big"><b' + M('count', 300) + '>0.636</b></div>'
        + '<div class="bn-fig sm">' + svg('0 0 440 112', ax) + '</div>'
        + cap('Plux’s proof predicts a later graded test better than the other rules.')))
    # badges that broke, Databases: 3.3% vs 7.1%
    bb = (f'<text class="mb-l" x="0" y="34">Plux proof</text>'
          f'<rect class="mb-acc"{M("grow", 380)} x="200" y="12" width="{3.3 / 7.1 * 260:.0f}" height="30" rx="8"/>'
          f'<text class="mb-n" x="{200 + 3.3 / 7.1 * 260 + 14:.0f}" y="34">3.3%</text>'
          f'<text class="mb-l" x="0" y="94">Finished the work</text>'
          f'<rect class="mb-mute"{M("grow", 460)} x="200" y="72" width="260" height="30" rx="8"/>'
          f'<text class="mb-n" x="474" y="94">7.1%</text>')
    t.append(tile('3 / 3 / 5 / 5',
        head('alert', 'Badges that broke') + '<div class="bn-fig">' + svg('0 0 560 110', bb) + '</div>'
        + cap('Less than half as many proofs failed the next three new questions (databases).')))
    # memory: one lapse, reviews restart short
    xs = [0, 1, 3, 7, 15, 31, 33, 35, 39, 47]
    curve = ''
    px = lambda d: 20 + d / 47 * 440
    for i, d in enumerate(xs):
        cls = 'bad' if i == 5 else 'ok'
        curve += f'<circle class="rv-{cls}" cx="{px(d):.1f}" cy="70" r="{9 if i == 5 else 7}"/>'
    curve = (f'<line class="ax" x1="20" y1="70" x2="460" y2="70"/>' + f'<g{M("place", 340)}>' + curve + '</g>'
             f'<text class="rv-t" x="{px(31):.1f}" y="40" text-anchor="middle">a lapse</text>'
             f'<text class="ax-t" x="20" y="108">reviews, spaced wider each time</text>')
    t.append(tile('3 / 5 / 5 / 7',
        head('bell', 'Reviews') + '<div class="bn-fig">' + svg('0 0 480 120', curve) + '</div>'
        + cap('A memory model times each review. Miss one, and the gaps start short again.')))
    return grid(*t, cls='bn-mas')



def pages():
    """A note, and the page it points to: the cited line lit on the page."""
    g = '<rect class="pg-note" x="10" y="26" width="150" height="76" rx="10"/>'
    g += ''.join(f'<rect class="pg-ln" x="26" y="{44 + i * 16}" width="{(110, 96, 64)[i]}" height="6" rx="3"/>' for i in range(3))
    g += '<path class="pg-link" d="M166 64 C 210 64, 220 50, 262 50"/>'
    for k in (2, 1, 0):
        g += f'<rect class="pg-pg" x="{270 + k * 10}" y="{6 + k * 8}" width="140" height="104" rx="6"/>'
    g += ''.join(f'<rect class="pg-ln" x="286" y="{24 + i * 14}" width="{(100, 108, 84, 104, 70, 96)[i]}" height="5" rx="2.5"/>' for i in range(6))
    g += '<rect class="pg-hit" x="282" y="45" width="116" height="11" rx="4"/>'
    return g

WEEK = [[(0, 2, 'mute'), (3, 1, 'acc')], [(1, 1, 'acc'), (2, 2, 'mute')], [(0, 1, 'mute'), (2, 2, 'acc')], [(0, 3, 'mute')], [(1, 2, 'acc'), (3, 1, 'mute')]]


def week(x, y, w, h, days=True):
    """A small weekly plan (illustrative): five days, coursework in grey and goal work in amber. Every call draws the same week."""
    top, pad = (30 if days else 5), (10 if days else 6)
    cw, rh = (w - 2 * pad) / 5, (h - top - (10 if days else 5)) / 4
    o = f'<rect class="wk-f" x="{x}" y="{y}" width="{w}" height="{h}" rx="{10 if days else 6}"/>'
    for d, blocks in enumerate(WEEK):
        cx = x + pad + d * cw
        if days:
            o += f'<text class="wk-d" x="{cx + cw / 2:.1f}" y="{y + 21}" text-anchor="middle">{"MTWTF"[d]}</text>'
        for s, n, c in blocks:
            o += f'<rect class="mb-{c}" x="{cx + 1.5:.1f}" y="{y + top + s * rh + 1:.1f}" width="{cw - 3:.1f}" height="{n * rh - 2:.1f}" rx="{3 if days else 1.5}"/>'
    return o


# ── Data ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def data():
    _n[0] = 0
    t = []
    worlds = ['Computer science', 'Mechanical', 'Economics', 'Founder', 'Design', 'Civil services', 'Common core']
    chips = ''.join(f'<span class="bn-chip"{M("fade", 300 + i * 50)}>{w}</span>' for i, w in enumerate(worlds))
    rnd = random.Random(17)
    field = ''
    for i in range(140):
        x, y = rnd.uniform(10, 690), rnd.uniform(10, 170)
        field += f'<circle class="fd-{"a" if i % 23 == 0 else "n"}" cx="{x:.0f}" cy="{y:.0f}" r="{4 if i % 23 == 0 else 2.6}"/>'
    t.append(tile('1 / 1 / 3 / 4',
        head('graph', 'The content') + '<div class="bn-big xl"><b' + M('count', 200) + '>17,147</b><span>questions</span></div>'
        + f'<div class="bn-chips">{chips}</div>' + cap('Seven graphs, one for each world a student might aim for. 4,577 skills in all.'), 'bn-hero'))
    def meter(pct, label, n, d):
        r, c = 60, 2 * math.pi * 60
        return svg('0 0 150 150',
                   f'<circle class="rg-bg" cx="75" cy="75" r="{r}"/>'
                   f'<path class="rg-good"{M("draw", d)} d="{arc(75, 75, r, 0, pct)}"/>'
                   f'<text class="rg-n sm" x="75" y="86" text-anchor="middle">{label}</text>', 'meter')
    t.append(tile('1 / 4 / 3 / 7',
        head('check', 'Answer keys') + '<div class="bn-row">' + meter(16973 / 17147, '99.0%', '', 320)
        + '<div class="bn-stack"><p class="bn-say">A machine check or a person confirmed the key.</p>'
        + '<p class="lbl-caption">16,973 of 17,147 questions</p></div></div>'))
    t.append(tile('3 / 1 / 5 / 3',
        head('notes', 'Notes') + '<div class="bn-big"><b>&gt;99.9%</b></div>'
        + '<div class="bn-fig"' + M('fade', 360) + '>' + svg('0 0 440 120', pages()) + '</div>'
        + cap('of notes point to a real page in a real source. 7,051 of 7,052.')))
    # who we asked: 92 survey squares + 30 interview squares
    sq = ''
    for i in range(92):
        sq += f'<rect class="sv-s" x="{(i % 23) * 20}" y="{(i // 23) * 20}" width="14" height="14" rx="3"/>'
    for i in range(30):
        sq += f'<rect class="sv-i" x="{(i % 15) * 20}" y="{100 + (i // 15) * 20}" width="14" height="14" rx="7"/>'
    sq += '<text class="ax-t" x="470" y="48">92 surveyed</text><text class="ax-t" x="310" y="134">30 interviewed</text>'
    t.append(tile('3 / 3 / 5 / 5',
        head('user', 'Students we asked') + '<div class="bn-fig"' + M('place', 340) + '>' + svg('0 0 640 150', sq) + '</div>'
        + cap('Every design choice starts from what students told us.')))
    # ready to practise: two shares, each bar drawn to its true length
    pr = ''
    for i, (lab, n, d, v) in enumerate([('Goal skills with questions', 1727, 1760, '98.1%'), ('Questions with a hint', 16994, 17147, '99.1%')]):
        y = i * 78
        pr += (f'<text class="mb-l" x="0" y="{y + 22}">{lab}</text><text class="mb-n" x="470" y="{y + 22}" text-anchor="end">{v}</text>'
               f'<rect class="mb-bg" x="0" y="{y + 36}" width="470" height="16"/>'
               f'<rect class="mb-v"{M("grow", 380 + i * 80)} x="0" y="{y + 36}" width="{n / d * 470:.1f}" height="16"/>')
    t.append(tile('3 / 5 / 5 / 7',
        head('flag', 'Ready to practise') + '<div class="bn-fig">' + svg('0 0 480 140', pr) + '</div>'
        + cap('Almost every skill a goal needs has questions, and almost every question has a hint.')))
    return grid(*t, cls='bn-dat')


# ── Engineering (slide 20, rebuilt on the bento grid) ────────────────────────────────────────────────────────────
def engineering():
    _n[0] = 0
    rnd = random.Random(5709)
    t = []
    lap = ('<rect class="lt-lid" x="40" y="6" width="376" height="252" rx="18"/>'
           '<rect class="lt-scr" x="56" y="22" width="344" height="220" rx="6"/>'
           '<path class="lt-base" d="M6 272 H450 L436 294 Q432 300 422 300 H34 Q24 300 20 294 Z"/>'
           '<text class="lt-cmd" x="78" y="64">› one command</text>')
    for i, lab in enumerate(['agent', 'solver + verifier', 'learning engine', 'database']):
        y = 98 + i * 36
        lap += (f'<g{M("fade", 420 + i * 90)}><path class="lt-ok" d="M80 {y} l5 5 l10 -10"/>'
                f'<text class="lt-line" x="106" y="{y + 6}">{lab}</text></g>')
    logos = ''.join(f'<span class="bn-lg" title="{n}">{logo(f, 34)}</span>' for f, n in
                    [('postgresql', 'Postgres'), ('fastapi', 'FastAPI'), ('nextdotjs', 'Next.js'), ('docker', 'Docker'), ('openai', 'OpenAI')])
    t.append(tile('1 / 1 / 5 / 3',
        head('servers', 'One laptop') + '<div class="bn-fig">' + svg('0 0 456 318', lap) + '</div>'
        + f'<div class="bn-logos">{logos}</div>' + say('One command starts it all. No GPU.'), 'bn-hero'))
    tt = -0.022   # the coin is filled to 49 paise of a rupee
    h = math.sqrt(1 - tt * tt)
    coin = lambda cx, cy, r, cls='': (f'<circle class="cn-rim {cls}" cx="{cx}" cy="{cy}" r="{r}"/>'
                                      f'<path class="cn-half {cls}" d="M{cx + tt * r:.2f} {cy - h * r:.2f} '
                                      f'A{r} {r} 0 0 0 {cx + tt * r:.2f} {cy + h * r:.2f} Z"/>')
    cost = coin(104, 104, 96, 'big') + '<text class="cn-l" x="104" y="244" text-anchor="middle">₹0.49 a turn</text>'
    cost += '<text class="cn-op" x="268" y="124" text-anchor="middle">×</text>'
    cost += f'<g{M("place", 480)}>' + ''.join(coin(336 + (i % 11) * 26, 18 + (i // 11) * 24.5, 9.5) for i in range(88)) + '</g>'
    cost += '<text class="cn-l" x="466" y="244" text-anchor="middle">88 test messages</text>'
    cost += '<text class="cn-op" x="686" y="124" text-anchor="middle">=</text>'
    cost += f'<text class="cn-sum"{M("count", 480)} x="868" y="134" text-anchor="middle">₹43</text>'
    cost += '<text class="cn-l" x="868" y="214" text-anchor="middle" style="fill:var(--ink)">about a study week</text><text class="cn-l" x="868" y="244" text-anchor="middle">at 18 messages a day</text>'
    t.append(tile('1 / 3 / 3 / 7', head('tag', 'About half a rupee a turn') + '<div class="bn-fig">' + svg('0 0 1000 250', cost) + '</div>'))
    same = ''
    for r in range(3):   # the same week, planned three times: plan = plan = plan
        x, mo = r * 190, M('fade', (300, 900, 1200)[r])
        same += f'<g{mo}>' + (f'<text class="wk-eq" x="{x - 23}" y="80" text-anchor="middle">=</text>' if r else '')
        same += week(x, 0, 144, 132) + f'<text class="bc-l" x="{x + 72}" y="160" text-anchor="middle">Run {r + 1}</text></g>'
    t.append(tile('3 / 3 / 5 / 5', head('lock', 'The same plan') + '<div class="bn-fig">' + svg('0 0 524 166', same) + '</div>'
                  + cap('Same student, same details: Plux makes exactly the same plan every time.')))
    sc = lambda s: 20 + s / 16 * 440
    lt = (f'<line class="ax" x1="20" y1="64" x2="460" y2="64"/>'
          f'<rect class="lt-band"{M("grow", 420)} x="{sc(0):.0f}" y="52" width="{sc(7.1) - sc(0):.0f}" height="24" rx="12"/>'
          f'<circle class="dt-acc" cx="{sc(3.7):.1f}" cy="64" r="12"/>'
          f'<circle class="dt-mute" cx="{sc(15.2):.1f}" cy="64" r="8"/>'
          f'<text class="dt-v" x="{sc(3.7):.1f}" y="32" text-anchor="middle">3.7 s</text>'
          f'<text class="ax-t" x="{sc(7.1):.1f}" y="104" text-anchor="middle">95% under 7.1 s</text>'
          f'<text class="ax-t" x="{sc(15.2):.1f}" y="104" text-anchor="middle">slowest 15.2 s</text>')
    t.append(tile('3 / 5 / 5 / 7', head('clock', 'A real agent turn') + '<div class="bn-fig">' + svg('0 0 480 120', lt) + '</div>'
                  + cap('88 test messages on GPT-5.6 Terra: 3.7 seconds on average.')))
    return grid(*t, cls='bn-eng')


# ── Product ──────────────────────────────────────────────────────────────────────────────────────────────────────
def product():
    _n[0] = 0
    t = []
    t.append(tile('1 / 1 / 5 / 3',
        head('home', 'Today') + f'<div class="bn-fig">{img("assets/ui/today_hero@2x.png", 500)}</div>'
        + say('One next step, sized to tonight. One tap starts it.'), 'bn-hero'))
    t.append(tile('1 / 3 / 3 / 7',
        head('flag', 'Arena') + f'<div class="bn-fig">{img("assets/ui/arena_ring@2x.png", 520)}</div>'
        + cap('Mocks, vivas and pitches test the goal itself.')))
    t.append(tile('3 / 3 / 5 / 5',
        head('book', 'Notebook') + f'<div class="bn-fig">{img("assets/v3/bnt/shelf@2x.png", 330)}</div>'
        + cap('Everything a student saves, filed by course.')))
    dots = ''
    for i in range(24):
        x, y = (i % 8) * 46 + 24, (i // 8) * 46 + 24
        ok = i < 18
        dots += (f'<circle class="{"dt-good" if ok else "dt-bad"}" cx="{x}" cy="{y}" r="16"/>'
                 + (f'<path class="pm-tick sm" d="M{x - 7} {y} l5 5 l10 -11"/>' if ok else f'<path class="pm-x" d="M{x - 6} {y - 6} l12 12 m0 -12 l-12 12"/>'))
    t.append(tile('3 / 5 / 5 / 7',
        head('route', 'The plan answers back') + '<div class="bn-fig"' + M('place', 380) + '>' + svg('0 0 370 140', dots) + '</div>'
        + cap('Adobe’s 8 cases on 3 students: 18 edits applied, 6 refused with the rule named.')))
    return grid(*t, cls='bn-pro')


# ── Design / UX ──────────────────────────────────────────────────────────────────────────────────────────────────
def design():
    _n[0] = 0
    t = []
    card = ('<div class="dc-card"><p class="dc-t">Plan for 5 hours a week</p><p class="dc-s">11 changes to this week</p>'
            '<div class="dc-b"><span class="dc-ok">Approve</span><span class="dc-no">Not now</span></div></div>'
            f'<p class="dc-undo">{ic("undo", 20)} One tap undoes it.</p>')
    t.append(tile('1 / 1 / 5 / 3',
        head('user', 'The student decides') + f'<div class="bn-fig col">{card}</div>'
        + say('Plux proposes a change. Nothing moves until the student taps Approve.'), 'bn-hero'))
    t.append(tile('1 / 3 / 3 / 5',
        head('mic', 'Voice') + f'<div class="bn-fig">{img("assets/v3/bnt/voice@2x.png", 330)}</div>'
        + cap('Plux can teach out loud: it asks, then answers.')))
    t.append(tile('1 / 5 / 3 / 7',
        head('card-pair', 'One card per skill') + '<div class="bn-fig cards">'
        + img('assets/ui/cards/recursion-proven-back@2x.png', 118, 'tilt-l') + img('assets/ui/cards/recursion-proven@2x.png', 122, 'tilt-r')
        + '</div>' + cap('Colour is the family. Proof is the rarity.')))
    t.append(tile('3 / 3 / 5 / 5',
        head('quotes', 'Honest by default') + '<div class="bn-fig col"><span class="dc-tag">Not from your notes</span></div>'
        + cap('When an answer isn’t from the student’s notes, the reply says so.')))
    t.append(tile('3 / 5 / 5 / 7',
        head('alert', 'Care first') + '<div class="bn-fig col"><p class="dc-q">This needs a person, not a study plan.</p></div>'
        + cap('Distress gets a fixed reply and a helpline, with no model in the loop.')))
    return grid(*t, cls='bn-des')


# ── Plux: everything at once. 8 × 5 grid of small tiles, each one picture from the bentos before it ──────────────
def plux():
    t, k = [], [0]

    def mt(area, label, fig, capt='', cls=''):
        d = min(k[0] * 36, 640); k[0] += 1
        c = f'<p class="mx-c">{capt}</p>' if capt else ''
        return f'<div class="bn-t mx {cls}" style="grid-area:{area}"{M("rise", d)}><div class="mx-f">{fig}</div>{c}</div>'

    def ring(pct, label, cls='rg-go', r=26):
        return svg(f'0 0 {2 * r + 16} {2 * r + 16}', f'<circle class="mx-rbg" cx="{r + 8}" cy="{r + 8}" r="{r}"/>'
                   f'<path class="mx-r {cls}"{M("draw", 500)} d="{arc(r + 8, r + 8, r, 0, pct)}"/>'
                   f'<text class="mx-rn" x="{r + 8}" y="{r + 14}" text-anchor="middle">{label}</text>', 'mx-ring')

    # left: personalisation, data, mastery
    t.append(mt('1 / 1 / 3 / 2', 'Tonight', img('assets/v3/bnt/tonight@2x.png', 164), 'One step, sized to tonight'))
    t.append(mt('1 / 2 / 2 / 3', 'The week', ring(0.4, '40%'), 'of a study day goes to the goal'))
    hb = (f'<text class="mx-l" x="0" y="15">8 h</text><rect class="mb-mute"{M("grow", 520)} x="34" y="3" width="124" height="14" rx="5"/>'
          f'<text class="mx-l" x="0" y="41">4 h</text><rect class="mb-acc"{M("grow", 580)} x="34" y="29" width="62" height="14" rx="5"/>'
          f'<text class="mx-l" x="104" y="41">45 items</text>')
    t.append(mt('1 / 3 / 2 / 4', 'Hours halved', svg('0 0 164 46', hb), 'Hours halved, plan re-made'))
    ch = ''.join(f'<p{M("place", 520 + i * 70)}>{ic("check", 18)}<span>{lab}</span><b>{n}/{n}</b></p>'
                 for i, (lab, n) in enumerate([('Fewer hours', 3), ('Course moved', 3), ('New goal', 3), ('Right answers', 3)]))
    t.append(mt('2 / 2 / 3 / 4', 'Change one thing', f'<div class="mx-ch">{ch}</div>', 'Change one input for 3 students, and the plan responds'))
    t.append(mt('3 / 1 / 4 / 3', 'The content', '<div class="mx-big"><b' + M('count', 520) + '>17,147</b><span>questions</span></div>',
                '4,577 skills across 7 goal worlds'))
    t.append(mt('3 / 3 / 4 / 4', 'Answer keys', ring(16973 / 17147, '99%', 'rg-good'), 'of answer keys confirmed'))
    t.append(mt('4 / 1 / 5 / 2', 'Notes', '<div class="mx-big sm"><b>&gt;99.9%</b></div>', 'of notes cite a real page'))
    sq = ''.join(f'<rect class="sv-s" x="{(i % 23) * 15}" y="{(i // 23) * 13}" width="10" height="9" rx="2"/>' for i in range(92))
    sq += ''.join(f'<rect class="sv-i" x="{(i % 15) * 15}" y="{58 + (i // 15) * 13}" width="10" height="9" rx="4.5"/>' for i in range(30))
    t.append(mt('4 / 2 / 5 / 4', '92 surveyed, 30 interviewed', f'<div{M("place", 540)} class="mx-w">' + svg('0 0 378 82', sq) + '</div>', '92 students surveyed, 30 interviewed'))
    sc = lambda v: 14 + (v - 0.50) / 0.16 * 340
    ax = '<line class="ax" x1="14" y1="34" x2="354" y2="34"/>'
    for i, (v, cls) in enumerate([(0.554, 'mute'), (0.571, 'mute'), (0.636, 'acc')]):
        ax += f'<circle{M("place", 560 + i * 80)} class="dt-{cls}" cx="{sc(v):.1f}" cy="34" r="{10 if cls == "acc" else 7}"/>'
    ax += f'<text class="mx-n acc" x="{sc(0.636):.1f}" y="14" text-anchor="middle">0.636</text>'
    ax += f'<text class="mx-l" x="{(sc(0.554) + sc(0.571)) / 2:.1f}" y="62" text-anchor="middle">other rules</text>'
    t.append(mt('5 / 1 / 6 / 3', 'Prediction', svg('0 0 378 66', ax), 'Plux’s proof predicts a later test best'))
    pr = ''
    for i, cls in enumerate(['ok', 'ok', 'gold']):
        x = 22 + i * 54
        pr += (f'<g{M("place", 560 + i * 90)}><circle class="pm-{cls}" cx="{x}" cy="24" r="20"/>'
               + (f'<path class="pm-tick sm" d="M{x - 9} {24} l6 6 l12 -13"/>' if cls == 'ok'
                  else f'<path class="pm-star" d="M{x} 12 l3.6 8 l8.6 .6 l-6.6 5.6 l2.2 8.6 l-7.8 -5 l-7.8 5 l2.2 -8.6 l-6.6 -5.6 l8.6 -.6 z"/>') + '</g>')
    t.append(mt('5 / 3 / 6 / 4', 'Proof rule', svg('0 0 164 48', pr), 'Proven after 2 passes and 1 unseen'))

    # centre: Plux, and the card it gives every skill
    t.append(mt('1 / 4 / 4 / 6', '', '<div class="mx-hero"><img class="mx-mascot" src="assets/brand/mascot-tight.svg" alt="">'
                '<img class="mx-word" src="assets/brand/wordmark-tight.svg" alt="plux">'
                '<p class="mx-line">Every student knows their next step and can prove they’re getting there.</p></div>', '', 'bn-hero mx-c0'))
    fan = ''.join(f'<img class="mx-card {st}"{M("rise", 600 + i * 60)} src="assets/ui/cards/recursion-{st}@2x.png" alt="">'
                  for i, st in enumerate(['new', 'progress', 'shaky', 'proven', 'advanced']))
    t.append(mt('4 / 4 / 6 / 6', 'One card per skill', f'<div class="mx-fan">{fan}</div>', 'One card per skill. Proven is rare.'))

    # right: engineering, product, design
    coin = lambda cx, cy, r: (f'<circle class="cn-rim" cx="{cx}" cy="{cy}" r="{r}"/>'
                              f'<path class="cn-half" d="M{cx} {cy - r} A{r} {r} 0 0 0 {cx} {cy + r} Z"/>')
    cs = coin(24, 30, 22) + '<text class="mx-op" x="64" y="40" text-anchor="middle">×</text>'
    cs += f'<g{M("place", 560)}>' + ''.join(coin(88 + (i % 11) * 10.5, 4 + (i // 11) * 7.4, 3.3) for i in range(88)) + '</g>'
    cs += '<text class="mx-op" x="222" y="40" text-anchor="middle">=</text>'
    cs += f'<text class="mx-sum" x="246" y="45">₹43</text>'
    t.append(mt('1 / 6 / 2 / 8', 'Half a rupee a turn', svg('0 0 378 60', cs), '₹0.49 × 88 test messages'))
    same = ''
    for r in range(3):
        x = r * 132
        same += f'<g{M("fade", 560 + r * 160)}>' + (f'<text class="mx-op" x="{x - 19}" y="37" text-anchor="middle">=</text>' if r else '') + week(x, 0, 94, 50, False) + '</g>'
    t.append(mt('2 / 6 / 3 / 8', 'The same plan', svg('0 0 358 50', same), 'Same details in, same plan out'))
    lap = ('<rect class="lt-lid" x="18" y="2" width="128" height="86" rx="8"/><rect class="lt-scr" x="24" y="8" width="116" height="74" rx="3"/>'
           '<path class="lt-base" d="M2 94 H162 L156 102 Q154 104 150 104 H14 Q10 104 8 102 Z"/>')
    for i in range(4):
        lap += f'<g{M("fade", 560 + i * 70)}><path class="lt-ok" d="M32 {22 + i * 15} l3 3 l6 -6"/><rect class="pg-ln" x="46" y="{19 + i * 15}" width="{(62, 76, 70, 52)[i]}" height="6" rx="3"/></g>'
    logos = ''.join(logo(f, 22) for f in ('postgresql', 'fastapi', 'nextdotjs', 'docker'))
    t.append(mt('1 / 8 / 3 / 9', 'One laptop', '<div class="mx-col">' + svg('0 0 164 106', lap) + f'<div class="mx-logos">{logos}</div></div>', 'One laptop, one command, no GPU'))
    t.append(mt('3 / 6 / 4 / 7', 'A real turn', '<div class="mx-big sm"><b' + M('count', 560) + '>3.7</b><span>s</span></div>', 'a turn on average, 95% under 7.1 s'))
    t.append(mt('3 / 7 / 5 / 9', 'Arena', img('assets/ui/arena_ring@2x.png', 378), 'Arena: mocks, vivas and pitches test the goal'))
    dots = ''
    for i in range(24):
        x, y = (i % 8) * 20 + 8, (i // 8) * 18 + 8
        dots += f'<circle class="{"dt-good" if i < 18 else "dt-bad"}" cx="{x}" cy="{y}" r="7"/>'
    t.append(mt('4 / 6 / 5 / 7', 'Adobe’s cases', f'<div{M("place", 560)} class="mx-w">' + svg('0 0 160 52', dots) + '</div>', 'Adobe’s cases: 18 applied, 6 refused'))
    ap = ('<div class="mx-ap"><b>Plan for 5 hours a week</b><span class="mx-ok">Approve</span><span class="mx-no">Not now</span></div>')
    t.append(mt('5 / 6 / 6 / 8', 'The student decides', ap, 'Nothing moves until they tap. One tap undoes it.'))
    wv = ''.join(f'<rect class="{"mb-acc" if 6 <= i <= 13 else "mb-mute"}" x="{i * 8}" y="{24 - h}" width="5" height="{2 * h}" rx="2.5"/>'
                 for i, h in enumerate([3, 5, 8, 6, 11, 7, 14, 19, 12, 22, 16, 20, 10, 15, 8, 6, 9, 4, 6, 3]))
    t.append(mt('5 / 8 / 6 / 9', 'Voice', f'<div{M("place", 600)} class="mx-w">' + svg('0 0 160 48', wv) + '</div>', 'Voice: it asks, then answers'))
    return grid(*t, cls='bn-plx mx-grid')


def _a(title, body, track):
    return {'title': title, 'body': body, 'track': track, 'cls': 'bnt'}


BODIES = {T_ENG: engineering()}
CLS = {T_ENG: 'bnt'}
TRACK = {T_ENG: 'Engineering'}
AFTER = {T_SYS: [_a(T_PER, personal(), 'Personalisation'), _a(T_MAS, mastery(), 'Mastery'), _a(T_DAT, data(), 'Data')],
         T_ENG: [_a(T_PRO, product(), 'Product'), {**_a(T_DES, design(), 'Experience'), 'cls': 'bnt long-h1'}]}
BODIES[T_PLX] = plux()
CLS[T_PLX] = 'bnt'
