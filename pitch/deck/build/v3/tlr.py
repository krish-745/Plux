"""v3 lane tlr: main slides 10 and 11 (the data), on the Walnut desk. Token colours only (assets/v3/tlr.css).

10  The whole graph as three constellations, one dot per node, sized by level: 4,577 skills, 473 topics, 29 areas.
    A goal pulls on four skills with lines as thick as the need; one of them is traced up to its topic and area.
    arrive: the three fields land, counts tick · then the goal's four weighted needs draw · then the trace, in amber.
11  One dot per item checked, at one pitch, so area is count: every answer key, every note, every goal skill,
    every search query, every scanned page. What passes is a cream mark; the few that don't are dimmer.
    arrive: each field is swept in by the check, with how many passed."""
import math, random

W, H = 1696, 750
T10 = 'From a goal to a single skill, every link is weighted and traceable.'
T11 = 'We check every answer key and every note before a student sees them.'


def M(kind=None, step=None, d=None, **kw):
    a = ''
    if step is not None: a += f' data-step="{step}"'
    if kind: a += f' data-m="{kind}"'
    if d is not None: a += f' data-d="{d}"'
    for k, v in kw.items(): a += f' data-{k}="{v}"'
    return a


def stage(svg, html='', cls=''):
    return (f'<div class="tl-st {cls}"><svg class="tl-svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">{svg}</svg>{html}</div>')


# ───────────────────────────── 10 · goal → skill, weighted and traceable ─────────────────────────────
GA = 2.399963229728653   # golden angle: a sunflower spiral spreads n dots evenly over a disc


def vogel(n, cx, cy, R):
    return [(cx + R * math.sqrt((i + .5) / n) * math.cos(i * GA), cy + R * math.sqrt((i + .5) / n) * math.sin(i * GA)) for i in range(n)]


def near(pts, x, y, skip=()):
    return min((i for i in range(len(pts)) if i not in skip), key=lambda i: (pts[i][0] - x) ** 2 + (pts[i][1] - y) ** 2)


def dots(pts, skip=()):
    return ''.join(f'M{x:.1f} {y:.1f}h0' for i, (x, y) in enumerate(pts) if i not in skip)


def graph():
    # one clock, left to right: goal, what it needs, skills, topics, areas, then the trace runs across them
    s, html = [], ''
    CY = 300
    SK, TP, AR = (830, CY, 250), (1300, CY, 150), (1576, CY, 80)
    sk, tp, ar = vogel(4577, *SK), vogel(473, *TP), vogel(29, *AR)
    # the goal and what it needs: four skills from four courses, weights as the graph stores them
    GX, GR = 130, 84
    needs = [('Hash maps', 'Data Structures', 1.0, 148), ('SQL joins', 'Databases', 0.7, 254),
             ('Process scheduling', 'Operating Systems', 0.4, 360), ('Regular expressions', 'Theory of Computation', 0.2, 466)]
    NX = 300
    homes = [near(sk, x, y) for x, y in [(650, 156), (612, 260), (612, 354), (650, 452)]]
    hx = near(tp, 1262, 184)
    ax = near(ar, 1556, 266)
    # fields: every node is a dot; the four needed skills and the traced nodes are drawn on top
    s.append(f'<g{M("fade", 0, 1200)}><path class="tl-fd sk" d="{dots(sk, set(homes))}"/></g>')
    s.append(f'<g{M("fade", 0, 1750)}><path class="tl-fd tp" d="{dots(tp, {hx})}"/></g>')
    s.append(f'<g{M("fade", 0, 2150)}><path class="tl-fd ar" d="{dots(ar, {ax})}"/></g>')
    for (cx, cy, R), n, word, d in [(SK, '4,577', 'skills', 1200), (TP, '473', 'topics', 1750), (AR, '29', 'areas', 2150)]:
        s.append(f'<text class="tl-cnt" x="{cx}" y="{CY + 250 + 66}" text-anchor="middle"{M("fade", 0, d + 200)}>'
                 f'<tspan class="n"{M("count", 0, d + 200)}>{n}</tspan> {word}</text>')
    # goal
    s.append(f'<g{M("fade", 0, 0)}><circle class="tl-goal" cx="{GX}" cy="{CY}" r="{GR}"/>'
             f'<text class="tl-gt" x="{GX}" y="{CY - 6}" text-anchor="middle">Software</text>'
             f'<text class="tl-gt" x="{GX}" y="{CY + 26}" text-anchor="middle">engineer</text>'
             f'<text class="lbl-eyebrow" x="{GX}" y="{CY - GR - 26}" text-anchor="middle">A goal</text></g>')
    s.append(f'<text class="lbl-eyebrow" x="{NX - 10}" y="{needs[0][3] - 52}"{M("fade", 0, 380)}>What it needs</text>')
    for k, (name, course, w, y) in enumerate(needs):
        lit = k == 0
        a = math.atan2(y - CY, NX - GX)
        x0, y0 = GX + (GR + 6) * math.cos(a), CY + (GR + 6) * math.sin(a)
        hxp, hyp = sk[homes[k]]
        s.append(f'<g{M("draw", 0, 380 + k * 90)}><path class="tl-need{" lit" if lit else ""}" '
                 f'd="M{x0:.1f} {y0:.1f} L{NX} {y}" style="stroke-width:{1.6 + w * 8:.1f}px"/></g>')
        s.append(f'<g{M("rise", 0, 640 + k * 90)}><circle class="tl-node{" lit" if lit else ""}" cx="{NX}" cy="{y}" r="7"/>'
                 f'<text class="tl-nm{" lit" if lit else ""}" x="{NX + 20}" y="{y + 8}">{name}</text>'
                 f'<text class="tl-sub" x="{NX + 20}" y="{y + 36}">{course} · <tspan class="tl-w{" lit" if lit else ""}">{w:.1f}</tspan></text></g>')
        # the named skill is one dot in the field: a quiet tie from its label to its own dot
        tx = NX + 20 + len(name) * 13.2 + 14
        s.append(f'<g{M("fade", 0, 1350 + k * 60)}><path class="tl-tie" d="M{tx:.0f} {y} L{hxp - 9:.1f} {hyp:.1f}"/>'
                 f'<circle class="tl-home{" lit" if lit else ""}" cx="{hxp:.1f}" cy="{hyp:.1f}" r="{5.5 if lit else 4.5}"/></g>')
    # the trace: skill → its topic → its area, in amber
    (x1, y1), (x2, y2), (x3, y3) = sk[homes[0]], tp[hx], ar[ax]
    s.append(f'<g{M("draw", 0, 2550)}><path class="tl-trace" d="M{x1:.1f} {y1:.1f} C {x1 + 260:.1f} {y1 - 110:.1f}, {x2 - 220:.1f} {y2 - 90:.1f}, {x2:.1f} {y2:.1f}'
             f' C {x2 + 110:.1f} {y2 - 50:.1f}, {x3 - 90:.1f} {y3 - 50:.1f}, {x3:.1f} {y3:.1f}"/></g>')
    for (x, y, r, lab, ly, d) in [(x2, y2, 7, 'Hashing', TP[1] - TP[2] - 34, 2880), (x3, y3, 10, 'DSA', AR[1] - AR[2] - 34, 3220)]:
        s.append(f'<g{M("mark", 0, d)}><circle class="tl-lit" cx="{x:.1f}" cy="{y:.1f}" r="{r}"/></g>')
        s.append(f'<g{M("fade", 0, d + 80)}><path class="tl-lead" d="M{x:.1f} {y - r - 6:.1f} L{x:.1f} {ly + 12}"/>'
                 f'<text class="tl-tn" x="{x:.1f}" y="{ly}" text-anchor="middle">{lab}</text></g>')
    s.append(f'<text class="lbl-caption" x="{NX - 10}" y="{needs[-1][3] + 104}"{M("fade", 0, 1000)}>The thicker the line, the bigger the need.</text>')
    return stage(''.join(s), html, 'tl10')


# ───────────────────────────── 11 · every key and every note, checked ─────────────────────────────
P = 4   # one pitch for every field, so a field's area is its count


def field(n, fails, cols, x, y, seed, pitch=P, d=0, byrow=True, rows=None):
    """n items as a block of dots; `fails` of them are dimmer. byrow=False fills column by column (rows fixed),
    so the partial column sits at the right edge. Returns (svg, height)."""
    rng = random.Random(seed)
    bad = sorted(rng.sample(range(n), fails))
    o = [f'<g class="tl-fld"{M("fade", 0, d)} style="--d:{d}ms"><g mask="url(#tl-m{seed})">']
    if byrow:
        rows = math.ceil(n / cols); full, last = n // cols, n % cols
        if full: o.append(f'<rect class="tl-pat" x="{x}" y="{y}" width="{cols * pitch}" height="{full * pitch}"/>')
        if last: o.append(f'<rect class="tl-pat" x="{x}" y="{y + full * pitch}" width="{last * pitch}" height="{pitch}"/>')
        pos = lambda i: (x + (i % cols) * pitch + pitch / 2, y + (i // cols) * pitch + pitch / 2)
    else:
        full, last = n // rows, n % rows
        if full: o.append(f'<rect class="tl-pat" x="{x}" y="{y}" width="{full * pitch}" height="{rows * pitch}"/>')
        if last: o.append(f'<rect class="tl-pat" x="{x + full * pitch}" y="{y}" width="{pitch}" height="{last * pitch}"/>')
        pos = lambda i: (x + (i // rows) * pitch + pitch / 2, y + (i % rows) * pitch + pitch / 2)
    f = ''.join('M{:.1f} {:.1f}h0'.format(*pos(i)) for i in bad)
    # a mask dims the few that fail, so they stay countable without pulling the eye
    box = f'x="{x}" y="{y}" width="{cols * pitch}" height="{rows * pitch}"'
    o.append(f'</g></g><mask id="tl-m{seed}" maskUnits="userSpaceOnUse" {box}><rect {box} fill="#fff"/>'
             f'<path d="{f}" fill="none" stroke="#777" stroke-width="{pitch}" stroke-linecap="square"/></mask>')
    return ''.join(o), rows * pitch


def cap(x, y, pct, what, ok, of, d, w=760):
    return (f'<div class="tl-cap" style="left:{x}px;top:{y}px;width:{w}px"{M("rise", 0, d + 300)}>'
            f'<p><b>{pct}</b> {what}</p>'
            f'<p class="tl-of"><span class="ok">{ok}</span> of {of}</p></div>')


def checks():
    """Three fields at one height and one pitch, each as wide as its count: keys, notes, goal skills.
    Below, the two small tests in their own units: 42 search queries, 25 scanned pages."""
    s, html = [], ''
    s.append(f'<defs><pattern id="tl-dot" width="{P}" height="{P}" patternUnits="userSpaceOnUse">'
             f'<rect x=".5" y=".5" width="{P - 1}" height="{P - 1}" rx=".8" class="tl-pd"/></pattern></defs>')
    ROWS, FY = 84, 44                       # 84 rows of 4px = 336px tall for every field
    x = 0
    for k, (n, fails, eb, pct, what, seed, cw) in enumerate([
            (17147, 174, 'Every answer key', '99.0%', 'pass an independent check', 11, 820),
            (7052, 1, 'Every note', '&gt;99.9%', 'cite a real page', 7, 380),
            (1760, 33, 'Every goal skill', '98.1%', 'have practice questions', 3, 420)]):
        cols = math.ceil(n / ROWS)
        d = k * 140
        g, _ = field(n, fails, cols, x, FY, seed, d=d, byrow=False, rows=ROWS); s.append(g)
        html += f'<div class="lbl-eyebrow tl-eb" style="left:{x}px;top:0"{M("fade", 0, d)}>{eb}</div>'
        html += cap(x, FY + ROWS * P + 22, pct, what, f'{n - fails:,}', f'{n:,}', d, w=cw)
        x += cols * P + 64
    # row 2: the small tests, one mark per item in their own unit
    RY = 530
    html += f'<div class="lbl-eyebrow tl-eb" style="left:0;top:{RY}px"{M("fade", 0, 420)}>Every search we tested</div>'
    rng = random.Random(5); miss = set(rng.sample(range(42), 4))
    qy = RY + 58
    q = ''.join(f'<circle class="tl-q" cx="{8 + i * 20:.1f}" cy="{qy}" r="7"/>' for i in range(42) if i not in miss)
    qm = ''.join(f'<circle class="tl-qm" cx="{8 + i * 20:.1f}" cy="{qy}" r="7"/>' for i in sorted(miss))
    s.append(f'<g{M("fade", 0, 420)}>{q}{qm}</g>')
    html += cap(0, qy + 30, '90.5%', 'find the right skill in the top 5', '38', '42', 420, w=820)
    PX = 884
    html += f'<div class="lbl-eyebrow tl-eb" style="left:{PX}px;top:{RY}px"{M("fade", 0, 520)}>Every scanned page</div>'
    pg, py = '', RY + 40
    for i in range(25):
        px = PX + i * 29
        pg += (f'<g class="tl-pg"><rect x="{px}" y="{py}" width="24" height="33" rx="2.5"/>'
               + ''.join(f'<path d="M{px + 5} {py + 8 + j * 6} h{14 - (j == 3) * 6}"/>' for j in range(4)) + '</g>')
    s.append(f'<g{M("fade", 0, 520)}>{pg}</g>')
    html += (f'<div class="tl-cap" style="left:{PX}px;top:{qy + 30}px;width:728px"{M("rise", 0, 820)}>'
             f'<p><b>97.5%</b> of words read right</p></div>')
    html += (f'<div class="lbl-caption tl-foot" style="left:0;top:{H - 34}px"{M("fade", 0, 900)}>'
             'One mark is one item; a dimmer one didn’t pass. Five of 21 tests shown; all 21 are in the appendix.</div>')
    return stage(''.join(s), html, 'tl11')


BODIES = {T10: graph(), T11: checks()}
CLS = {T10: 'tlr', T11: 'tlr'}
TRACK = {T10: 'Data', T11: 'Data'}
