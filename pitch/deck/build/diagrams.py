"""Chalk diagrams (inline SVG) for the deck. Grammar: chalk = mechanism, solid tiles = evidence.
Classes come from deck.css: .chalkboard .ck .ck-lit .ck-mark .ck-soft .ck-faint .ck-need .ckt .ckl .ckw"""

MASCOT = 'assets/brand/mascot.svg'


def _svg(w, h, body):
    return f'<svg class="chalkboard" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid meet">{body}</svg>'


def _box(x, y, w, h, lines, cls='ck', tcls='ckt', sub=None, r=14):
    out = f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/>'
    lines = [lines] if isinstance(lines, str) else lines
    n = len(lines) + (len(sub) if sub else 0)
    lh = 32
    y0 = y + h / 2 - (n - 1) * lh / 2 + 9
    for i, t in enumerate(lines):
        out += f'<text class="{tcls}" x="{x + w / 2}" y="{y0 + i * lh}" text-anchor="middle">{t}</text>'
    for j, t in enumerate(sub or []):
        out += f'<text class="ckl" x="{x + w / 2}" y="{y0 + (len(lines) + j) * lh}" text-anchor="middle">{t}</text>'
    return out


def _arrow(x1, y1, x2, y2, cls='ck-soft'):
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    hx, hy = x2 - 16 * math.cos(a - 0.45), y2 - 16 * math.sin(a - 0.45)
    kx, ky = x2 - 16 * math.cos(a + 0.45), y2 - 16 * math.sin(a + 0.45)
    return (f'<line class="{cls}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>'
            f'<path class="{cls}" d="M{hx:.1f} {hy:.1f} L{x2} {y2} L{kx:.1f} {ky:.1f}"/>')


def _mascot(cx, cy, h):
    w = h * 0.86
    return f'<image href="{MASCOT}" x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}"/>'


def loop_svg():
    """Plan → Do → Prove → Adapt as a chalk ring around the mascot; Prove ringed amber."""
    cx, cy, R = 400, 330, 235
    nodes = [('Plan', 0, -1), ('Do', 1, 0), ('Prove', 0, 1), ('Adapt', -1, 0)]
    o = f'<circle class="ck-faint" cx="{cx}" cy="{cy}" r="{R}"/>'
    import math
    for i in range(4):  # arrows along the ring, clockwise, between nodes
        a1 = math.radians(-90 + i * 90 + 24)
        a2 = math.radians(-90 + i * 90 + 66)
        x1, y1 = cx + R * math.cos(a1), cy + R * math.sin(a1)
        x2, y2 = cx + R * math.cos(a2), cy + R * math.sin(a2)
        o += (f'<path class="ck-soft" d="M{x1:.1f} {y1:.1f} A{R} {R} 0 0 1 {x2:.1f} {y2:.1f}"/>')
        ah = a2 + math.radians(90)
        o += (f'<path class="ck-soft" d="M{x2 - 16 * math.cos(ah - 0.5):.1f} {y2 - 16 * math.sin(ah - 0.5):.1f} '
              f'L{x2:.1f} {y2:.1f} L{x2 - 16 * math.cos(ah + 0.5):.1f} {y2 - 16 * math.sin(ah + 0.5):.1f}"/>')
    for name, dx, dy in nodes:
        x, y = cx + dx * R, cy + dy * R
        cls = 'ck-mark' if name == 'Prove' else 'ck'
        o += f'<rect class="{cls}" x="{x - 92}" y="{y - 36}" width="184" height="72" rx="36" style="fill:#191918"/>'
        o += f'<text class="ckt big" x="{x}" y="{y + 12}" text-anchor="middle">{name}</text>'
    o += _mascot(cx, cy + 6, 250)
    return _svg(800, 640, o)


def transcript_svg():
    """Upload → Read (mascot) → Match → Confirm → Save."""
    o = ''
    xs = [5, 322, 639, 956, 1273]
    W, Y, H = 290, 140, 190
    heads = ['Upload', 'Read', 'Match', 'Confirm', 'Save']
    subs = [['PDF or photo', 'up to 15 MB'], ['the model copies only', 'what is printed'], ['code checks each row', 'against the catalogue'],
            ['the student fixes', 'or accepts each row'], ['confirmed rows only', 'the file is dropped']]
    for i, x in enumerate(xs):
        cls = 'ck-lit' if i == 4 else 'ck'
        o += f'<rect class="{cls}" x="{x}" y="{Y}" width="{W}" height="{H}" rx="18"/>'
        o += f'<text class="ckt big" x="{x + W / 2}" y="{Y + 62}" text-anchor="middle">{heads[i]}</text>'
        for j, s in enumerate(subs[i]):
            o += f'<text class="ckl" x="{x + W / 2}" y="{Y + 118 + j * 34}" text-anchor="middle" style="font-size:25px;fill:var(--chalk)">{s}</text>'
        if i < 4:
            o += _arrow(x + W + 12, Y + H / 2, xs[i + 1] - 12, Y + H / 2)
    o += _mascot(xs[1] + W / 2, 70, 130)
    # three matched rows over Match, one low-confidence row marked yellow
    for k, (cls, st) in enumerate([('ck-soft', ''), ('ck-soft', ''), ('ck', 'stroke:#f9f2ae;stroke-width:3px')]):
        o += f'<rect class="{cls}" x="{xs[2] + 40}" y="{30 + k * 34}" width="200" height="22" rx="6" style="fill:none;{st}"/>'
    o += f'<text class="ckl" x="{xs[2] + 250}" y="{118}" style="fill:#f9f2ae">unsure</text>'
    # the original file never reaches storage
    o += f'<path class="ck-faint" d="M{xs[0] + W / 2} {Y + H + 12} L{xs[0] + W / 2} {Y + H + 70} L{xs[4] + W / 2 - 40} {Y + H + 70}"/>'
    o += f'<text class="ckl" x="{(xs[0] + xs[4]) / 2 + 130}" y="{Y + H + 60}" text-anchor="middle" style="font-size:24px">the file stays in memory for the read, then it is closed. It is never stored.</text>'
    o += (f'<line class="ck-mark" x1="{xs[4] + W / 2 - 58}" y1="{Y + H + 52}" x2="{xs[4] + W / 2 - 22}" y2="{Y + H + 88}"/>'
          f'<line class="ck-mark" x1="{xs[4] + W / 2 - 22}" y1="{Y + H + 52}" x2="{xs[4] + W / 2 - 58}" y2="{Y + H + 88}"/>')
    return _svg(1560, 410, o)


def agent_svg():
    """Plux proposes → code checks → the student decides."""
    o = ''
    # Plux node
    o += '<circle class="ck" cx="190" cy="190" r="160"/>'
    o += _mascot(190, 165, 190)
    o += '<text class="ckt big" x="190" y="300" text-anchor="middle">Plux proposes</text>'
    o += '<text class="ckl" x="190" y="385" text-anchor="middle">talks, explains, calls 15 tools.</text>'
    o += '<text class="ckl" x="190" y="415" text-anchor="middle">never writes a grade, credit or plan</text>'
    o += _arrow(365, 190, 505, 190)
    # Code checks
    o += '<rect class="ck" x="520" y="20" width="560" height="340" rx="22"/>'
    o += '<text class="ckt big" x="800" y="78" text-anchor="middle">Code checks</text>'
    for i, (a, b) in enumerate([('Planner', 'every institute rule'), ('Mastery engine', 'what counts as proven'),
                                 ('Claim check', 'every number and course code')]):
        y = 110 + i * 80
        o += f'<rect class="{"ck-lit" if i == 2 else "ck-soft"}" x="550" y="{y}" width="500" height="64" rx="12"/>'
        o += f'<text class="ckt" x="574" y="{y + 30}">{a}</text><text class="ckl" x="574" y="{y + 54}">{b}</text>'
    o += _arrow(1095, 190, 1225, 190)
    # Student decides
    o += '<rect class="ck-mark" x="1240" y="70" width="340" height="240" rx="22"/>'
    o += '<text class="ckt big" x="1410" y="155" text-anchor="middle">You decide</text>'
    o += '<text class="ckl" x="1410" y="210" text-anchor="middle">small changes: undo</text>'
    o += '<text class="ckl" x="1410" y="242" text-anchor="middle">big changes: wait for a yes</text>'
    return _svg(1600, 430, o)


def planner_svg(rules):
    """Rule chips converge on the solver, then the verifier."""
    o = ''
    n = len(rules)
    for i, r in enumerate(rules):
        y = 20 + i * 62
        o += f'<rect class="ck-soft" x="10" y="{y}" width="330" height="48" rx="24"/>'
        o += f'<text class="ckt" x="175" y="{y + 33}" text-anchor="middle" style="font-size:22px">{r}</text>'
        o += f'<path class="ck-faint" d="M342 {y + 24} C 420 {y + 24}, 420 290, 480 290" style="stroke-dasharray:none"/>'
    o += _box(480, 220, 230, 140, 'Solver', 'ck', sub=['CP-SAT'])
    o += _arrow(715, 290, 790, 290)
    o += _box(800, 220, 230, 140, 'Verifier', 'ck-lit', sub=['re-checks the plan'])
    return _svg(1040, n * 62 + 30, o)


def split_svg():
    """A44: the worked share calculation, written as chalk arithmetic."""
    rows = [('Normal course day, Balanced', '60'), ('CPI 6.0 is below the target of 7.0', '+6'), ('CPI is 1.0 below target', '+10'),
            ('Latest SPI is 0.5 below overall CPI', '+2.5'), ('4 of 10 course skills show fresh evidence at 0.50 mastery', '+4')]
    o = ''
    for i, (a, b) in enumerate(rows):
        y = 60 + i * 74
        o += f'<text class="ckt" x="20" y="{y}">{a}</text><text class="ckt big" x="1080" y="{y + 2}" text-anchor="end">{b}</text>'
    y = 60 + len(rows) * 74 - 30
    o += f'<line class="ck" x1="760" y1="{y}" x2="1090" y2="{y}"/>'
    o += f'<text class="ckt" x="20" y="{y + 60}">Coursework share of flexible time</text>'
    o += f'<text class="ckt big" x="1080" y="{y + 62}" text-anchor="end" style="fill:#d8a25e">82.5%</text>'
    o += f'<text class="ckl" x="20" y="{y + 108}">goal share is what is left: 17.5%</text>'
    return _svg(1100, y + 130, o)


def lapse_svg():
    """A45: Proven → Advanced proven, and the lapse path."""
    o = ''
    # top: strengthen
    o += _box(20, 40, 260, 110, 'Proven', 'ck-lit')
    o += _arrow(290, 95, 430, 95)
    o += '<text class="ckl" x="360" y="70" text-anchor="middle">hard band</text>'
    o += _box(440, 40, 520, 110, 'Advanced proven', 'ck-mark', sub=['90% sure at the hard band'])
    o += '<text class="ckl" x="980" y="80">+ two distinct hard, unaided passes</text>'
    o += '<text class="ckl" x="980" y="114">+ at least one of them timed</text>'
    o += '<text class="ckl" x="980" y="148">(an in-time mock counts)</text>'
    # bottom: lapse
    y = 250
    steps = [('Review due', 'ck'), ('First miss', 'ck'), ('At risk', 'ck-mark'), ('Follow-up', 'ck')]
    for i, (s, c) in enumerate(steps):
        x = 20 + i * 330
        o += _box(x, y, 260, 100, s, c)
        if i < 3:
            o += _arrow(x + 270, y + 50, x + 320, y + 50)
    fx = 20 + 3 * 330 + 130
    o += _arrow(fx - 60, y + 110, fx - 260, y + 210, 'ck-soft')
    o += _arrow(fx + 60, y + 110, fx + 200, y + 210, 'ck-soft')
    o += _box(fx - 520, y + 220, 380, 90, 'Unaided pass', 'ck-lit', sub=['the proof stays'])
    o += _box(fx + 120, y + 220, 300, 90, 'Second miss', 'ck', sub=['back to practice'])
    return _svg(1600, y + 330, o)


def boundary_svg(model_items, code_items):
    """A29: what the model may do vs what only code may do, split by a chalk wall."""
    o = _mascot(140, 110, 170)
    o += '<text class="ckt big" x="140" y="250" text-anchor="middle">The model</text>'
    for i, t in enumerate(model_items):
        o += f'<text class="ckt" x="300" y="{80 + i * 70}">{t}</text>'
    o += '<line class="ck" x1="760" y1="30" x2="760" y2="460" style="stroke-width:4px"/>'
    o += '<text class="ckl" x="760" y="500" text-anchor="middle">proposals cross only through tools</text>'
    o += '<text class="ckt big" x="820" y="60">Only code</text>'
    for i, t in enumerate(code_items):
        y = 100 + i * 62
        o += f'<rect class="ck-lit" x="820" y="{y}" width="560" height="48" rx="10"/>'
        o += f'<text class="ckt" x="845" y="{y + 33}">{t}</text>'
    return _svg(1400, 520, o)


def engine_svg():
    """Four nested loops around the mascot: every answer, every proof, every week, every semester."""
    cx, cy = 340, 340
    rings = [(120, 'Every answer', 'ck-lit2', 'seconds'), (180, 'Every proof', 'ck-pis', 'days'),
             (245, 'Every week', 'ck-soft2', 'week'), (310, 'Every semester', 'ck-faint2', 'term')]
    o = ''
    for r, lab, cls, _ in reversed(rings):
        o += f'<circle class="{cls}" cx="{cx}" cy="{cy}" r="{r}"/>'
        # direction tick on the right of each ring
        o += f'<path class="{cls} head" d="M{cx + r - 11} {cy - 6} L{cx + r} {cy + 8} L{cx + r + 11} {cy - 6}"/>'
    for r, lab, cls, _ in rings:
        w = 22 + len(lab) * 13
        o += (f'<rect class="ring-pill {cls}" x="{cx - w / 2}" y="{cy - r - 19}" width="{w}" height="38" rx="19"/>'
              f'<text class="ring-lab {cls}" x="{cx}" y="{cy - r + 8}" text-anchor="middle">{lab}</text>')
    o += _mascot(cx, cy + 6, 150)
    return _svg(680, 680, o)
