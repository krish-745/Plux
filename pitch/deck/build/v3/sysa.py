"""v3 Lane A (sysa): the system, the Then era and the Next era (the Darkroom).
Then = chalk on slate. Next = near-black, lit only by the product's ASCII toner: what isn't built yet is drawn
mid-Develop (Develop.tsx frozen part-way: ordered-dither cells still covering the ink, clearing outward)."""
import math
import samples as SMP

BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]
RAMP = '@%#*+=-:·. '


def develop(uid, x, y, w, h, p, origin=(0.5, 0.5), cw=10, chh=15, fs=13, spread=1.6, keep=(), kick=4.5, taper=0.0, fade=0.0):
    """The product's Develop move, frozen at progress p (0 = all toner, 1 = all ink).
    Same maths as Develop.tsx: each cell's moment = 0.62 * distance from the origin + 0.38 * a 4x4 Bayer threshold;
    a cell still to develop shows a ramp glyph, denser the further it has to go.
    Returns (mask, glyphs). Cells overlapping a `keep` rect (x0, y0, x1, y1) are left clear, so words stay crisp."""
    cols, rows = math.ceil(w / cw), math.ceil(h / chh)
    ox, oy = origin
    black, gl = [], []
    for j in range(rows):
        for i in range(cols):
            dx, dy = (i + .5) / cols - ox, (j + .5) / rows - oy
            radial = min(1, math.hypot(dx, dy * 0.8) * spread)
            at = radial * .62 + BAYER[(j % 4) * 4 + (i % 4)] / 16 * .38 - taper * abs((j + .5) / rows - .5) * 2
            left = at - p
            if left <= 0:
                continue
            cx, cy = x + i * cw, y + j * chh
            if any(cx + cw > k[0] and cx < k[2] and cy + chh > k[1] and cy < k[3] for k in keep):
                continue
            e = 1.0
            if fade:   # soft edges: thin out toward the field's border so it reads as a cloud, not a frame
                d = math.hypot((i + .5) / cols - .5, (j + .5) / rows - .5) * 2     # 0 centre → 1 on the inscribed ellipse
                e = max(0, min(1, (1 - d) / fade))
                if e <= 0 or BAYER[((j + 1) % 4) * 4 + ((i + 2) % 4)] / 16 >= e:
                    continue
            ch = RAMP[min(len(RAMP) - 1, int((1 - min(1, left * kick)) * (len(RAMP) - 1)))]
            if ch.strip() and ch not in '.·':
                black.append(f'<rect x="{cx}" y="{cy}" width="{cw}" height="{chh}"/>')
            if ch.strip():
                a = (.22 + min(1, left * kick * .9) * .5) * (.4 + .6 * e)
                gl.append(f'<text x="{cx + cw / 2:.1f}" y="{cy + chh / 2 + fs * .36:.1f}" style="opacity:{a:.2f}">{ch}</text>')
    mask = (f'<mask id="{uid}" maskUnits="userSpaceOnUse" x="{x - 2}" y="{y - 40}" width="{w + 4}" height="{h + 80}">'
            f'<rect x="{x - 2}" y="{y - 40}" width="{w + 4}" height="{h + 80}" fill="#fff"/><g fill="#000">{"".join(black)}</g></mask>')
    return mask, f'<g class="toner" style="font-size:{fs}px">{"".join(gl)}</g>'


def develop_in(x, y, w, h, origin=(0.5, 0.5), spread=1.6, T=620, cw=10, chh=15, fs=13):
    """Present mode only: a cover of toner cells over (x, y, w, h) that clears in the product's Develop order
    (0.62 distance from origin + 0.38 Bayer, over T ms). CSS runs it when its group gets .m-shown; it ends fully clear,
    so the last frame is the static design. Hidden outside present mode."""
    cols, rows = math.ceil(w / cw), math.ceil(h / chh)
    ox, oy = origin
    o = []
    for j in range(rows):
        for i in range(cols):
            dx, dy = (i + .5) / cols - ox, (j + .5) / rows - oy
            at = min(1, math.hypot(dx, dy * 0.8) * spread) * .62 + BAYER[(j % 4) * 4 + (i % 4)] / 16 * .38
            ch = RAMP[max(0, min(6, int((1 - at) * 6)))]
            cx, cy = x + i * cw, y + j * chh
            o.append(f'<g class="cc" style="--t:{at * T:.0f}ms"><rect x="{cx}" y="{cy}" width="{cw}" height="{chh}"/>'
                     f'<text x="{cx + cw / 2:.1f}" y="{cy + chh / 2 + fs * .36:.1f}">{ch}</text></g>')
    return f'<g class="cover" style="font-size:{fs}px">{"".join(o)}</g>'


BODIES, TITLES, CLS = {}, {}, {}

# ─────────────────────────── Slide 3 · the frayed sheaf (Then, chalk) ───────────────────────────
# 92 students, 92 chalk strands, one per study plan. They set off together as one tight sheaf; 64 of them snap
# somewhere along the way and hang, a little chalk dust under each; 28 run on to the right edge.
# No axis: where a strand breaks is not data, only that it breaks.
import random


def _smooth(pts):
    """Catmull-Rom through the points, as cubic Beziers (a hand-drawn line, not a polyline)."""
    d = f'M{pts[0][0]:.1f} {pts[0][1]:.1f}'
    for i in range(len(pts) - 1):
        p0, p1, p2 = pts[i - 1] if i else pts[i], pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        d += (f' C{p1[0] + (p2[0] - p0[0]) / 6:.1f} {p1[1] + (p2[1] - p0[1]) / 6:.1f}'
              f' {p2[0] - (p3[0] - p1[0]) / 6:.1f} {p2[1] - (p3[1] - p1[1]) / 6:.1f} {p2[0]:.1f} {p2[1]:.1f}')
    return d


def _sheaf():
    rng = random.Random(5709)
    N, KEEP, XE, CY = 92, 28, 1330, 150
    keep = set(rng.sample(range(N), KEEP))
    order = sorted(keep)
    rank = {k: j for j, k in enumerate(order)}
    ss = lambda a, b, x: 0 if x <= a else 1 if x >= b else ((x - a) / (b - a)) ** 2 * (3 - 2 * (x - a) / (b - a))
    def y(i, x):
        u = i / (N - 1) - .5
        w = 2.2 * math.sin(x / 97 + i * 1.7) + 1.4 * math.sin(x / 41 + i * .9)
        if i in rank:                                               # the ones still going pull into a tighter rope
            b = ss(120, 820, x)
            return CY + (1 - b) * u * 168 + b * (rank[i] / (KEEP - 1) - .5) * 92 + w
        return CY + u * 168 * (1 - .35 * ss(120, 900, x)) + w
    peels = sorted(440 + 800 * (k + rng.uniform(-.4, .4)) / 63 for k in range(64))
    rng.shuffle(peels)
    strands, dust, pi = [], [], 0
    for i in range(N):
        if i in keep:
            end = XE + rng.uniform(-20, 6)
            xs = list(range(0, int(end), 40)) + [end]
            strands.append(f'<path class="kp" d="{_smooth([(x, y(i, x)) for x in xs])}"/>')
            continue
        px = peels[pi]; pi += 1                                      # where this plan let go: it drops out of the rope
        xs = list(range(0, int(px), 40)) + [px]
        pts = [(x, y(i, x)) for x in xs]
        fall, run = rng.uniform(150, 300), rng.uniform(40, 100)
        y0 = pts[-1][1]
        for t in (.25, .5, .75, 1):
            pts.append((px + run * (1 - (1 - t) ** 2), y0 + fall * t ** 1.6))
        ex, ey = pts[-1]
        pts.append((ex - rng.uniform(4, 12), ey + rng.uniform(8, 16)))   # a small curl where it lands
        strands.append(f'<path d="{_smooth(pts)}"/>')
        for _ in range(rng.randint(2, 4)):
            dust.append(f'<circle cx="{ex + rng.uniform(-16, 12):.1f}" cy="{ey + rng.uniform(22, 50):.1f}" r="{rng.uniform(.9, 1.9):.1f}"/>')
    sheaf = f'<g class="sheaf" data-m="fade"><g class="st">{"".join(strands)}</g><g class="du">{"".join(dust)}</g></g>'
    lab = (f'<text class="hn" data-m="fade" data-d="500" x="0" y="{CY - 104}">92 students, 92 plans</text>'
           f'<g class="run" data-step="1" data-m="fade"></g>'
           f'<text class="hn big" data-step="1" data-m="rise" data-d="1700" x="0" y="{CY + 196}">64</text>'
           f'<text class="hn big" data-step="1" data-m="rise" data-d="1760" x="0" y="{CY + 254}">dropped it</text>'
           f'<text class="hn" data-step="1" data-m="rise" data-d="1950" x="{XE + 40}" y="{CY + 14}">28 kept going</text>'
           f'<text class="hq3" data-step="2" data-m="fade" style="--t:2950ms" x="1696" y="{CY + 250}" text-anchor="end">“I’m hoping</text>'
           f'<text class="hq3" data-step="2" data-m="fade" style="--t:3550ms" x="1696" y="{CY + 316}" text-anchor="end">for the best.”</text>'
           f'<text class="hw3" data-step="2" data-m="fade" data-d="3200" x="1696" y="{CY + 362}" text-anchor="end">a third-year student, on placement prep</text>')
    return f'<svg class="sheaf3 chalk" viewBox="0 0 1696 560" width="1696" height="560">{sheaf}{lab}</svg>'


S3_DOC = """Beats. Arrival: 92 strands set off together, one tight sheaf, and stop short of the first break.
Click 1: the sheaf runs on; 64 strands snap and hang, 28 reach the right edge; the counts land.
Then, once both counts have landed: one student's words, and the interview echo."""
BODIES['64 of 92 survey respondents dropped a study plan.'] = (
    '<div class="s3">' + _sheaf() +
    '<div class="s3-foot">'
    '<div class="s3-int" data-step="2" data-m="rise" data-d="3600"><span class="lab">And in 30 interviews</span>'
    '<div class="hand s3-seq"><b>27</b> made a plan <i>→</i> <b>21</b> dropped it <i>→</i> <b>17</b> started over</div></div>'
    '</div></div>')
CLS['64 of 92 survey respondents dropped a study plan.'] = 'sysa'


# ─────────────────────────── Slide 20 · three limits on three lines (Next, darkroom) ───────────────────────────
# Each limit is one mark on a line, read against its yardstick. Better is always to the right. The fix leaves
# Plux's mark as a dashed line (not built yet) and lands in a sentence that is still developing.
AX0, AX1 = 700, 1110                                   # the axis: worse → better, left to right, said on every axis
LL = lambda v: AX0 + (0.56 - v) / 0.04 * (AX1 - AX0)    # log loss, 0.56 (worse) → 0.52 (better)
PC = lambda v: AX0 + v / 100 * (AX1 - AX0)              # % fields read right, 0 → 100
ROWS = [
    ('Cold start', 'Day one is a guess.', 'how wrong first guesses are (log loss)',
     (LL(0.539), 'Plux', '0.539'), (LL(0.540), 'guessing the average', '0.540'), ('A short placement check', 'before the first plan.')),
    ('Forgetting', 'Some students barely forget.', 'how wrong recall guesses are (log loss)',
     (LL(0.551), 'Plux', '0.551'), (LL(0.544), 'guessing the average', '0.544'), ('A nightly guard refuses', 'weights that switch', 'forgetting off.')),
    ('Transcripts', 'Blurry photos break reading.', 'fields read right from the photo',
     (PC(27.5), 'blurred', '27.5%'), (PC(100), 'clean', '100%'), ('Ask the student to', 'retake the photo', 'instead of guessing.')),
]


def _limits():
    """Beats, one limit per beat (arrival, click 1, click 2): the row's words rise; Plux's dot sets off from the
    'worse' end and stops where it measured; its yardstick is already there; then the fix develops out of the toner
    and stops part-way, still developing."""
    o = []
    fx0 = 1270
    for k, (kick, head, what, (px, pl, pv), (yx, yl, yv), fix) in enumerate(ROWS):
        ry = 70 + k * 220
        ay = ry + 60                                          # the axis
        b0 = 520 if k == 0 else 0                             # row 1 arrives after the era seam
        st = f'data-step="{k}"'
        o.append(f'<g {st} data-m="rise"><text class="lbl-eyebrow" x="0" y="{ry + 6}">{kick}</text>'
                 f'<text class="hd" x="0" y="{ry + 60}">{head}</text>'
                 f'<text class="lbl-caption" x="0" y="{ry + 98}">{what}</text></g>')
        bad = px < yx - 2                                     # Plux is on the worse side of its yardstick: the gap is brick
        o.append(f'<g {st} data-m="fade" data-d="120"><path class="axis" d="M{AX0} {ay}H{AX1}"/>'
                 f'<text class="end" x="{AX0 - 16}" y="{ay + 6}" text-anchor="end">worse</text>'
                 f'<text class="end" x="{AX1 + 16}" y="{ay + 6}">better</text>'
                 f'<path class="yard" d="M{yx:.1f} {ay - 18}V{ay + 18}"/>'
                 f'<text class="yl" x="{yx:.1f}" y="{ay + 50}" text-anchor="middle">{yl} <tspan class="v">{yv}</tspan></text></g>')
        o.append(f'<g {st} data-m="fade" data-d="300" class="dotg" style="--from:{AX0 - px:.0f}px;--b:{b0 + 300}ms">'
                 + (f'<path class="gapbad" d="M{px + 12:.1f} {ay}H{yx - 4:.1f}"/>' if bad else '') +
                 f'<circle class="us" cx="{px:.1f}" cy="{ay}" r="11"/>'
                 f'<text class="ul" x="{px:.1f}" y="{ay - 28}" text-anchor="middle">{pl} <tspan class="v">{pv}</tspan></text></g>')
        o.append(f'<g {st} data-m="fade" data-d="1150"><path class="fixline" d="M{AX1 + 96} {ay}H{fx0 - 30}"/>'
                 f'<path class="fixhead" d="M{fx0 - 38} {ay - 7}l8 7l-8 7"/></g>')
        lh = 34
        top = ay + 8 - (len(fix) - 1) * lh / 2           # centre the lines on the axis
        keep = [(fx0 - 4, top - 30 + n * lh, fx0 + len(t) * 13.4 + 10, top + 12 + n * lh) for n, t in enumerate(fix)]
        # still developing: a small patch of toner at the sentence's tail, where the develop front has not passed
        n = len(fix) - 1
        ex = fx0 + len(fix[n]) * 13.4
        glyphs = ''   # the static toner tail read as dirt at 12 px; the fix still develops in, in present mode
        cover = develop_in(fx0 - 6, top - 64, max(len(t) for t in fix) * 13.4 + 40, len(fix) * lh + 52, origin=(0.0, 0.45), spread=1.0, T=700)
        o.append(f'<g {st} data-m="fade" data-d="1250" class="fixg" style="--b:{b0 + 1250}ms"><text class="lbl-eyebrow" x="{fx0}" y="{top - 44}">Our fix</text>'
                 + ''.join(f'<text class="ft" x="{fx0}" y="{top + i * lh}">{t}</text>' for i, t in enumerate(fix)) + glyphs + cover + '</g>')
    return f'<svg class="lim" viewBox="0 0 1700 700" width="1700" height="700">' + ''.join(o) + '</svg>'


BODIES['Three things Plux still gets wrong, and our fix for each.'] = '<div class="s20">' + _limits() + '</div>'
CLS['Three things Plux still gets wrong, and our fix for each.'] = 'sysa'
SKIP = {'Three things Plux still gets wrong, and our fix for each.'}   # out of the main deck (team's call); A34 lists every limit. Delete this line to bring it back


# ─────────────────────────── North star roll-up (closing slide 21, and A8 deeper) ───────────────────────────
def star(cx, cy, r, cls='star'):
    k = r * .22
    return (f'<path class="{cls}" d="M{cx} {cy - r} Q{cx + k} {cy - k} {cx + r} {cy} Q{cx + k} {cy + k} {cx} {cy + r} '
            f'Q{cx - k} {cy + k} {cx - r} {cy} Q{cx - k} {cy - k} {cx} {cy - r} Z"/>')


MEASURES = [  # name, what it counts, evidence so far, built?
    ('Proofs that hold', 'proven skills still right on the next fresh check', 'About 90% right on questions they’d never seen (a public course’s data)', True),
    ('Plans that fit', 'plans valid against every institute rule', '100% of 169 synthetic test plans follow every rule', True),
    ('Plans kept', 'weeks the student finished the one next step', 'Measured once students use it', False),
]


def _wrap(t, n):
    out, line = [], ''
    for w in t.split():
        if line and len(line) + 1 + len(w) > n:
            out.append(line); line = w
        else:
            line = (line + ' ' + w).strip()
    return out + [line]


def _rollup(deep=False):
    """The north star, fed by three measures, fed by the product. Closing slide: Plux (the mascot) underneath.
    A8: one level deeper, the parts of Plux that feed each measure. The measure not yet measurable is still developing.
    Closing beats: arrival = the north star, set down; click 1 = Plux, and the three measures it produces;
    click 2 = the measures feed up into the star; click 3 = "Now, the demo." beside Plux, the handoff."""
    W = 1696
    xs = [W / 2 - 540, W / 2, W / 2 + 540]
    o = []
    A = (lambda **kw: '') if deep else (lambda **kw: ' ' + ' '.join(f'data-{k}="{v}"' for k, v in kw.items()))
    if deep:
        sy, cap, l0, my, H = 46, 104, 128, 262, 640
    else:
        sy, cap, l0, my, H = 266, 326, 352, 492, 790
        o.append(f'<text class="lbl-eyebrow"{A(m="fade")} x="{W / 2}" y="16" text-anchor="middle">Our north star</text>'
                 f'<text class="ns"{A(m="rise")} x="{W / 2}" y="92" text-anchor="middle">Every student knows their next step</text>'
                 f'<text class="ns"{A(m="rise")} x="{W / 2}" y="164" text-anchor="middle">and can prove they’re getting there.</text>')
    o.append(f'<g class="starg"{A(m="mark", d=600)}>{star(W / 2, sy, 30)}</g>')
    o.append(f'<text class="nsm"{A(m="fade", d=800)} x="{W / 2}" y="{cap}" text-anchor="middle">Measured as readiness gained per student per week</text>')
    lines_y, feeds, blocks = [], [], []
    for i, (name, what, ev, built) in enumerate(MEASURES):
        x = xs[i]
        # drawn from the measure up to the star: the measure feeds the goal
        feeds.append(f'<path class="link{"" if built else " dev"}" d="M{x} {my - 58} L{W / 2} {l0}"/>')
        # the closing hands off to the demo: names only (the numbers were already shown on S6 and S16); A8 keeps them
        rows = [('mn', name)] + ([('mw', t) for t in _wrap(what, 34)] if deep else []) + ([('me', ev)] if deep or not built else [])
        y, keep, body = my, [], f'<circle class="mnode{"" if built else " dev"}" cx="{x}" cy="{my - 50}" r="6"/>'
        for k, (c, t) in enumerate(rows):
            if k:
                y += 46 if (c == 'me' and deep) else (40 if c == 'me' else 32)
            fs = {'mn': 36, 'mw': 22, 'me': 22}[c]
            wpx = len(t) * fs * (0.56 if c == 'mn' else 0.5)
            keep.append((x - wpx / 2 - 14, y - fs, x + wpx / 2 + 14, y + 10))
            body += f'<text class="{c}" x="{x}" y="{y}" text-anchor="middle">{t}</text>'
        lines_y.append(y)
        if built:
            blocks.append(f'<g{A(step=1, m="rise", d=520 + i * 90)}>{body}</g>')
        else:   # not measurable yet: the block develops out of the toner and stops part-way
            top, bot = my - 44, y + 24
            _, gl = develop(f'sysa-ns{i}{"d" if deep else "c"}', x - 290, top - 34, 580, bot - top + 68, .3, origin=(0.5, 0.5),
                            spread=1.0, keep=keep, kick=3.2, fade=.45)
            cover = '' if deep else develop_in(x - 250, top - 14, 500, bot - top + 28, origin=(0.5, 0.5), spread=1.3, T=700)
            blocks.append(f'<g class="fixg"{A(step=1, m="fade", d=720)} style="--b:720ms">{body}{gl}{cover}</g>')
    o.append(f'<g{A(step=2, m="draw")}>{"".join(feeds)}</g>')
    o += blocks
    mb = max(lines_y)
    if deep:
        FEED = [('The proof rule', 'two clean passes, then one unseen question, alone'),
                ('The planner and its checker', 'every institute rule, then the student’s free hours'),
                ('Today', 'one next step that fits tonight’s free time')]
        fy = mb + 150
        for i, (t, d) in enumerate(FEED):
            x = xs[i]
            o.append(f'<path class="link feed" d="M{x} {fy - 50} L{x} {mb + 30}"/>'
                     f'<text class="fdk" x="{x}" y="{fy}" text-anchor="middle">{t}</text>')
            for k, dl in enumerate(_wrap(d, 34)):
                o.append(f'<text class="fd" x="{x}" y="{fy + 38 + k * 30}" text-anchor="middle">{dl}</text>')
        o.append(f'<text class="lbl-eyebrow" x="0" y="{sy + 8}">Goal</text><text class="lbl-eyebrow" x="0" y="{my}">Measures</text>'
                 f'<text class="lbl-eyebrow" x="0" y="{fy}">In Plux today</text>')
    else:   # Plux, under all three: every measure comes out of the product (drawn from the mascot upward)
        ups = ''.join(f'<path class="link up{"" if MEASURES[i][3] else " dev"}" d="M{W / 2 + (i - 1) * 40} {H - 148} L{x} {mb + 30}"/>'
                      for i, x in enumerate(xs))
        o.append(f'<g{A(step=1, m="draw", d=200)}>{ups}</g>')
    svg = f'<svg class="roll" viewBox="0 0 {W} {H}" width="{W}" height="{H}">{"".join(o)}</svg>'
    m = '' if deep else (f'<img class="ns-m" data-step="1" data-m="place" src="assets/brand/mascot.svg" alt="" style="top:{H - 144}px">'
                         f'<div class="ns-demo" data-step="3" data-m="rise" style="top:{H - 104}px">Now, the demo.</div>')
    return f'<div class="rollw{" deep" if deep else ""}">{svg}{m}</div>'


def _close():
    """Closing slide, left to right: the north star in words (left), splitting into its three measures (right), each
    with its number today and the real part of Plux behind it. Last beat, bottom-left: Plux hands over to the demo."""
    dots = ''.join(f'<i class="{"on" if k < 9 else ""}"></i>' for k in range(10))
    chk = '<span class="a8-chk">' + ''.join(f'<em>{t}</em>' for t in ('Credits', 'Prerequisites', 'Slots', 'Contact hours')) + '</span>'
    rows = [('Proofs that hold', '<small>About</small>90%', f'<div class="a8-dots">{dots}</div>', 'right on questions they’d never seen after a proof, in a public course’s data, 1,261 students',
             '<img class="cl-card" src="assets/ui/cards/recursion-proven@2x.png" alt="">', True),
            ('Plans that fit', '100%', '<div class="a8-bar"><b></b></div>', 'of 169 synthetic test plans follow every institute rule, including the contact-hour cap', chk, True),
            ('Plans kept', 'Next', '<div class="a8-bar dev"><b></b></div>', 'weeks a student finishes their next step. Measured once Plux is in use.',
             '<img class="cl-today" src="assets/ui/today_time@2x.png" alt="">', False)]
    rr = ''.join(f'<div class="cl-r{"" if b else " dev"}" data-m="rise" data-d="{620 + i * 110}"><div class="cl-o">{o}</div>'
                 f'<div class="cl-t"><p class="cl-n">{n}</p><div class="cl-v"><b>{v}</b>{vis}</div><p class="cl-c">{c}</p></div></div>'
                 for i, (n, v, vis, c, o, b) in enumerate(rows))
    br = ('<svg class="cl-br" viewBox="0 0 120 600" preserveAspectRatio="none" data-m="fade" data-d="480">'
          '<path d="M0 300 H60 M60 100 V500 M60 100 H120 M60 300 H120 M60 500 H120"/></svg>')
    left = ('<div class="cl-l"><div class="cl-k" data-m="rise"><span class="cl-pill"><img class="cl-mascot" src="assets/brand/mascot-tight.svg" alt=""><b>Plux’s north star</b></span></div>'
            '<h2 class="cl-ns" data-m="words" data-d="120">Every student knows their next step and can prove they’re getting there.</h2>'
            '<p class="cl-m" data-m="fade" data-d="700">Measured as readiness gained per student, per week.</p>'
            '</div>')
    return f'<div class="cl">{left}{br}<div class="cl-rs">{rr}</div></div>'


CLOSE_BODY = ('<div class="sysa s21 s21b">' + _close() + '</div>'
              '<script>document.currentScript.closest("section").classList.add("seam-up")</script>')


def _north():
    """A8, the measurement tree. Top: the north star, in words, and how it is measured. A bracket splits it into
    three measures, each with its number today and a picture of it. Under a rule: the part of Plux that moves each
    measure, shown with the real product (a proven card, the planner's checks, Today's time chips)."""
    W = 1696
    cx = [260, 848, 1436]
    br = (f'<path class="a8-br" data-m="draw" data-d="300" d="M{W / 2} 0 V34 M{cx[0]} 70 V34 H{cx[2]} V70 M{cx[1]} 34 V70"/>')
    dots = ''.join(f'<i class="{"on" if k < 9 else ""}"></i>' for k in range(10))
    vis = [f'<div class="a8-dots" data-m="place" data-d="520">{dots}</div>',
           '<div class="a8-bar" data-m="grow" data-d="600"><b></b></div>',
           '<div class="a8-bar dev"><b></b></div>']
    big = ['About 90%', '100%', 'Next']
    cap = ['right on questions they’d never seen after a proof, in a public course’s data, 1,261 students',
           'of 169 synthetic test plans follow every institute rule, including the contact-hour cap',
           'weeks a student finishes the one next step. Measured once students use it.']
    feed_img = ['<img src="assets/ui/cards/recursion-proven@2x.png" alt="" style="height:132px">',
                '<span class="a8-chk">' + ''.join(f'<em>{t}</em>' for t in ('Credits', 'Prerequisites', 'Slots', 'Contact hours')) + '</span>',
                '<img src="assets/ui/today_time@2x.png" alt="" style="width:330px">']
    feed = [('The proof rule', 'Two clean passes, then one unseen question, alone.'),
            ('The planner and its checker', 'Every institute rule first, then the free hours.'),
            ('Today', 'One next step that fits tonight’s free time.')]
    cols = ''
    for i, (name, _, _, built) in enumerate(MEASURES):
        cols += (f'<div class="a8-c{"" if built else " dev"}" data-m="rise" data-d="{420 + i * 90}">'
                 f'<p class="a8-mn">{name}</p><p class="a8-big">{big[i]}</p><p class="a8-cap">{cap[i]}</p>{vis[i]}'
                 f'<div class="a8-feed"><div class="a8-fi">{feed_img[i]}</div><div><p class="a8-ft">{feed[i][0]}</p>'
                 f'<p class="a8-fd">{feed[i][1]}</p></div></div></div>')
    top = (f'<div class="a8-top" data-m="rise"><svg class="a8-star" viewBox="-40 -40 80 80">{star(0, 0, 34)}</svg>'
           '<div><p class="lbl-eyebrow">Our north star</p>'
           '<p class="a8-ns">Every student knows their next step and can prove they’re getting there.</p>'
           '<p class="a8-m">Measured as readiness gained per student, per week</p></div></div>')
    return (f'<div class="a8n">{top}<svg class="a8-brs" viewBox="0 0 {W} 70" preserveAspectRatio="none">{br}</svg>'
            f'<div class="a8-cols">{cols}</div><p class="a8-feedl lbl-eyebrow">In Plux today</p></div>')


BODIES['One north star, three measures under it.'] = _north()
CLS['One north star, three measures under it.'] = 'sysa'


# ─────────────────────────── A2 · who answered: the same 92 students, sorted three ways ───────────────────────────
SURVEY = [
    ('Year', [('1st', 15, 'lo'), ('2nd', 33, 'hi'), ('3rd', 36, 'hi'), ('4th', 6, 'lo'), ('not given', 2, 'mute')]),
    ('Programme', [('Computer science', 31), ('Chemical', 17), ('AI and data science', 10), ('Electronics', 9), ('Electrical', 5), ('Other', 20, 'mute')]),
    ('Main goal', [('Software', 29), ('AI, ML, data', 19), ('Undecided', 10), ('Quant, finance', 7), ('Product, MBA', 7), ('Government', 5), ('Core', 5), ('Other', 10, 'mute')]),
]


def _who(data=None, pitch=228, H=700, extra=''):
    U, G = 24, 16            # one square per student (two rows deep), gap between groups
    o = []
    for r, (lab, groups) in enumerate(data or SURVEY):
        y = 30 + r * pitch
        top, bot = y + 64, y + 64 + 2 * U
        o.append(f'<text class="rl" x="0" y="{top + U + 8}">{lab}</text>')
        x = 250
        tiers = {0: -1e9, 1: -1e9, 2: -1e9, 3: -1e9}   # right edge used so far: above, below, above-far, below-far
        for gi, g in enumerate(groups):
            name, n = g[0], g[1]
            tone = g[2] if len(g) > 2 else ''
            mute = tone == 'mute'
            cols = math.ceil(n / 2)
            for k in range(n):
                cx, cy = x + (k // 2) * U, top + (k % 2) * U
                o.append(f'<rect class="sq {tone}" x="{cx:.1f}" y="{cy:.1f}" width="{U - 4}" height="{U - 4}" rx="3"/>')
            est = 11 * (len(name) + len(str(n)) + 1) + 6
            t = next(t for t in (0, 1, 2, 3) if x >= tiers[t] + 18)
            tiers[t] = x + est
            ty = {0: top - 16, 1: bot + 30, 2: top - 48, 3: bot + 62}[t]
            o.append(f'<text class="gn{" m" if mute or tone == "lo" else ""}" x="{x:.1f}" y="{ty}"><tspan class="gv">{n}</tspan> {name}</text>')
            if t == 2:
                o.append(f'<path class="tick" d="M{x + 1:.1f} {ty + 9}V{top - 6}"/>')
            if t == 3:
                o.append(f'<path class="tick" d="M{x + 1:.1f} {bot + 2}V{ty - 20}"/>')
            x += cols * U + G
    return f'<svg class="who" viewBox="0 0 1696 {H}" width="1696" height="{H}">{"".join(o)}{extra}</svg>'


BODIES['Survey: who answered.'] = '<div class="a2">' + _who() + '<div class="a2-k">Each square is one student. The same 92, sorted three ways.</div></div>'
TITLES['Survey: who answered.'] = '92 students answered, most in their second or third year.'
CLS['Survey: who answered.'] = 'sysa'


# ─────────────────────────── Slide 2 · three tracks (Then, chalk) ───────────────────────────
# Each branch is a track: eight semesters of sleepers, laid straight up the board. The student stands on it, at
# their semester. What they want sits off the track, as the real Plux card for one skill the goal needs (never
# redrawn: the 'new' state is chalk on black). A chalk line leaves the track for it and stops: no course goes there.
STUDENTS = [  # id, branch, semester, goal word, card skill (all synthetic profiles)
    ('N01', 'Mechanical', 3, 'software', 'search_trees'),
    ('C011', 'Economics', 6, 'quant', 'probability'),
    ('S037', 'Computer science', 3, 'a startup', 'pitching'),
]


def _tracks():
    """Beats. Arrival: three tracks lay themselves up the board; each student lands on their semester.
    Click 1: what each one wants lands off to the side. Click 2: a line leaves each track for it and stops short."""
    o = []
    Y1, P, CW, CH = 590, 74, 250, 346          # semester 1 sleeper, sleeper pitch, card size (901 x 1245 scaled)
    for i, (sid, branch, sem, goal, skill) in enumerate(STUDENTS):
        x0 = i * 578
        rx = x0 + 64                            # centre of the track
        top = Y1 - 7 * P
        rails = f'<path d="M{rx - 17} {Y1 + 26}V{top - 26}"/><path d="M{rx + 17} {Y1 + 26}V{top - 26}"/>'
        sl = ''.join(f'<path class="sl" d="M{rx - 27} {Y1 - k * P}H{rx + 27}"/>' for k in range(8))
        o.append(f'<g class="trk chalk" data-m="draw" data-d="{i * 140}">{rails}{sl}</g>'
                 f'<text class="sm" data-m="fade" data-d="{500 + i * 140}" x="{rx - 40}" y="{Y1 + 6}" text-anchor="end">sem 1</text>'
                 f'<text class="sm" data-m="fade" data-d="{500 + i * 140}" x="{rx - 40}" y="{top + 6}" text-anchor="end">sem 8</text>')
        dy = Y1 - (sem - 1) * P
        o.append(f'<g data-m="mark" data-d="{900 + i * 140}"><circle class="you chalk" cx="{rx}" cy="{dy}" r="13"/></g>'
                 f'<text class="hs" data-m="fade" data-d="{1000 + i * 140}" x="{rx - 40}" y="{dy + 9}" text-anchor="end">sem {sem}</text>')
        o.append(f'<text class="br3" x="{x0}" y="{Y1 + 96}">{branch}</text>'
                 f'<text class="id3" x="{x0}" y="{Y1 + 134}">{sid} · synthetic profile</text>')
        cx, cy = x0 + 270, 64                   # the card, off the track
        o.append(f'<g data-step="1" data-m="place" data-d="{i * 130}">'
                 f'<text class="wt" x="{cx + CW / 2}" y="{cy - 20}" text-anchor="middle">wants {goal}</text>'
                 f'<image href="assets/ui/cards/{skill}-new@2x.png" x="{cx}" y="{cy}" width="{CW}" height="{CH}" '
                 f'transform="rotate({(-2.5, 2, -1.5)[i]} {cx + CW / 2} {cy + CH / 2})"/></g>')
        # the line it would take to the card, drawn only part of the way: it gives out in the gap
        P0, P3 = (rx + 20, dy), (cx - 8, cy + CH * .56)
        P1, P2 = (rx + 110, dy - 10), (P3[0] - 110, P3[1] + (dy - P3[1]) * .25)
        t = .66
        L = lambda p, q: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        A, B, C = L(P0, P1), L(P1, P2), L(P2, P3)
        AB, BC = L(A, B), L(B, C)
        E = L(AB, BC)                                   # de Casteljau: the first 66% of the curve
        ang = math.atan2(E[1] - AB[1], E[0] - AB[0])
        nx, ny = -math.sin(ang) * 14, math.cos(ang) * 14
        o.append(f'<g class="veer chalk" data-step="2" data-m="fade" data-d="{i * 220}" style="--t:{i * 220}ms">'
                 f'<path class="vl" d="M{P0[0]} {P0[1]} C{A[0]:.1f} {A[1]:.1f} {AB[0]:.1f} {AB[1]:.1f} {E[0]:.1f} {E[1]:.1f}"/>'
                 f'<path class="vs" d="M{E[0] - nx:.1f} {E[1] - ny:.1f}L{E[0] + nx:.1f} {E[1] + ny:.1f}"/></g>')
        if i == 1:
            o.append(f'<text class="hs nc" data-step="2" data-m="fade" data-d="1300" x="{E[0] + 6:.0f}" y="{E[1] + 64:.0f}" text-anchor="middle">no course</text>'
                     f'<text class="hs nc" data-step="2" data-m="fade" data-d="1300" x="{E[0] + 6:.0f}" y="{E[1] + 98:.0f}" text-anchor="middle">goes there</text>')
    return f'<svg class="trk3" viewBox="0 0 1696 740" width="1696" height="740">{"".join(o)}</svg>'


BODIES['Each of these students wants what their branch doesn’t teach.'] = '<div class="s2">' + _tracks() + '</div>'
CLS['Each of these students wants what their branch doesn’t teach.'] = 'sysa'


# ─────────────────────────── Slide 4 · what the tools know (Then, chalk) ───────────────────────────
# Each tool a chalk circle, its area the students (of 92) who use it; they crowd together, overlapping, because the
# same students use several. What a plan needs from the institute is its own circle, across a gap none of them reach.
TOOLS = [  # name, students of 92, centre, label anchor (dx, dy) as fractions of r
    ('AI chat', 72, (296, 296), (-.14, -.06)),
    ('YouTube', 63, (598, 392), (.16, .18)),
    ('Coding sites', 39, (236, 548), (-.06, .3)),
    ('Textbooks', 36, (726, 176), (.2, -.08)),
    ('Coaching', 7, (868, 560), (0, .08)),
]


def _ring(cx, cy, r, cls=''):
    return (f'<path class="{cls}" d="M{cx - r:.1f} {cy:.1f}a{r:.1f} {r:.1f} 0 1 0 {2 * r:.1f} 0'
            f'a{r:.1f} {r:.1f} 0 1 0 {-2 * r:.1f} 0"/>')


def _circles():
    """Beats. Arrival: the tools chalk themselves in, biggest first, with their counts.
    Click 1: what a plan needs, as nested circles (institute, courses, you), across the board. Click 2: the gap is marked."""
    o, k = [], 22.0                                  # r = k * sqrt(students): area, not radius, carries the count
    grp = []
    for name, n, (cx, cy), (dx, dy) in TOOLS:
        r = k * math.sqrt(n)
        lx, ly = cx + dx * r, cy + dy * r
        fs = 40 if n > 30 else 32
        grp.append(f'<g>{_ring(cx, cy, r, "tc chalk")}'
                   f'<text class="tn" x="{lx:.0f}" y="{ly:.0f}" text-anchor="middle" style="font-size:{fs}px">{name}</text>'
                   f'<text class="tv" x="{lx:.0f}" y="{ly + fs * .95:.0f}" text-anchor="middle">{n} of 92</text></g>')
    o.append(f'<g data-cascade="draw">{"".join(grp)}</g>')
    IX, IY, IR = 1400, 370, 290
    # nested, resting near the bottom so each ring keeps a crescent on top for its words: centre y, radius, whose, [(words, y)]
    nest = [(IY, IR, ('Your institute', 124), [('academic calendar', 168), ('credit cap', 212)]),
            (443, 205, ('Your courses', 280), [('electives', 322), ('past papers', 364)]),
            (517, 115, ('You', 468), [('what you', 512), ('know', 554)])]
    o.append(f'<g data-step="1" data-m="draw">{"".join(_ring(IX, cy, r, "ic chalk") for cy, r, _, _ in nest)}</g>'
             f'<text class="ik" data-step="1" data-m="fade" data-d="300" x="{IX}" y="{IY - IR - 30}" text-anchor="middle">What none of them knows</text>'
             f'<g data-step="1" data-cascade="rise" data-d="400">'
             + ''.join(f'<g><text class="ik" x="{IX}" y="{ky}" text-anchor="middle">{key}</text>'
                       + ''.join(f'<text class="it" x="{IX}" y="{y}" text-anchor="middle">{t}</text>' for t, y in words) + '</g>'
                       for _, _, (key, ky), words in nest)
             + '</g>')
    gx0, gx1, gy = 958, IX - IR - 26, IY + 4
    o.append(f'<g class="gap chalk" data-step="2" data-m="draw"><path d="M{gx0} {gy}H{gx1}"/>'
             f'<path d="M{gx0 + 14} {gy - 12}L{gx0} {gy}L{gx0 + 14} {gy + 12}"/><path d="M{gx1 - 14} {gy - 12}L{gx1} {gy}L{gx1 - 14} {gy + 12}"/></g>'
             f'<text class="hs gn4" data-step="2" data-m="fade" data-d="500" x="{(gx0 + gx1) / 2}" y="{gy - 26}" text-anchor="middle">no overlap</text>')
    return (f'<svg class="tools4" viewBox="0 0 1696 700" width="1696" height="700">{"".join(o)}</svg>'
            '<div class="s4-k" data-m="fade" data-d="1400">Circle area is the number of students, of 92, who use each one to study.</div>')


BODIES['AI chat, YouTube and textbooks don’t know the institute.'] = '<div class="s4">' + _circles() + '</div>'
CLS['AI chat, YouTube and textbooks don’t know the institute.'] = 'sysa'
