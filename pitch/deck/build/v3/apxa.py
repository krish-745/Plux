"""v3 lane apxa: the appendix's DATA and ENGINEERING chapters, redrawn in the v3 desk look.
Data: the graph (one skill and its six links, weighted), seven graphs, the three gates, checked share by source, all 21
data tests, licences, transcript reading, and the content pipeline. Engineering: the tech lead's architecture sheets
rebuilt as native SVG: system, one turn, context per call, tools, retrieval, grounding, graph in SQL, model door, scale,
safety, privacy, memory, voice, limits, rollout, admin and time machine.
Every body is one 1696 x 750 SVG stage. Colours only from assets/v3/tokens.css via assets/v3/apxa.css.
Motion: data-step / data-m attributes read by assets/v3/motion.js. The final frame is the static design."""
import os, re
import samples as SMP
from v3.tex import tex

W, H = 1696, 750
_ICONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'plux_architecture', 'src', 'icons')
_HERE = os.path.dirname(os.path.abspath(__file__))
_LOGO_CACHE = os.path.join(_HERE, '..', '..', 'assets', 'v3', 'apxa', 'logos')


# ── primitives ──────────────────────────────────────────────────────────────────────────────────────────────────────
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def t(x, y, s, c='', a='start', extra=''):
    return f'<text x="{x}" y="{y}" class="{c}" text-anchor="{a}" {extra}>{s}</text>'


def tl(x, y, lines, c='', a='start', lh=28, extra=''):   # multi-line text
    sp = ''.join(f'<tspan x="{x}" dy="{0 if i == 0 else lh}">{s}</tspan>' for i, s in enumerate(lines))
    return f'<text x="{x}" y="{y}" class="{c}" text-anchor="{a}" {extra}>{sp}</text>'


def r(x, y, w, h, c='ax-stock', rx=16, extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" class="{c}" {extra}/>'


def ln(x1, y1, x2, y2, c='ax-hair', extra=''):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="{c}" {extra}/>'


def p(d, c='ax-wire', extra=''):
    return f'<path d="{d}" class="{c}" {extra}/>'


def ci(x, y, rr, c='ax-dot', extra=''):
    return f'<circle cx="{x}" cy="{y}" r="{rr}" class="{c}" {extra}/>'


def g(inner, step=None, m=None, d=None, extra=''):
    a = ''.join(f' data-{k}="{v}"' for k, v in (('step', step), ('m', m), ('d', d)) if v is not None)
    return f'<g{a} {extra}>{"".join(inner) if isinstance(inner, (list, tuple)) else inner}</g>'


FB = 'style="transform-box:fill-box;transform-origin:center"'
FBL = 'style="transform-box:fill-box;transform-origin:0 50%"'
FBB = 'style="transform-box:fill-box;transform-origin:50% 100%"'


def ic(name, x, y, size, c='ax-ic'):
    return SMP.icon(name, size, 2.2, c).replace('<svg ', f'<svg x="{x}" y="{y}" ', 1)


def logo(name, x, y, size, c='ax-logo'):
    """A tool's real logo (simple-icons path), drawn in ink. Falls back to nothing if the file is missing."""
    path = os.path.join(_ICONS, f'{name}.svg')
    if not os.path.exists(path):
        return ''
    s = open(path).read()
    ds = re.findall(r' d="([^"]+)"', s)
    if not ds:
        return ''
    k = size / 24
    return f'<g transform="translate({x} {y}) scale({k:.4f})" class="{c}">' + ''.join(f'<path d="{d}"/>' for d in ds) + '</g>'


def mx(x, y, w, h, html, px=26, cls='', align='start'):
    """HTML (KaTeX maths, optionally with words) inside the stage. px is the rendered type size; the stage maps ~1:1."""
    ta = {'start': 'left', 'middle': 'center', 'end': 'right'}[align]
    return (f'<foreignObject x="{x}" y="{y}" width="{w}" height="{h}" class="ax-fo"><div xmlns="http://www.w3.org/1999/xhtml" '
            f'class="ax-tex {cls}" style="font-size:{px}px;text-align:{ta}">{html}</div></foreignObject>')


def stage(svg, cls=''):
    return (f'<div class="ax-st {cls}"><svg class="ax-svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet">'
            '<defs><marker id="ax-tip" viewBox="0 0 12 12" refX="8" refY="6" markerWidth="13" markerHeight="13" '
            'markerUnits="userSpaceOnUse" orient="auto"><path d="M1 1.5 L9 6 L1 10.5 Z" class="ax-tip"/></marker>'
            '<marker id="ax-tip-a" viewBox="0 0 12 12" refX="8" refY="6" markerWidth="15" markerHeight="15" '
            'markerUnits="userSpaceOnUse" orient="auto"><path d="M1 1.5 L9 6 L1 10.5 Z" class="ax-tip-a"/></marker>'
            '<marker id="ax-tip-b" viewBox="0 0 12 12" refX="8" refY="6" markerWidth="13" markerHeight="13" '
            'markerUnits="userSpaceOnUse" orient="auto"><path d="M1 1.5 L9 6 L1 10.5 Z" class="ax-tip-b"/></marker></defs>'
            f'{svg}</svg></div>')


def box(x, y, w, h, title, sub=None, c='ax-stock', tc='ax-h3', sc='ax-s', pad=24, icon=None, rx=16):
    o = [r(x, y, w, h, c, rx)]
    tx = x + pad
    if icon:
        o.append(ic(icon, x + pad, y + (h - 26) / 2 if not sub else y + pad - 2, 26))
        tx = x + pad + 40
    if sub:
        o.append(t(tx, y + pad + 22, title, tc))
        o.append(t(tx, y + pad + 56, sub, sc))
    else:
        o.append(t(tx, y + h / 2 + 9, title, tc))
    return ''.join(o)


def meter(x, y, w, v, c='ax-fill', hgt=12):   # a pass-rate meter: hairline track, filled to v (0-100)
    return r(x, y, w, hgt, 'ax-track', hgt / 2) + (r(x, y, max(w * v / 100, hgt), hgt, c, hgt / 2, FBL + ' data-m="grow"') if v > 0 else '')


# ═════════════════════════════════════════════════════════ DATA ═════════════════════════════════════════════════════
# A9 · one real skill from the Machine learning course and the six kinds of link around it. Weights are illustrative.
T_A9 = 'The graph has three levels and six kinds of link.'
N_A9 = 'One skill, and the six kinds of link around it.'


def a9():
    o, b1, b2 = [], [], []
    # levels on the left: course > topic > skill (part of)
    o.append(t(0, 26, 'COURSE', 'lbl-eyebrow'))
    o.append(box(0, 44, 330, 84, 'Machine learning', None, 'ax-stock', 'ax-h3'))
    o.append(t(0, 206, 'TOPIC', 'lbl-eyebrow'))
    o.append(box(0, 224, 330, 84, 'Logistic regression', None, 'ax-stock', 'ax-h3'))
    o.append(p('M165 224 V 128', 'ax-wire', 'marker-end="url(#ax-tip)"'))
    o.append(t(180, 182, 'part of', 'ax-edge'))
    # the skill in the middle
    SX, SY, SW, SH = 560, 330, 420, 120
    o.append(t(SX, SY - 18, 'SKILL', 'lbl-eyebrow'))
    o.append(r(SX, SY, SW, SH, 'ax-stock ax-ring', 22))
    o.append(t(SX + SW / 2, SY + 54, 'Softmax for many classes', 'ax-h2', 'middle'))
    o.append(t(SX + SW / 2, SY + 90, 'mastery is proven here', 'ax-s', 'middle'))
    o.append(p(f'M{SX} {SY + 40} C 440 {SY + 40}, 420 266, 330 266', 'ax-wire', 'marker-end="url(#ax-tip)"'))
    o.append(t(400, SY + 30, 'part of', 'ax-edge'))
    # needs first: prerequisite chain to the upper right
    b1.append(box(1090, 150, 360, 84, 'Sigmoid and log loss', None))
    b1.append(box(1090, 20, 360, 84, 'Maximum likelihood', None))
    b1.append(p(f'M{SX + SW - 60} {SY} C {SX + SW - 40} 250, 1000 192, 1090 192', 'ax-wire', 'marker-end="url(#ax-tip)"'))
    b1.append(p('M1270 150 V 104', 'ax-wire', 'marker-end="url(#ax-tip)"'))
    b1.append(t(1000, 262, 'needs first', 'ax-edge'))
    b1.append(t(1286, 134, 'needs first', 'ax-edge'))
    # the goal: needs, weighted
    GX, GY = 1560, 400
    b1.append(ci(GX, GY, 92, 'ax-goal'))
    b1.append(tl(GX, GY - 4, ['AI', 'engineer'], 'ax-h3', 'middle', 30))
    b1.append(t(GX, GY - 112, 'GOAL', 'lbl-eyebrow', 'middle'))
    b1.append(p(f'M{SX + SW} {SY + 70} C 1180 {SY + 70}, 1300 {GY}, {GX - 96} {GY}', 'ax-wire ax-w7', 'marker-end="url(#ax-tip)"'))
    b1.append(t(1200, SY + 112, 'the goal needs it', 'ax-edge'))
    b1.append(t(1250, SY + 54, '0.7', 'ax-wt', 'middle'))
    # bottom row: source < question > skill, note > skill
    QX, QY = 330, 590
    b2.append(t(QX, QY - 18, 'QUESTION', 'lbl-eyebrow'))
    b2.append(r(QX, QY, 470, 140, 'ax-stock', 18))
    b2.append(tl(QX + 26, QY + 46, ['Which function turns ten scores', 'into ten probabilities?'], 'ax-q', 'start', 32))
    b2.append(t(QX + 26, QY + 118, 'also tests Sigmoid and log loss, 0.4', 'ax-s'))
    b2.append(p(f'M{QX + 330} {QY} C {QX + 330} 530, {SX + 150} 520, {SX + 150} {SY + SH + 4}', 'ax-wire ax-w6', 'marker-end="url(#ax-tip)"'))
    b2.append(t(SX + 170, 520, 'tests', 'ax-edge'))
    b2.append(t(SX + 236, 520, '0.6', 'ax-wt'))
    b2.append(t(0, QY - 18, 'SOURCE', 'lbl-eyebrow'))
    b2.append(box(0, QY + 26, 200, 86, 'Past paper, Q3', None, 'ax-stock', 'ax-h4'))
    b2.append(p(f'M{QX} {QY + 69} H 204', 'ax-wire', 'marker-end="url(#ax-tip)"'))
    b2.append(t(265, QY + 52, 'comes from', 'ax-edge', 'middle'))
    NX, NY = 1010, 610
    b2.append(t(NX, NY - 18, 'NOTE', 'lbl-eyebrow'))
    b2.append(r(NX, NY, 330, 110, 'ax-stock', 18))
    b2.append(ic('notes', NX + 24, NY + 24, 28))
    b2.append(t(NX + 66, NY + 47, 'Class notes, page 14', 'ax-h4'))
    b2.append(t(NX + 66, NY + 82, 'cited to the page', 'ax-s'))
    b2.append(p(f'M{NX + 230} {NY} C {NX + 230} 520, {SX + SW - 50} 500, {SX + SW - 60} {SY + SH + 4}', 'ax-wire ax-w8', 'marker-end="url(#ax-tip)"'))
    b2.append(t(NX + 250, 534, 'covers', 'ax-edge'))
    b2.append(t(NX + 330, 534, '0.8', 'ax-wt'))
    # the two weight rules, under the goal
    b2.append(t(1386, 610, 'WEIGHTS: ILLUSTRATIVE', 'lbl-eyebrow'))
    b2.append(mx(1386, 622, 320, 130, 'A question’s weights: <span class="ax-tex-m">' + tex(r'\textstyle\sum_s w_s \le 1') + '</span>'
                 + '<br>A goal’s come in four sizes: 0.2, 0.4, 0.7, 1.0.', 22, 'ax-tex-cap'))
    return stage(''.join(o) + g(b1, step=1) + g(b2, step=2))


# A10 · seven graphs: a bar table, one scale per column, so the sizes read at a glance.
T_A10 = 'Seven graphs, one per world a student might aim for.'
GRAPHS = [('Computer Science', 1820, 10165, 2069, 59596), ('Economics', 1091, 1290, 596, 5170), ('Mechanical', 1019, 1580, 2706, 8832),
          ('Common', 412, 3316, 1785, 8216), ('Design', 83, 620, 5, 2789), ('Civil services', 80, 221, 37, 1970), ('Founder', 72, 542, 0, 2005)]


def a10():
    cols = [('SKILLS', 1, 1820), ('QUESTIONS', 2, 10165), ('NOTES', 3, 2706), ('LINKS', 4, 59596)]
    X0, CW, Y0, RH = 300, 330, 70, 82
    o = [t(X0 + i * (CW + 20), 30, c[0], 'lbl-eyebrow') for i, c in enumerate(cols)]
    rows = []
    for j, gr in enumerate(GRAPHS):
        y = Y0 + j * RH
        row = [t(0, y + 34, gr[0], 'ax-h4' if j else 'ax-h4 ax-ink'), ln(0, y + RH - 12, W, y + RH - 12, 'ax-hair')]
        for i, (_, k, mx) in enumerate(cols):
            v = gr[k]
            x = X0 + i * (CW + 20)
            w = max(CW * 0.66 * v / mx, 3 if v else 0)
            if v:
                row.append(r(x, y + 12, w, 30, 'ax-bar' + (' ax-bar-hi' if j == 0 else ''), 6, FBL + ' data-m="grow"'))
            row.append(t(x + w + 12, y + 36, f'{v:,}', 'ax-num-s'))
        rows.append(g(row))
    o.append(g(rows, extra='data-cascade="rise"'))
    o.append(t(0, 700, 'Skills, questions and links each have their own scale. Courses repeat across graphs, so they aren’t added up.', 'lbl-caption'))
    o.append(t(W, 700, '4,577 skills · 88,578 links in all', 'ax-h4 ax-acc', 'end'))
    return stage(''.join(o))


# A11 · three gates. Each gate checks a different slice of the bank; the stream is drawn through all three.
T_A11 = 'Three gates every question passes before a student sees it.'
N_A11 = 'Three gates check our questions before a student sees them.'


def a11():
    o = []
    gates = [('Is it a proper question?', 'shape, options, one right answer', '15,544', 'pass', '1,603', 'sent back'),
             ('Do two blind solvers agree?', 'two models solve it without the key', '2,449', 'agree with the key', '12', 'went to a person'),
             ('Can code redo the maths?', 'for questions we generated', '10,334', 'recomputed', '647', 'without a receipt')]
    # the stream: a band of dots flowing left to right through three gates
    import random
    rnd = random.Random(7)
    YM = 300
    stream = []
    for i in range(420):   # a band of questions flowing right; it thins a little after each gate
        x = rnd.uniform(0, 1696)
        keep = 1 - 0.06 * sum(x > 250 + k * 560 for k in range(3))
        if rnd.random() > keep:
            continue
        y = YM + rnd.uniform(-1, 1) * 46 * (1 - 0.15 * rnd.random())
        stream.append(r(round(x, 1), round(y, 1), 6, 6, 'ax-sdot', 1.5))
    o.append(g(stream, m='fade'))
    for i, (q, how, n, nl, f, fl) in enumerate(gates):
        x = 250 + i * 560
        blk = [r(x - 8, YM - 120, 16, 240, 'ax-post', 8), r(x - 8, YM - 120, 16, 240, 'ax-post', 8)]
        blk.append(t(x, 70, f'GATE {i + 1}', 'lbl-eyebrow', 'middle'))
        blk.append(t(x, 116, q, 'ax-h3', 'middle'))
        blk.append(t(x, 150, how, 'ax-s', 'middle'))
        blk.append(t(x + 40, YM + 196, n, 'ax-big', 'start'))
        blk.append(t(x + 40, YM + 236, nl, 'ax-l'))
        # the fall-out: a drop line under the gate in brick
        blk.append(p(f'M{x - 20} {YM + 40} C {x - 30} {YM + 110}, {x - 40} {YM + 160}, {x - 40} {YM + 330}', 'ax-wire ax-bad-w', 'marker-end="url(#ax-tip-b)"'))
        blk.append(t(x - 60, YM + 380, f, 'ax-h3 ax-bad', 'end'))
        blk.append(t(x - 60, YM + 412, fl, 'ax-s', 'end'))
        o.append(g(blk, step=i if i else None))
    o.append(g([r(1440, 600, 256, 150, 'ax-stock', 18), t(1468, 660, '12,772', 'ax-big-s ax-acc'), tl(1468, 698, ['of 17,147 keys checked', 'by a machine'], 'ax-s', 'start', 26)], step=3))
    return stage(''.join(o))


# A12 · checked share by where a question came from: square area = how many, fill = how many are checked.
T_A12 = 'Machines check generated keys; past papers need a person.'


def a12():
    import math
    rows = [('Generated', 10960, 10981), ('Past papers', 306, 3268), ('Derived', 1482, 1635), ('Assignments', 3, 756), ('Tutorials', 21, 507)]
    S0 = 470
    o, x = [], 0
    base = 560
    for i, (lab, ok, n) in enumerate(rows):
        s = S0 * math.sqrt(n / 10981)
        fh = s * ok / n
        blk = [r(x, base - s, s, s, 'ax-sq', 10)]
        if fh > 0.5:
            blk.append(r(x, base - fh, s, fh, 'ax-sq-ok' + (' ax-sq-gap' if lab == 'Past papers' else ''), 10 if fh > 20 else 2, FBB + ' data-m="grow-y"'))
        blk.append(t(x, base + 44, lab, 'ax-h4'))
        pct = f'{100 * ok / n:.1f}%'.replace('.0%', '%')
        blk.append(t(x, base + 80, pct, 'ax-num' + (' ax-bad' if ok / n < .5 else '')))
        blk.append(t(x, base + 112, f'{ok:,} of {n:,}', 'ax-s'))
        o.append(g(blk))
        x += max(s, 200) + 60
    o.append(g([p('M658 296 C 658 220, 760 170, 980 170', 'ax-wire ax-acc-w', 'marker-start="url(#ax-tip-a)"'),
                tl(996, 160, ['Machines checked only 1 in 10', 'past-paper keys. A person then read', 'all 6,166 keys still unchecked.'], 'ax-callout', 'start', 34)], step=1))
    o.append(t(0, 30, 'SQUARE SIZE = HOW MANY QUESTIONS · FILLED = KEY CHECKED BY A MACHINE', 'lbl-eyebrow'))
    return stage(''.join(o))


# A12b · where the 17,147 questions come from: five sources, each a row with its count, its method and a bar to scale.
N_MADE = 'Code writes 64% of the questions; the rest come from the institute’s papers and notes.'


def made():
    rows = [('Written by our code', 10981, ['A generator per question family writes each question in our own words,',
                                            'computes its key, and makes easy, medium and hard versions of each skill.']),
            ('Past exam papers', 3268, ['Scanned papers are read by OCR, cleaned of personal details and split into',
                                        'questions. An AI model tags each to its skills and writes a worked solution.']),
            ('From our notes', 1635, ['An AI model writes one objective question per note, linked to that note,',
                                      'and solves its own key twice before it is kept.']),
            ('Assignments', 756, ['Course assignment sheets, through the same steps as past papers.']),
            ('Tutorials', 507, ['Course tutorial sheets, through the same steps as past papers.'])]
    o = [t(0, 26, 'WHERE EACH QUESTION COMES FROM', 'lbl-eyebrow'), t(W, 26, 'BAR = HOW MANY QUESTIONS', 'lbl-eyebrow', 'end')]
    y, BX, BW = 56, 1330, 366
    for i, (lab, n, how) in enumerate(rows):
        h = 104 if len(how) > 1 else 74
        blk = [t(0, y + 38, f'{n:,}', 'ax-num' + (' ax-acc' if i == 0 else '')), t(0, y + 72, lab, 'ax-h4'),
               tl(300, y + 34, how, 'ax-l', 'start', 32),
               r(BX, y + 22, max(BW * n / 10981, 6), 26, 'ax-bar' + (' ax-bar-acc' if i == 0 else ''), 6, FBL + ' data-m="grow"')]
        o.append(g(blk))
        y += h + 14
        o.append(ln(0, y - 7, W, y - 7))
    o.append(g([t(0, y + 44, 'EVERY QUESTION CARRIES', 'lbl-eyebrow'),
                t(0, y + 84, 'the skills it tests, with weights · a difficulty from 4 to 16 on a four-part rubric · where it came from', 'ax-l'),
                t(0, y + 118, 'Almost all also carry a hint (99.1%), and most a stored worked answer (86.6%).', 'ax-l'),
                t(W, y + 84, '17,147', 'ax-big-s ax-acc', 'end')], m='fade'))
    return stage(''.join(o))


# A12c · how the keys are checked: four checks down the left, what they add up to on the right.
N_CHECKED = 'Each key faces up to four checks; 99% are confirmed by a machine or a person.'


def checked():
    checks = [('1', 'Is it a proper question?', 'Its shape, four different options, one right answer.', '15,544', 'pass', '1,603', 'sent back'),
              ('2', 'Does code get the same answer twice?', 'Generated keys are worked out a second, separate way.', '10,334', 'recomputed', '647', 'no receipt'),
              ('3', 'Do two blind AI solvers agree?', 'Two models solve it without seeing the key.', '2,449', 'agree', '12', 'to a person'),
              ('4', 'Has a person read the key?', 'A team member read the key and confirmed it.', '5,992', 'read', '', '')]
    o = [t(0, 26, 'THE CHECKS', 'lbl-eyebrow')]
    y = 52
    for k, q, how, n, nl, f, fl in checks:
        blk = [ci(26, y + 50, 26, 'ax-ghost'), t(26, y + 59, k, 'ax-h3', 'middle'),
               t(76, y + 44, q, 'ax-h3'), t(76, y + 80, how, 'ax-l'),
               t(940, y + 50, n, 'ax-num', 'end'), t(952, y + 50, nl, 'ax-l')]
        if f:
            blk += [t(940, y + 86, f, 'ax-num-s ax-bad', 'end'), t(952, y + 86, fl, 'ax-s')]
        o.append(g(blk))
        y += 132
        o.append(ln(0, y - 14, 1080, y - 14))
    X = 1160
    res = [r(X, 52, W - X, 528, 'ax-stock', 18),
           t(X + 36, 104, 'WHAT IT ADDS UP TO', 'lbl-eyebrow'),
           t(X + 36, 184, '12,772', 'ax-big-s'), t(X + 36, 218, 'keys checked by a machine', 'ax-l'),
           t(X + 36, 312, '16,973', 'ax-big-s ax-acc'), tl(X + 36, 346, ['of 17,147 (99.0%) confirmed by', 'a machine or a person'], 'ax-l', 'start', 30),
           t(X + 36, 472, '174', 'ax-big-s ax-bad'), t(X + 36, 506, 'not yet confirmed', 'ax-l')]
    o.append(g(res, step=1))
    o.append(g([t(0, 640, 'ALSO TESTED', 'lbl-eyebrow'),
                t(0, 680, '99.6% have no exact duplicate · 7 of 10 reworded copies caught in a test · 99.1% have a hint', 'ax-l')], m='fade'))
    return stage(''.join(o))


# A13 · all 21 data tests, grouped by what they test, each one a meter. Weak spots in brick.
T_A13 = 'Data quality, test by test.'
N_A13 = 'All 21 data tests, with the three weak spots named.'


def a13():
    groups = [
        ('Courses', [('Credits recorded', 100, '132 of 132'), ('Has study notes', 81.8, '108 of 132'), ('Has learning objectives', 0, '0 of 132', 1), ('Has a topic tree', 86.4, '114 of 132')]),
        ('Skills', [('Prerequisites linked', 100, '200 of 200'), ('Skill tags right', 100, '20 of 20'), ('Right skill in top 5', 90.5, '42 searches')]),
        ('Students', [('Edge cases covered', 100, '72 of 72'), ('Edge cases in 2+ profiles', 60, '42 of 70', 1)]),
        ('Notes', [('Cite a real page', 99.95, '7,051 of 7,052'), ('Right note in top 5', 85.7, '42 searches'), ('Scanned words read right', 97.5, '25 pages')]),
        ('Questions', [('Blind solvers agree with key', 99.5, '2,449 of 2,461'), ('Pass an independent key check', 99.0, '16,973 of 17,147'),
                       ('Past-paper keys verified', 96.9, '1,218 of 1,257'), ('No exact duplicate', 99.6, '17,081 of 17,147'),
                       ('Reworded copies caught', 70, '7 of 10', 1), ('Have a hint', 99.1, '16,994 of 17,147'),
                       ('Stored answer present', 86.6, '14,851 of 17,147'), ('Goal skills with practice', 98.1, '1,727 of 1,760'),
                       ('Keys a person confirmed', 34.9, '5,992 of 17,147')]),
    ]
    o = []
    def col(x, y, items, w):
        out = []
        for it in items:
            lab, v, cnt = it[:3]
            weak = len(it) > 3
            pct = '&gt;99.9%' if v == 99.95 else (f'{v:g}%')
            out.append(g([t(x, y + 22, lab, 'ax-l' + (' ax-ink' if weak else '')),
                          t(x + w, y + 22, pct, 'ax-num-s' + (' ax-bad' if weak else ''), 'end'),
                          meter(x, y + 36, w - 0, v, 'ax-fill-bad' if weak else 'ax-fill', 8),
                          t(x + w, y + 70, cnt, 'ax-xs', 'end') if False else '']))
            y += 64
        return out, y
    # three columns: courses + skills · students + notes · questions
    CWD = 500
    layout = [(0, groups[0:2]), (598, groups[2:4]), (1196, groups[4:5])]
    for x, grs in layout:
        y, colb = 0, []
        for name, items in grs:
            colb.append(t(x, y + 18, name.upper(), 'lbl-eyebrow'))
            blk, y = col(x, y + 30, items, CWD)
            colb.append(g(blk))
            y += 26
        o.append(g(colb, extra='data-cascade="rise"'))
    o.append(g([t(598, 560, 'THE THREE GAPS', 'lbl-eyebrow'),
                tl(598, 598, ['No course has learning objectives yet.', 'Reworded copies: 7 of 10 caught.', 'Edge cases mostly sit in one profile.'], 'lbl-caption', 'start', 30)], step=1))
    return stage(''.join(o))


# A14 · licences: one bar of 321 sources, split by licence. Unknown is called out, not hidden.
T_A14 = 'Sources: 321 collections, every licence recorded.'


def a14():
    parts = [('Our institute’s own', 178, 'ax-seg1'), ('Unknown', 27, 'ax-seg-bad'), ('MIT', 18, 'ax-seg2'), ('CC-BY 4.0', 17, 'ax-seg2'),
             ('Apache 2.0', 15, 'ax-seg2'), ('CC-BY-NC-SA', 12, 'ax-seg2'), ('CC-BY-SA', 9, 'ax-seg2'), ('Others', 45, 'ax-seg3')]
    BW, Y, BH = 1696, 210, 150
    o, x, segs, labs = [], 0, [], []
    for i, (lab, n, c) in enumerate(parts):
        w = BW * n / 321
        segs.append(r(round(x, 1), Y, round(w - 4, 1), BH, c, 8))
        if n >= 27:
            labs.append(t(x + 4, Y + BH + 56, f'{n}', 'ax-big-s' + (' ax-bad' if lab == 'Unknown' else '')))
            labs.append(t(x + 4, Y + BH + 92, lab, 'ax-l'))
        x += w
    ox = BW * 205 / 321
    o.append(t(0, Y - 30, '321 SOURCES, ONE BAR', 'lbl-eyebrow'))
    o.append(g(segs, m='grow', extra=FBL))
    o.append(g(labs))
    legend = [t(ox, Y - 30, 'OPEN LICENCES · 71', 'lbl-eyebrow')]
    for k, (lab, n, _) in enumerate(parts[2:7]):
        legend.append(t(ox + 4, Y + BH + 46 + k * 34, lab, 'ax-l'))
        legend.append(t(ox + 360, Y + BH + 46 + k * 34, f'{n}', 'ax-num-s', 'end'))
    o.append(g(legend))
    o.append(g([tl(0, 590, ['27 sources have an unknown licence.', 'They are flagged in the registry, not hidden.'], 'ax-callout', 'start', 36)], step=1))
    o.append(g([t(BW, 600, '60+', 'ax-big', 'end'), tl(BW, 640, ['open course sites linked as extra reading,', 'like cp-algorithms, d2l and MDN'], 'ax-s', 'end', 26)], step=2))
    return stage(''.join(o))


# A15 · transcript reading: one real transcript, degraded the way phones degrade it, with the read rate under each.
T_A15 = 'Transcript reading holds up until a photo is badly blurred.'


def a15():
    conds = [('Clean PDF', 100, ''), ('Phone photo', 100, ''), ('Dust and grain', 100, 'ax-f-grain'), ('Turned by the camera', 100, 'ax-f-rot'),
             ('Upside down', 100, 'ax-f-flip'), ('Very dark', 99, 'ax-f-dark'), ('Sideways, left', 87.5, 'ax-f-left'), ('Sideways, right', 83, 'ax-f-right'),
             ('Heavy blur', 27.5, 'ax-f-blur'), ('Tiny, low-quality JPEG', 21.4, 'ax-f-tiny')]
    o = []
    cw, gap = 152, 17.6
    for i, (lab, v, f) in enumerate(conds):
        x = i * (cw + gap)
        bad = v < 50
        blk = [f'<svg x="{x}" y="40" width="{cw}" height="196" viewBox="0 0 152 196" overflow="hidden"><g class="ax-page {f}">'
               f'<rect x="10" y="8" width="132" height="180" rx="6" class="ax-paper"/>' +
               ''.join(f'<rect x="22" y="{30 + k * 15}" width="{60 + (k * 37) % 50}" height="6" rx="3" class="ax-ink-line"/>'
                       f'<rect x="{112}" y="{30 + k * 15}" width="18" height="6" rx="3" class="ax-ink-line"/>' for k in range(9)) +
               '</g></svg>']
        bh = 300 * v / 100
        blk.append(r(x + 26, 600 - bh, 100, bh, 'ax-bar' + (' ax-bar-bad' if bad else ''), 8, FBB + ' data-m="grow-y"'))
        blk.append(t(x + 76, 590 - bh, f'{v:g}%', 'ax-num-s' + (' ax-bad' if bad else ''), 'middle'))
        blk.append(tl(x + 76, 640, lab.split(', ') if ', ' in lab else _wrap(lab, 13), 'ax-s', 'middle', 24))
        o.append(g(blk))
    o.append(t(0, 20, 'FIELDS READ RIGHT: CODE, TERM, CREDITS, GRADE · MADE-UP TRANSCRIPTS', 'lbl-eyebrow'))
    o.append(ln(0, 600, W, 600, 'ax-hair'))
    return stage(g(o, extra='data-cascade="rise"'))


def _wrap(s, n):
    words, out, cur = s.split(' '), [], ''
    for w in words:
        if len(cur) + len(w) + 1 > n and cur:
            out.append(cur); cur = w
        else:
            cur = (cur + ' ' + w).strip()
    out.append(cur)
    return out


# NEW after A15 · content pipeline: a student's PDF becomes cited, tagged notes in seven steps.
N_PIPE = 'A student’s PDF becomes cited notes in seven steps, and code checks every tag.'


def page(x, y, w, h, lines=9, tag=None, c=''):   # a paper page drawn natively: the document itself, not a box
    o = [f'<g class="{c}">', r(x, y, w, h, 'ax-paper', 6)]
    for k in range(lines):
        yy = y + 26 + k * (h - 46) / max(lines - 1, 1)
        o.append(r(x + 16, round(yy, 1), (w - 60) * (0.55 + ((k * 37) % 40) / 100), 6, 'ax-ink-line', 3))
    if tag:
        o.append(r(x + w - 64, y + h - 40, 52, 26, 'ax-tagbg', 5) + t(x + w - 38, y + h - 21, tag, 'ax-tag', 'middle'))
    return ''.join(o) + '</g>'


def pipe():
    steps = [('Seen before?', 'the same file is skipped', 'code'), ('Read pages', 'the model reads page images', 'model'),
             ('Strip names', 'names, roll numbers out', 'code'), ('On topic?', 'far from the graph: turned away', 'code'),
             ('Find course', '3 courses, then skills', 'model'), ('Tag parts', 'the model tags, code checks', 'both'),
             ('Save', 'all or nothing', 'code')]
    o = []
    X0, SP, Y = 300, 168, 400
    o.append(page(0, Y - 130, 190, 250, 10, 'PDF'))
    o.append(t(95, Y + 160, 'a student’s upload', 'ax-s', 'middle'))
    o.append(p(f'M206 {Y} H {X0 + SP * 6 + 90}', 'ax-rail', 'marker-end="url(#ax-tip)"'))
    for i, (h, sub, who) in enumerate(steps):
        x = X0 + i * SP
        blk = []
        if who == 'model':
            blk.append(ci(x, Y, 20, 'ax-node-m'))
        elif who == 'both':
            blk += [ci(x, Y, 20, 'ax-node-m'), ci(x, Y, 9, 'ax-node-c')]
        else:
            blk.append(ci(x, Y, 13, 'ax-node-c'))
        blk.append(t(x, Y - 210, f'{i + 1}', 'ax-step', 'middle'))
        blk.append(tl(x, Y - 170, _wrap(h, 14), 'ax-h4', 'middle', 28))
        blk.append(tl(x, Y - 128, _wrap(sub, 14), 'ax-s', 'middle', 25))
        o.append(g(blk))
    # the two exits: a duplicate is skipped, an off-topic file is turned away
    o.append(g([p(f'M{X0} {Y + 16} V {Y + 150}', 'ax-wire ax-bad-w', 'marker-end="url(#ax-tip-b)"'),
                t(X0, Y + 180, 'skipped', 'ax-s ax-bad', 'middle'),
                p(f'M{X0 + SP * 3} {Y + 16} V {Y + 150}', 'ax-wire ax-bad-w', 'marker-end="url(#ax-tip-b)"'),
                t(X0 + SP * 3, Y + 180, 'turned away', 'ax-s ax-bad', 'middle')], step=1))
    o.append(g([ci(12, 28, 10, 'ax-node-c'), t(32, 35, 'code', 'ax-l'), ci(120, 28, 14, 'ax-node-m'), t(144, 35, 'the model', 'ax-l')]))
    # the result: a note, cited to its pages, with tags code kept or refused
    RX, RY = 1420, 250
    res = [t(RX, RY - 22, 'SAVED · ILLUSTRATIVE', 'lbl-eyebrow'), r(RX, RY, 276, 330, 'ax-stock', 18),
           ic('notes', RX + 22, RY + 24, 26), t(RX + 60, RY + 46, 'Hashing notes', 'ax-h4'),
           t(RX + 22, RY + 92, 'part 1 · page 3', 'ax-s'), t(RX + 22, RY + 122, 'part 2 · page 4', 'ax-s')]
    for k, (tag, ok) in enumerate((('Hash maps', True), ('Rolling hash', True), ('Graph search', False))):
        yy = RY + 176 + k * 48
        res.append(r(RX + 22, yy - 26, 232, 38, 'ax-chip' + ('' if ok else ' ax-chip-x'), 19))
        res.append(t(RX + 44, yy, tag, 'ax-l' if ok else 'ax-l ax-strike'))
        res.append(t(RX + 236, yy, '✓' if ok else '✕', 'ax-l ' + ('ax-good' if ok else 'ax-bad'), 'end'))
    o.append(g(res, step=2))
    o.append(g([t(0, 690, 'Every tag the model suggests is checked by code. Tags no person has reviewed stay marked as proposed.', 'lbl-caption')], step=2))
    return stage(g(o, extra='data-cascade="rise"') if False else ''.join(o))



# ═════════════════════════════════════════════════════ ENGINEERING ══════════════════════════════════════════════════
def mod(x, y, name, model=False, c='ax-l'):   # a module row: ring = calls the model, dot = plain code
    return (ci(x + 9, y - 7, 8, 'ax-node-m' if model else 'ax-node-c') if model else ci(x + 9, y - 7, 6, 'ax-node-c')) + t(x + 32, y, name, c)


# E1 (A33 slot) · the whole system, with the real tools' logos
T_A33 = 'One agent turn, step by step.'
N_SYS = 'Plux runs as one app, one API and one database, with a single call out.'


def system():
    o = [r(0, 40, 1318, 690, 'ax-dash', 30), t(32, 86, 'ONE MACHINE · ONE COMPOSE FILE · NO GPU', 'lbl-eyebrow'), logo('docker', 1254, 58, 40, 'ax-logo-2')]
    cols = [(40, ['nextdotjs', 'react', 'webassembly'], 'The student’s browser', [('Today, chat and the board', False), ('Speech-to-text runs here', False), ('Admin and the time machine', False)]),
            (470, ['fastapi', 'python', 'pydantic'], 'One API', [('Agent loop', True), ('Core loop: grade, prove, review', False), ('Planner: a solver keeps every rule', False), ('Checks on every sentence', False), ('PDF reader for notes', True)]),
            (950, ['postgresql'], 'Postgres', [('Graph, notes and vectors', False), ('Memory, plans and logs', False), ('Slots and caches too', False), ('The only store', False)])]
    for k, (x, logos, title, rows) in enumerate(cols):
        blk = [logo(n, x + j * 64, 130, 44) for j, n in enumerate(logos)]
        blk.append(t(x, 232, title, 'ax-h3'))
        for j, (name, m) in enumerate(rows):
            blk.append(mod(x, 290 + j * 48, name, m))
        o.append(g(blk, step=None if k == 0 else k))
    o.append(g([p('M380 210 H 452', 'ax-wire', 'marker-end="url(#ax-tip)"'), p('M462 230 H 390', 'ax-wire', 'marker-end="url(#ax-tip)"'),
                t(416, 196, 'turns in', 'ax-s', 'middle'), t(416, 262, 'events out', 'ax-s', 'middle')], step=1))
    o.append(g([p('M860 220 H 932', 'ax-wire', 'marker-end="url(#ax-tip)"'), p('M942 240 H 870', 'ax-wire', 'marker-end="url(#ax-tip)"'), t(901, 206, 'SQL', 'ax-s', 'middle')], step=2))
    # the door on the frame edge and the one call out
    o.append(g([p('M540 510 V 600 H 1300', 'ax-wire ax-acc-w'), t(900, 586, 'every model call, foreground or background', 'ax-s', 'middle'),
                r(1306, 530, 24, 140, 'ax-door', 12), p('M1336 600 H 1478', 'ax-wire ax-acc-w', 'marker-end="url(#ax-tip-a)"'),
                t(1290, 548, 'Model door', 'ax-h4 ax-acc', 'end'), tl(1284, 640, ['strips personal details,', 'caches, 8 calls at once'], 'ax-s', 'end', 25),
                ci(1560, 600, 76, 'ax-ghost'), logo('openai', 1536, 576, 48), t(1560, 704, 'GPT-5.6 Terra', 'ax-h4', 'middle'), t(1560, 730, 'and text-embedding-3-large', 'ax-s', 'middle'), t(1560, 755, 'the only calls out', 'ax-s', 'middle')], step=3))
    o.append(g([ci(40 + 9, 693, 8, 'ax-node-m'), t(72, 700, 'calls the model', 'ax-l'), ci(300, 693, 6, 'ax-node-c'), t(322, 700, 'plain code', 'ax-l')]))
    return stage(''.join(o))


# E2 · one turn, in order, with the limits code sets on it
N_TURN = 'One turn: code first, one bounded model loop, then code checks every sentence.'


def turn():
    steps = [('lock', 'Guard', ['abuse and distress get', 'a fixed reply, no model']), ('route', 'Pick the lane', ['main, side or', 'off the record']),
             ('pack', 'Build context', ['facts re-read from', 'records every turn']), ('spark', 'Model loop', ['up to 4 model calls', 'and 5 tool calls']),
             ('check', 'Check sentences', ['no source? one', 'deeper pass']), ('database', 'Save or drop', ['saved only if nothing', 'fell back'])]
    o, SP, Y = [], 286, 150
    o.append(p(f'M60 {Y} H {60 + SP * 5}', 'ax-rail'))
    for i, (icn, h, sub) in enumerate(steps):
        x = 60 + i * SP
        hero = h == 'Model loop'
        blk = [ci(x, Y, 46, 'ax-goal' if hero else 'ax-stock'), ic(icn, x - 15, Y - 15, 30, 'ax-ic-a' if hero else 'ax-ic'),
               t(x, Y + 92, h, 'ax-h4', 'middle'), tl(x, Y + 128, sub, 'ax-s', 'middle', 26)]
        o.append(g(blk))
    # presearch rides beside the context build
    o.append(g([p(f'M{60 + SP * 2 - 30} {Y - 56} C {60 + SP * 2 - 30} {Y - 100}, {60 + SP * 3 - 60} {Y - 100}, {60 + SP * 3 - 40} {Y - 56}', 'ax-wire', 'marker-end="url(#ax-tip)"'),
                t(60 + SP * 2.5, Y - 106, 'presearch runs beside it, 1.2 s at most', 'ax-s', 'middle')], step=1))
    # the limits, as a ruler of the turn's own clock
    RY, X0, PX = 520, 60, 78
    ruler = [ln(X0, RY, X0 + 20 * PX, RY, 'ax-rule')]
    for k in range(0, 21, 2):
        ruler.append(ln(X0 + k * PX, RY - 8, X0 + k * PX, RY + 8, 'ax-rule'))
        ruler.append(t(X0 + k * PX, RY + 40, f'{k} s', 'ax-s', 'middle'))
    o.append(g(ruler, step=2))
    marks = [(3.7, 'average turn', 'ax-acc', -1), (7.1, '95 in 100 done', '', -1), (12, 'no new model round', '', 1), (20, 'hard stop: code writes the reply', 'ax-bad', 1)]
    mk = []
    for v, lab, c, side in marks:
        x = X0 + v * PX
        mk.append(ln(x, RY - 70, x, RY, 'ax-mark ' + c))
        mk.append(t(x, RY - 104, f'{v:g} s', 'ax-h4 ' + c, 'end' if v == 20 else 'middle'))
        mk.append(t(x, RY - 80, lab, 'ax-s', 'end' if v == 20 else 'middle'))
    o.append(g(mk, step=2))
    o.append(g([t(X0, 680, '88 scripted turns for 4 students: 34 needed no model loop at all, 0 repeated a tool call.', 'lbl-caption')], step=3))
    return stage(''.join(o))


# E3 · context per call, as the stack the model actually reads
N_CTX = 'Every call gets the same stack of context, with the stable part cached.'


def context():
    rows = [('Rules and persona', 1200, 1, 'c'), ('Tone', 250, 1, 'c'), ('The 15 tools', 1400, 0, 'c'), ('Student card', 800, 1, ''),
            ('Memory index, last time', 800, 0, ''), ('Session goal', 60, 0, ''), ('Thread summary', 2000, 0, ''), ('Recent turns, word for word', 35000, 0, ''),
            ('Plan, page and focus', 2300, 0, ''), ('Note passages', 2000, 0, ''), ('Memory details', 1200, 0, ''), ('The student’s message', 400, 1, '')]
    o = [t(0, 22, 'WHAT THE MODEL READS, TOP TO BOTTOM · TOKENS, AT MOST', 'lbl-eyebrow')]
    Y0, RH, BX, BW = 50, 52, 330, 400
    rr = []
    for j, (lab, n, keep, cache) in enumerate(rows):
        y = Y0 + j * RH
        w = BW * min(n, 2400) / 2400
        rr.append(g([t(BX - 20, y + 30, lab, 'ax-l', 'end'),
                     r(BX, y + 12, max(w, 6), 26, 'ax-bar-acc' if cache else 'ax-bar', 6, FBL + ' data-m="grow"'),
                     (p(f'M{BX + w - 46} {y + 6} l10 38 M{BX + w - 30} {y + 6} l10 38', 'ax-break') if n > 2400 else ''),
                     t(BX + max(w, 6) + 14, y + 33, f'{n:,}', 'ax-num-s'),
                     (ic('lock', BX + max(w, 6) + 90, y + 14, 20, 'ax-ic3') if keep else '')]))
    o.append(g(rr, extra='data-cascade="rise"'))
    o.append(g([p(f'M{BX + 480} {Y0 + 12} h 16 v {RH * 3 - 12} h -16', 'ax-wire ax-acc-w'),
                tl(BX + 512, Y0 + 50, ['Cached by the provider:', 'about 2,700 tokens at', 'about a tenth of the price'], 'ax-s', 'start', 25)], step=1))
    o.append(t(0, 720, 'The lock marks blocks that are never cut. Goal, plan and evidence are re-read from records, so no summary can lose them.', 'lbl-caption'))
    # right: ceilings and the test that chose word-for-word turns
    RX = 1130
    right = [t(RX, 22, 'CEILING PER CALL', 'lbl-eyebrow')]
    for k, (lab, n) in enumerate((('Main call', 50000), ('Role play', 6000), ('Side question', 5000))):
        y = 60 + k * 58
        right += [t(RX, y + 24, lab, 'ax-l'), r(RX + 170, y + 6, 290 * n / 50000, 24, 'ax-bar', 6, FBL + ' data-m="grow"'), t(RX + 182 + 290 * n / 50000, y + 26, f'{n:,}', 'ax-num-s')]
    right.append(t(RX, 290, 'WHY RECENT TURNS STAY WORD FOR WORD', 'lbl-eyebrow'))
    right.append(t(RX, 322, 'Answers about earlier chat, scored 0 to 1', 'ax-s'))
    for k, (lab, v, note, c) in enumerate((('Recent turns + a summary', 0.94, '851 tokens', 'ax-bar-acc'), ('The full chat', 1.00, '2,120 tokens', 'ax-bar'), ('A memory card only', 0.50, 'loses facts that changed', 'ax-bar-bad'))):
        y = 350 + k * 100
        right += [t(RX, y + 26, lab, 'ax-h4'), r(RX, y + 40, 400 * v, 24, c, 6, FBL + ' data-m="grow"'), t(RX + 400 * v + 12, y + 60, f'{v:.2f}', 'ax-num-s'),
                  t(RX, y + 92, note, 'ax-s')]
    o.append(g(right, step=2))
    return stage(''.join(o))


# E4 · the 15 tools: the model picks, code runs
N_TOOLS = 'The model picks from 15 tools; code checks and runs every call.'
T_A46 = '15 tools ask code to act; none of them writes a plan.'


def tools():
    groups = [('PLAN', [('Propose a plan change', 'propose_change', 1), ('Start a check', 'start_check', 0), ('Show cards', 'show_cards', 0), ('Open a lesson', 'open_lesson', 0), ('Start a practice mode', 'start_modality', 0)]),
              ('KNOWLEDGE', [('Explain a card’s path', 'explain_path', 0), ('Search the notes', 'search_notes', 0)]),
              ('MEMORY', [('Remember', 'remember', 1), ('Recall', 'recall', 0), ('Forget', 'forget', 1)]),
              ('STUDENT', [('Update the profile', 'update_profile', 1), ('Ask a choice', 'ask_choice', 0)]),
              ('ADD-ONS', [('Cost a goal switch', 'rehearse_switch', 0), ('End a role play', 'end_roleplay', 0), ('Attach a figure', 'attach_figure · off for now', 0)])]
    o = []
    # left: one call's path
    path = [('spark', 'The model picks a tool', 'and fills in its arguments'), ('check', 'Strict schema', 'bad arguments come back as an error'),
            ('route', 'Lane gate', 'side lane: 3 tools · off the record: none'), ('code', 'Code runs it', 'inside the 20 s turn'),
            ('pen', 'Writes wait', 'saved only when the turn ends well'), ('arrow', 'One result shape', 'data, or one kind of error')]
    for k, (icn, h, sub) in enumerate(path):
        y = 50 + k * 112
        o.append(g([ci(24, y, 24, 'ax-stock' if k else 'ax-goal'), ic(icn, 12, y - 12, 24, 'ax-ic-a' if k == 0 else 'ax-ic'), t(66, y - 4, h, 'ax-h4'), t(66, y + 26, sub, 'ax-s'),
                    (ln(24, y + 26, 24, y + 86, 'ax-rule') if k < 5 else '')]))
    # right: the keys
    X0, KW, KH, GX, GY = 560, 360, 82, 24, 18
    keys, col, row = [], 0, 0
    pos = [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4), (1, 0), (1, 1), (1, 2), (1, 3), (1, 4), (2, 0), (2, 1), (2, 2), (2, 3), (2, 4)]
    flat = [(gn, k) for gn, ks in groups for k in ks]
    heads = {0: 'PLAN', 5: 'KNOWLEDGE', 7: 'MEMORY', 10: 'STUDENT', 12: 'ADD-ONS'}
    for idx, ((gn, (name, code, writes)), (c, rw)) in enumerate(zip(flat, pos)):
        x = X0 + c * (KW + GX)
        y = 40 + rw * (KH + GY) + (0 if c == 0 else 0)
        kk = [r(x, y, KW, KH, 'ax-key', 14), t(x + 22, y + 36, name, 'ax-h4'), t(x + 22, y + 64, code, 'ax-mono')]
        if writes:
            kk.append(ic('pen', x + KW - 40, y + 14, 22, 'ax-ic-a'))
        keys.append(g(kk))
    o.append(g(keys, extra='data-cascade="rise"'))
    o.append(g([ic('pen', X0, 556, 22, 'ax-ic-a'), t(X0 + 34, 574, 'writes something; pasted text switches these off for the turn', 'ax-l'),
                t(X0, 640, '12 core tools plus 3 add-ons. We hold the core at 12, so the model picks reliably.', 'lbl-caption'),
                t(X0, 676, 'Honest gap: five kinds of plan change are accepted but don’t change the plan yet.', 'lbl-caption')], step=1))
    return stage(''.join(o))


# E5 (A35 slot) · retrieval: graph first, then rank only inside the scope
T_A35 = 'Search uses 768-dimension embeddings plus word search.'
N_RET = 'Search finds the right skills first, then ranks notes only inside them.'


def retrieval():
    o = []
    o.append(g([r(0, 120, 280, 120, 'ax-bubble', 22), tl(24, 168, ['How do hash maps', 'handle collisions?'], 'ax-q', 'start', 32), t(0, 100, 'A STUDENT ASKS', 'lbl-eyebrow')]))
    lists = [('By words', 'name, then alias, then text'), ('By meaning', 'one embedding, 768 numbers'), ('By where you are', 'skills you are working on')]
    L = []
    for k, (h, sub) in enumerate(lists):
        y = 60 + k * 120
        L += [p(f'M282 180 C 330 180, 330 {y + 20}, 380 {y + 20}', 'ax-wire'), t(392, y + 16, h, 'ax-h4'), t(392, y + 44, sub, 'ax-s'),
              p(f'M690 {y + 20} C 730 {y + 20}, 730 180, 770 180', 'ax-wire')]
    o.append(g(L, step=1))
    o.append(g([ci(800, 180, 30, 'ax-goal'), t(800, 304, 'one ranked list,', 'ax-s', 'middle'), t(800, 330, 'at most 10 skills', 'ax-s', 'middle')], step=1))
    o.append(g([mx(380, 366, 540, 96, tex(r'\text{score}(s) = \sum_{\text{3 lists}} \frac{1}{30 + \text{rank}(s)}', True), 28)], step=1))
    # a small graph; the scope lights up around the found skill
    import math
    nodes = [(1060, 180, 1), (980, 90, 2), (1150, 100, 2), (1180, 250, 2), (1000, 290, 2), (1290, 170, 3), (900, 330, 3), (1240, 330, 3), (1300, 60, 3), (940, 30, 3)]
    edges = [(0, 1), (0, 2), (0, 3), (0, 4), (2, 5), (4, 6), (3, 7), (2, 8), (1, 9)]
    G = [ci(1080, 175, 150, 'ax-scope')]
    G += [ln(nodes[a][0], nodes[a][1], nodes[b][0], nodes[b][1], 'ax-rule') for a, b in edges]
    for (x, y, d) in nodes:
        G.append(ci(x, y, 14 if d == 1 else 9, 'ax-node-acc' if d == 1 else ('ax-node-c' if d == 2 else 'ax-node-dim')))
    G += [t(1080, 360, 'walk the graph: needs-first skills,', 'ax-s', 'middle'), t(1080, 386, 'the topic and its neighbours', 'ax-s', 'middle')]
    o.append(g([p('M832 180 H 900', 'ax-wire', 'marker-end="url(#ax-tip)"')] + G, step=2))
    # passages
    P = [p('M1236 180 H 1380', 'ax-wire', 'marker-end="url(#ax-tip)"'), t(1400, 40, 'NOTES, RANKED INSIDE', 'lbl-eyebrow')]
    for k in range(4):
        y = 64 + k * 68
        P += [r(1400, y, 296, 54, 'ax-stock', 12), r(1418, y + 16, 120 + (k * 41) % 70, 8, 'ax-ink-line2', 4), r(1418, y + 32, 80 + (k * 53) % 70, 8, 'ax-ink-line2', 4),
              t(1678, y + 34, f'p. {[14, 15, 3, 7][k]}', 'ax-s', 'end')]
    P.append(tl(1400, 366, ['4 passages, or nothing:', 'below the floor, Plux cites nothing'], 'ax-s', 'start', 26))
    o.append(g(P, step=3))
    # measured: two dumbbells
    D = [t(0, 470, 'FOUND IN THE TOP 5, ON 42 STUDENT-WORDED QUESTIONS', 'lbl-eyebrow')]
    X0, X1 = 330, 1500
    sc = lambda v: X0 + (v - 50) / 50 * (X1 - X0)
    for k, (lab, a, b) in enumerate((('The right skill', 83.3, 90.5), ('The right note', 64.3, 85.7))):
        y = 540 + k * 88
        D += [t(0, y + 8, lab, 'ax-h4'), ln(sc(50), y, sc(100), y, 'ax-rule'), ln(sc(a), y, sc(b), y, 'ax-dumb'),
              ci(sc(a), y, 10, 'ax-node-dim'), ci(sc(b), y, 12, 'ax-node-acc'),
              t(sc(a) - 8, y - 22, f'{a}% words only', 'ax-s', 'end'), t(sc(b) + 8, y - 22, f'{b}% graph first', 'ax-h4 ax-acc')]
    D += [t(sc(50), 708, '50%', 'ax-s', 'middle'), t(sc(100), 708, '100%', 'ax-s', 'middle')]
    o.append(g(D, step=4))
    return stage(''.join(o))


# E6 · grounding: every taught fact carries its source, or the reply says so
N_CITE = 'Every fact Plux teaches carries its source, or the reply says it has none.'


def cites():
    o = [t(0, 22, 'A REPLY, AS THE STUDENT SEES IT · ILLUSTRATIVE', 'lbl-eyebrow')]
    o.append(r(0, 50, 900, 420, 'ax-bubble', 28))
    o.append(tl(36, 112, ['Open addressing puts a clashing key in the', 'next free slot.'], 'ax-reply', 'start', 40))
    o.append(r(36 + 196, 138, 44, 32, 'ax-cite', 8) + t(36 + 218, 161, '1', 'ax-cite-t', 'middle'))
    o.append(tl(36, 222, ['Chaining keeps a short list at each slot.'], 'ax-reply', 'start', 40))
    o.append(r(36 + 586, 196, 44, 32, 'ax-cite', 8) + t(36 + 608, 219, '2', 'ax-cite-t', 'middle'))
    o.append(g([t(36, 290, 'Hash maps always run in constant time.', 'ax-reply ax-cut'), ln(36, 280, 650, 280, 'ax-cut-line'),
                t(672, 290, 'removed: no source', 'ax-s ax-bad')], step=1))
    o.append(ln(36, 330, 864, 330, 'ax-rule'))
    o.append(g([r(36, 352, 380, 46, 'ax-chip', 23), t(58, 382, '1  Data structures notes, p. 14', 'ax-l'),
                r(432, 352, 300, 46, 'ax-chip', 23), t(454, 382, '2  Past paper, Q3', 'ax-l')]))
    o.append(t(36, 440, 'Sources show as chips under the reply.', 'ax-s'))
    o.append(g([r(0, 520, 900, 120, 'ax-bubble', 28), t(36, 572, 'What’s the best laptop for coding?', 'ax-reply'),
                r(36, 594, 236, 34, 'ax-chip-dim', 17), t(54, 618, 'Not from your notes', 'ax-s')], step=2))
    rules = [('Every [1], [2] must point to a note found in this turn.', 'check'), ('“A needs B” stays only if the graph has that link.', 'graph'),
             ('A record number stays only if it was shown this turn.', 'list'), ('No source? One deeper pass searches the notes again.', 'magnifier'),
             ('Still nothing? The reply is marked, not invented.', 'tag')]
    R = [t(980, 22, 'WHAT CODE CHECKS, SENTENCE BY SENTENCE', 'lbl-eyebrow')]
    for k, (txt, icn) in enumerate(rules):
        y = 80 + k * 76
        R += [ic(icn, 980, y - 22, 26), tl(1024, y, _wrap(txt, 40), 'ax-l', 'start', 28)]
    o.append(g(R, extra='data-cascade="rise"'))
    o.append(g([ln(980, 500, W, 500, 'ax-rule'), t(980, 560, '23%', 'ax-big-s'), t(1110, 545, 'of false claims caught when the wording varies,', 'ax-l'),
                t(1110, 575, '0% of good ones blocked. Target: 95% and 2%.', 'ax-l'), t(980, 630, 'With plain wording, it catches 97 of 100 false prerequisite claims.', 'ax-s')], step=3))
    return stage(''.join(o))


# E7 (A36 slot) · the graph is two tables; walks are plain recursive SQL
T_A36 = 'We tested a graph database and kept plain SQL.'
N_SQL = 'The whole graph is two Postgres tables, walked in plain SQL.'


def table_glyph(x, y, name, cols, rows, w=440, cw=None):
    cw = cw or [(w - 40) / len(cols)] * len(cols)
    o = [r(x, y, w, 100 + 40 * len(rows), 'ax-stock', 14), t(x + 20, y + 34, name, 'ax-mono ax-ink'), logo('postgresql', x + w - 44, y + 12, 26, 'ax-logo-2'),
         ln(x, y + 52, x + w, y + 52, 'ax-rule')]
    xs = [x + 20 + sum(cw[:i]) for i in range(len(cols))]
    for i, c in enumerate(cols):
        o.append(t(xs[i], y + 84, c, 'ax-s'))
    for k, row in enumerate(rows):
        for i, v in enumerate(row):
            o.append(t(xs[i], y + 124 + k * 40, v, 'ax-mono'))
    return ''.join(o)


def graphsql():
    o = [g([table_glyph(0, 40, 'kg_nodes', ['id', 'kind'], [('softmax', 'skill'), ('sigmoid_log_loss', 'skill'), ('logistic_regression', 'topic'), ('machine_learning', 'course')], cw=[270, 130]),
            table_glyph(0, 370, 'kg_edges', ['from → to', 'type'], [('softmax → sigmoid_log…', 'requires'), ('sigmoid… → max_likelihood', 'requires'), ('softmax → logistic_reg…', 'part_of'), ('question → softmax', 'tests')], cw=[300, 100])])]
    # a recursive walk, depth by depth, ranked by 1 / depth
    W1 = [t(520, 40, 'WHAT ONE WALK DOES', 'lbl-eyebrow'),
          r(520, 70, 250, 64, 'ax-stock ax-ring', 16), t(544, 110, 'Softmax', 'ax-h4'),
          p('M770 102 C 830 102, 830 200, 880 200', 'ax-wire', 'marker-end="url(#ax-tip)"'), r(884, 170, 300, 64, 'ax-stock', 16), t(908, 210, 'Sigmoid and log loss', 'ax-h4'),
          p('M1184 202 C 1240 202, 1240 300, 1290 300', 'ax-wire', 'marker-end="url(#ax-tip)"'), r(1294, 270, 300, 64, 'ax-stock', 16), t(1318, 310, 'Maximum likelihood', 'ax-h4'),
          mx(884, 244, 300, 40, 'step 1 · ' + tex(r'\text{weight} = 1'), 22, 'ax-tex-s'), mx(1294, 344, 320, 40, 'step 2 · ' + tex(r'\text{weight} = 1/2'), 22, 'ax-tex-s'),
          mx(520, 250, 340, 80, tex(r'\text{weight} = \frac{1}{\text{steps out}}', True), 28, '', 'start'),
          t(520, 190, 'needs first, 2 steps out,', 'ax-s'), t(520, 216, 'never looping back', 'ax-s')]
    o.append(g(W1, step=1))
    B = [t(520, 470, 'SAME 30 QUESTIONS, BOTH 30 OF 30 RIGHT · TIME PER WALK', 'lbl-eyebrow')]
    for k, (lab, ms, c) in enumerate((('Plain SQL in Postgres', 0.7, 'ax-bar-acc'), ('A graph database', 23.8, 'ax-bar'))):
        y = 510 + k * 80
        B += [t(520, y + 26, lab, 'ax-h4'), r(840, y + 4, max(700 * ms / 23.8, 8), 32, c, 6, FBL + ' data-m="grow"'), t(840 + max(700 * ms / 23.8, 8) + 14, y + 30, f'{ms:g} ms', 'ax-num-s' + (' ax-acc' if k == 0 else ''))]
    B.append(t(520, 700, 'One store means one backup, one transaction to forget a student, and one place for vectors.', 'lbl-caption'))
    o.append(g(B, step=2))
    return stage(''.join(o))


# E8 (A37 slot) · the model door, and how code covers every failure
T_A37 = 'When the model is slow or down, the product keeps going.'
N_DOOR = 'Every model call leaves through one door, and code covers every failure.'


def door():
    steps = [('Known call?', ['unknown types', 'are refused, free']), ('Strip details', ['before the cache', 'and the log']), ('Answer cache', ['per student; never', 'for live turns']),
             ('8 slots', ['wait 1.5 s', 'at most']), ('Breaker', ['5 failures a minute:', 'pause 30 s']), ('One client', ['2 retries,', 'then give up']), ('Provider', ['the only', 'call out'])]
    o, X0, SP, Y = [], 60, 250, 230
    o.append(p(f'M0 {Y} H {X0 + SP * 6 + 40}', 'ax-wire ax-acc-w', 'marker-end="url(#ax-tip-a)"'))
    for i, (h, sub) in enumerate(steps):
        x = X0 + i * SP
        last = i == 6
        blk = [r(x - 7, Y - 70, 14, 140, 'ax-post' if not last else 'ax-post-acc', 7), t(x, Y - 96, h, 'ax-h4', 'middle'), tl(x, Y + 106, sub, 'ax-s', 'middle', 25),
               t(x, Y - 132, f'{i + 1}', 'ax-step', 'middle')]
        o.append(g(blk))
    # failures fall to code, which still answers from the plan
    F = []
    for i in (3, 4, 5):
        x = X0 + i * SP
        F.append(p(f'M{x + 20} {Y + 160} C {x + 20} {Y + 220}, {x + 20} {Y + 250}, {x + 20} 520', 'ax-wire ax-bad-w', 'marker-end="url(#ax-tip-b)"'))
    F.append(t(X0 + 3 * SP + 40, Y + 210, 'busy, open or failed', 'ax-s ax-bad'))
    F += [r(X0 + 2 * SP, 530, 4 * SP, 84, 'ax-good-band', 16), ic('code', X0 + 2 * SP + 28, 558, 28, 'ax-ic-g'),
          t(X0 + 2 * SP + 72, 580, 'Code writes the reply from the plan. The student never waits 20 s.', 'ax-h4 ax-on-good')]
    o.append(g(F, step=1))
    o.append(g([t(0, 690, '34 of 88 real turns needed no model call at all.', 'lbl-caption'), t(W, 690, '500 model calls and 5,000 embeddings a day, at most.', 'lbl-caption', 'end')], step=2))
    return stage(''.join(o))


# E9 · scale, as the arithmetic, honestly labelled
N_SCALE = 'On paper, 8 model slots serve about 700 active students. We haven’t load-tested it.'


def scale():
    o = []
    rows = [(r'1{,}000\ \text{students} \times 20\ \text{turns a day} \times 3\ \text{model calls} = 60{,}000\ \text{calls a day}', 'ASSUMED USE'),
            (r'\frac{60{,}000\ \text{calls}}{\text{a 3-hour peak}} \approx 5.6\ \text{calls a second}', 'THE BUSIEST HOURS'),
            (r'5.6\ \text{a second} \times {\sim}2\ \text{s a call} \approx 11\ \text{calls in flight}', 'THE 2 S IS ASSUMED'),
            (r'1{,}000\ \text{students} \times \frac{8\ \text{slots}}{11\ \text{in flight}} \approx 700\ \text{active students a day}', 'SO 8 SLOTS COVER')]
    for k, (src, lab) in enumerate(rows):
        y = 10 + k * 168
        o.append(g([t(0, y + 22, lab, 'lbl-eyebrow'), mx(0, y + 40, 1180, 110, tex(src, True), 34, 'ax-acc' if k == 3 else '')], step=k if k else None))
    caches = [('Provider prefix', 'pack'), ('Answer cache', 'database'), ('Query embeddings', 'magnifier'), ('Seeded vectors', 'graph'), ('Lesson scenes', 'board'), ('Speech clips', 'sound')]
    C = [t(1260, 40, 'SIX CACHES', 'lbl-eyebrow')]
    for k, (lab, icn) in enumerate(caches):
        y = 80 + k * 58
        C += [ic(icn, 1260, y, 26), t(1302, y + 21, lab, 'ax-l')]
    C += [t(1260, 470, 'All state is in Postgres,', 'ax-l'), t(1260, 500, 'so any API process can', 'ax-l'), t(1260, 530, 'serve any turn.', 'ax-l')]
    o.append(g(C))
    o.append(g([t(1260, 620, 'NEXT LEVERS', 'lbl-eyebrow'), tl(1260, 656, ['a higher daily call cap, more slots,', 'a second provider'], 'ax-s', 'start', 26)], step=3))
    return stage(''.join(o))


# E10 (A38 slot) · time and cost, measured
T_A38 = 'Real agent turns: 3.7 s on average, 15.2 s at worst.'
T_A39 = 'What it costs, measured and estimated.'
N_TIME = 'A real turn takes 3.7 s on average and costs about half a rupee.'


def timecost():
    import math
    o = [t(0, 30, 'HOW LONG A REAL TURN TAKES', 'lbl-eyebrow')]
    RY, X0, PX = 230, 0, 80
    R = [ln(X0, RY, X0 + 20 * PX, RY, 'ax-rule')]
    for k in range(0, 21, 2):
        R += [ln(X0 + k * PX, RY - 8, X0 + k * PX, RY + 8, 'ax-rule'), t(X0 + k * PX, RY + 40, f'{k} s', 'ax-s', 'middle')]
    R.append(r(X0 + 12 * PX, RY - 100, 8 * PX, 200, 'ax-zone', 0))
    R.append(t(X0 + 12 * PX + 14, RY + 86, 'past 12 s: no new model round', 'ax-s'))
    o.append(g(R))
    for v, lab, c in ((3.7, 'average', 'ax-acc'), (7.1, '95 in 100', ''), (15.2, 'slowest: a full plan change', '')):
        x = X0 + v * PX
        o.append(g([ci(x, RY, 11, 'ax-node-acc' if c else 'ax-node-c'), t(x, RY - 52, f'{v:g} s', 'ax-num ' + c, 'middle'), t(x, RY - 24, lab, 'ax-s', 'middle')], m='place'))
    # cost on a log ladder
    o.append(t(0, 390, 'WHAT IT COSTS, ON A LOG SCALE · ₹92.5 TO THE DOLLAR', 'lbl-eyebrow'))
    LY, LX0, LX1 = 560, 0, 1600
    lg = lambda v: LX0 + (math.log10(v) + 2) / 5 * (LX1 - LX0)   # rupees, 0.01 to 1,000
    L = [ln(LX0, LY, LX1, LY, 'ax-rule')]
    for e, lab in ((-2, '₹0.01'), (-1, '₹0.1'), (0, '₹1'), (1, '₹10'), (2, '₹100'), (3, '₹1,000')):
        x = lg(10 ** e)
        L += [ln(x, LY - 8, x, LY + 8, 'ax-rule'), t(x, LY + 40, lab, 'ax-s', 'middle')]
    o.append(g(L))
    pts = [(0.0154, '₹0.015', 'a side question', '', 'measured'), (0.486, '₹0.49', 'a turn', 'ax-acc', 'measured'),
           (9.8, '~₹10', 'a student’s day', '', '₹0.49 × 20 turns ≈ ₹10'),
           (245, '≤ ₹245', 'a whole day', '', '₹0.49 × 500 calls, the cap = ₹245')]
    for k, (v, n, lab, c, note) in enumerate(pts):
        x = lg(v)
        o.append(g([ci(x, LY, 11, 'ax-node-acc' if c else 'ax-node-c'), t(x, LY - 70, n, 'ax-num ' + c, 'middle'), t(x, LY - 42, lab, 'ax-s', 'middle'),
                    t(x, LY + 78, note, 'ax-s', 'middle')], step=1 if k < 2 else 2))
    o.append(g([t(lg(245), LY + 112, 'an estimate', 'ax-s', 'middle')], step=2))
    return stage(''.join(o))

# A40 · safety, as the paths a message can take (the guard runs before any model call)
T_A40 = 'The safety rules that matter most live in code.'
N_SAFE = 'The safety rules that matter most run in code, before the model sees anything.'


def bubble(x, y, w, lines, c='ax-bubble', tc='ax-reply-s', lh=30):
    h = 28 + lh * len(lines)
    return r(x, y, w, h, c, 20) + tl(x + 22, y + 36, lines, tc, 'start', lh)


def safety():
    o = [t(0, 22, 'WHAT THE STUDENT TYPES', 'lbl-eyebrow'), t(700, 22, 'WHAT HAPPENS · ALL IN CODE', 'lbl-eyebrow')]
    cases = [('Something that sounds like distress', 'A fixed reply: this needs a person, not a study plan. Help lines show, and no nudges for 24 h.', 'model never called'),
             ('Abuse, the first time', '“That’s not okay. I’m here for your plan.”', 'model never called'),
             ('Abuse, again', 'The turn ends and is logged for the team.', 'model never called'),
             ('Pasted text with instructions in it', 'Tools that write anything are switched off for that turn.', 'model sees text, can’t act'),
             ('A course that doesn’t exist', 'Blocked against the course catalogue.', 'checked after the model'),
             ('An off-topic side question', 'Answered or declined, then back to the plan. None invented in 20.', 'measured')]
    for k, (inp, out, tag) in enumerate(cases):
        y = 54 + k * 108
        early = k < 3
        blk = [r(0, y, 560, 76, 'ax-bubble', 20), t(24, y + 46, inp, 'ax-l ax-ink'),
               p(f'M566 {y + 38} H 690', 'ax-wire' + (' ax-acc-w' if early else ''), 'marker-end="url(#ax-tip-a)"' if early else 'marker-end="url(#ax-tip)"'),
               tl(700, y + (46 if len(_wrap(out, 66)) == 1 else 32), _wrap(out, 66), 'ax-l', 'start', 30), t(W, y + 46, tag, 'ax-s' + (' ax-acc' if early else ''), 'end')]
        o.append(g(blk, step=None if k < 3 else 1))
    return stage(''.join(o))


# A49 · privacy: what the provider receives, and what stays
T_A49 = 'Personal details never reach the model provider.'


def privacy():
    o = [t(0, 22, 'WHAT LEAVES THE MACHINE · ILLUSTRATIVE', 'lbl-eyebrow')]
    # a message, redacted the way the gateway does it
    o.append(r(0, 50, 1000, 150, 'ax-bubble', 24))
    parts = [('Hi, my name is ', None), ('name', 130), (', roll number ', None), ('roll no.', 150), ('.', None)]
    x = 28
    for txt, wbar in parts:
        if wbar:
            o.append(g([r(x, 82, wbar, 40, 'ax-redact', 6), t(x + wbar / 2, 150, txt, 'ax-s ax-acc', 'middle')], m='fade', d=400))
            x += wbar + 6
        else:
            o.append(t(x, 112, txt, 'ax-reply'))
            x += len(txt) * 13.2
    o.append(t(28, 186, 'Email addresses, phone numbers and pasted keys go the same way.', 'ax-s'))
    # the gateway feeds three places, all redacted
    o.append(g([p('M1004 125 H 1090', 'ax-wire', 'marker-end="url(#ax-tip)"'), r(1094, 70, 18, 110, 'ax-door', 9),
                p('M1116 125 C 1180 125, 1180 70, 1240 70', 'ax-wire', 'marker-end="url(#ax-tip)"'), t(1252, 78, 'the answer cache', 'ax-l'),
                p('M1116 125 H 1240', 'ax-wire', 'marker-end="url(#ax-tip)"'), t(1252, 133, 'the call log', 'ax-l'),
                p('M1116 125 C 1180 125, 1180 180, 1240 180', 'ax-wire ax-acc-w', 'marker-end="url(#ax-tip-a)"'), t(1252, 188, 'the model provider', 'ax-l ax-ink'),
                t(1103, 222, 'one gateway', 'ax-s', 'middle')], step=1))
    kept = [('lock', 'Traces carry no prompt or reply text.'), ('close', 'Provider data collection is set to deny.'), ('offline', 'Telemetry is off.'),
            ('trash', 'Transcript files are read in memory, never stored.'), ('send', 'The model provider is the only call out.')]
    K = [t(0, 300, 'WHAT WE KEEP, AND WHAT WE DON’T', 'lbl-eyebrow')]
    for k, (icn, txt) in enumerate(kept):
        y = 340 + k * 64
        K += [ic(icn, 0, y - 22, 26), t(44, y, txt, 'ax-l')]
    o.append(g(K, extra='data-cascade="rise"'))
    # off the record: a native toggle
    T = [t(1000, 300, 'OFF THE RECORD', 'lbl-eyebrow'), r(1000, 330, 96, 52, 'ax-toggle', 26), ci(1070, 356, 20, 'ax-toggle-k'),
         t(1116, 366, 'one switch per chat', 'ax-h4'),
         tl(1000, 440, ['Nothing from the chat is stored: no turns,', 'no memories, no plan proposals.', 'It lives in memory: 20 messages, 2 hours.',
                        'Practice checks still count.', 'Model calls are logged as type, tokens and', 'cost only.'], 'ax-l', 'start', 34)]
    o.append(g(T, step=2))
    return stage(''.join(o))


# A47 · memory the student can see, change or erase (native rows, drawn like the product's)
T_A47 = 'Plux remembers, and the student can see, edit or erase it.'


def memory():
    o = [t(0, 22, 'WHAT PLUX KEEPS · THE STUDENT’S VIEW · ILLUSTRATIVE', 'lbl-eyebrow')]
    rows = [('clock', 'STUDIES BEST', 'After 9 pm', 'you said, in chat'), ('flag', 'GOING FOR', 'Product or founder', 'you said, onboarding'),
            ('bulb', 'LIKES', 'Worked examples first', 'you mentioned, in chat')]
    for k, (icn, lab, val, src) in enumerate(rows):
        y = 50 + k * 128
        gone = k == 2
        blk = [r(0, y, 940, 108, 'ax-row' + (' ax-row-gone' if gone else ''), 20), ic(icn, 26, y + 40, 26, 'ax-ic'), t(76, y + 38, lab, 'lbl-eyebrow'),
               t(76, y + 72, val, 'ax-h3' + (' ax-strike' if gone else '')), t(76, y + 98, src, 'ax-s'),
               r(640, y + 34, 116, 42, 'ax-pill', 21), t(698, y + 62, 'Edit', 'ax-l', 'middle'),
               r(770, y + 34, 140, 42, 'ax-pill' + (' ax-pill-on' if gone else ''), 21), t(840, y + 62, 'Forget', 'ax-l' + (' ax-ink' if gone else ''), 'middle')]
        o.append(g(blk))
    o.append(g([p('M940 360 C 1000 360, 1000 460, 940 470', 'ax-wire ax-acc-w', 'marker-end="url(#ax-tip-a)"') if False else '',
                t(0, 470, 'FORGET, IN ONE GO', 'lbl-eyebrow'),
                tl(0, 506, ['The row, its search vectors, the chat summaries and cached replies go together.',
                            'Only a fingerprint of the name stays, so it is never learned again.'], 'ax-l', 'start', 32)], step=1))
    o.append(g([t(0, 640, 'The student can also pause memory, forget everything, or download it all. At most 40 memories each.', 'lbl-caption')], step=1))
    N = [t(1060, 22, 'MEASURED', 'lbl-eyebrow'),
         t(1060, 104, '0.51 → 0.975', 'ax-big-s ax-acc'), tl(1060, 140, ['recall of reworded and Hinglish', 'questions about past chats'], 'ax-s', 'start', 26),
         t(1060, 292, '0 of 9', 'ax-big-s'), tl(1060, 328, ['planted traces left anywhere after', 'Forget: rows, logs, vectors, gateway'], 'ax-s', 'start', 26),
         t(1060, 480, '851', 'ax-big-s'), tl(1060, 516, ['tokens a call with a summary plus recent', 'turns, vs 2,120 for the whole chat'], 'ax-s', 'start', 26)]
    o.append(g(N, step=2))
    return stage(''.join(o))


# A48 · voice: a timeline of one spoken turn, and the words code acts on
T_A48 = 'Chat in the student’s language; voice understands Hinglish.'
N_VOICE = 'Voice acknowledges in under a second, and code decides what is safe to act on.'


def voice():
    o = [t(0, 22, 'ONE SPOKEN TURN · SECONDS AFTER THE STUDENT STOPS', 'lbl-eyebrow')]
    X0, PX, Y = 330, 186, 400
    R = [ln(X0, Y, X0 + 5 * PX, Y, 'ax-rule')]
    for k in range(6):
        R += [ln(X0 + k * PX, Y - 8, X0 + k * PX, Y + 8, 'ax-rule'), t(X0 + k * PX, Y + 36, f'{k} s', 'ax-s', 'middle')]
    o.append(g(R))
    lanes = [(80, 'Speech to text', 'in the browser; audio never leaves', [(0, 0.37, 'ax-bar'), (0.37, 0.76, 'ax-bar-soft')], '0.37 to 0.76 s'),
             (160, '“Okay, one moment.”', 'the reflex line, 65 ms later', [(0.82, 1.3, 'ax-bar-acc')], ''),
             (240, 'The model writes', 'about 2 s of quiet: our gap', [(1.3, 4.1, 'ax-zone-bar')], ''),
             (320, 'The reply', 'sentence by sentence, gaps under 53 ms', [(4.1, 4.6, 'ax-bar'), (4.63, 5.0, 'ax-bar')], '3.2 to 3.4 s after the reflex')]
    for k, (y, lab, note, bars, val) in enumerate(lanes):
        blk = [t(0, y - 4, lab, 'ax-h4'), t(0, y + 22, note, 'ax-s')]
        for a_, b_, c in bars:
            blk.append(r(X0 + a_ * PX, y - 22, (b_ - a_) * PX, 30, c, 8, FBL + ' data-m="grow"'))
        if val:
            blk.append(t(X0 + bars[-1][1] * PX + 12, y, val, 'ax-s', 'start' if k == 0 else 'end') if k == 0 else t(X0 + bars[0][0] * PX - 12, y, val, 'ax-s', 'end'))
        o.append(g(blk, step=None if k < 2 else 1))
    # right: the words code acts on
    C = [t(1356, 22, 'SAID ALOUD, MATCHED BY CODE', 'lbl-eyebrow')]
    for k, (hi, en) in enumerate((('haan kar do', 'yes, do it'), ('wapas karo', 'undo that'), ('ruko', 'stop'))):
        y = 60 + k * 76
        C += [r(1356, y, 210, 54, 'ax-chip', 27), t(1378, y + 35, f'“{hi}”', 'ax-h4'), t(1586, y + 35, en, 'ax-s')]
    C.append(t(1356, 300, 'They never reach the model.', 'ax-l'))
    o.append(g(C, step=2))
    rules = ['A plan change by voice is read back, and needs “confirm” within 20 s.', 'A confirm spoken over the read-back is refused.',
             'A goal change is never decided by voice.', 'Words “heard” over silence are dropped.', 'Chat itself works in English, Hinglish or Hindi.']
    Rr = [t(0, 490, 'WHAT KEEPS VOICE SAFE', 'lbl-eyebrow')]
    for k, txt in enumerate(rules):
        Rr += [ic('check', (k // 3) * 840, 516 + (k % 3) * 52, 24, 'ax-ic'), t((k // 3) * 840 + 40, 536 + (k % 3) * 52, txt, 'ax-l')]
    o.append(g(Rr, step=3))
    return stage(''.join(o))


# A42 · known limits, grouped, each with its number
T_A42 = 'Every known limit, with its number.'


def limits():
    cols = [('PLANNER', [('3', 'students in the run of|Adobe’s cases, all synthetic'), ('0', 'real students taught|and then tested')]),
            ('DATA', [('306 of 3,268', 'past-paper keys|checked by a machine'), ('1,141', 'past papers with no exam year'), ('205 of 321', 'sources proprietary|or of unknown licence')]),
            ('ENGINE', [('0.539 vs 0.540', 'day-one picker vs chance'), ('0.551 vs 0.544', 'memory model vs a flat|guess, on public data'), ('1', 'public dataset behind the|predictor and review timing')]),
            ('RUNTIME', [('15.2 s', 'slowest real turn,|past the 12 s cut-off'), ('27 of 117', 'false claims caught when the|wording varies; target 95%'), ('0', 'load tests run'), ('~2 s', 'of quiet before a spoken reply')])]
    o, CW = [], 424
    for c, (name, items) in enumerate(cols):
        x = c * CW
        blk = [t(x, 22, name, 'lbl-eyebrow')]
        if c:
            blk.append(ln(x - 24, 0, x - 24, 720, 'ax-rule'))
        for k, (n, lab) in enumerate(items):
            y = 100 + k * 160
            blk += [t(x, y, n, 'ax-big-s' + (' ax-bad' if k == 0 else '')), tl(x, y + 38, lab.split('|'), 'ax-l', 'start', 28)]
        o.append(g(blk, step=c if c else None))
    return stage(''.join(o))


# A43 · rollout, as three rings: here first, then everywhere with a rulebook
T_A43 = 'Rollout: our own institute first.'
N_ROLL = 'Rollout starts at home, then reaches any institute with a rulebook.'


def rollout():
    o = [t(0, 22, 'A PLAN, NOT A RESULT', 'lbl-eyebrow')]
    stages = [(170, 120, 'NOW', 'Our own institute', ['4 programmes in depth', '7 goal graphs'], 'ax-ring-1', 'ax-acc'),
              (640, 190, 'NEXT', 'Every programme here', ['The rulebook and catalogue', 'are already in. The work is', 'papers and notes.'], 'ax-ring-2', ''),
              (1330, 300, 'THEN', 'Any institute with a rulebook', ['The hard part is data,', 'not the engine.'], 'ax-ring-3', '')]
    CY = 330
    for k, (cx, rad, when, h, sub, c, ac) in enumerate(stages):
        blk = [ci(cx, CY, rad, c)]
        if k == 0:
            blk.append(ci(cx, CY, 10, 'ax-node-acc'))
        else:
            blk += [ci(cx - rad * 0.55, CY, stages[k - 1][1] * 0.5, 'ax-ring-in'), ci(cx - rad * 0.55, CY, 7, 'ax-node-acc')]
        blk += [t(cx, CY + rad + 54, when, 'lbl-eyebrow ' + ac, 'middle'), t(cx, CY + rad + 90, h, 'ax-h3', 'middle'),
                tl(cx, CY + rad + 124, sub, 'ax-s', 'middle', 26)]
        if k:
            px = stages[k - 1][0] + stages[k - 1][1] + 24
            blk.append(p(f'M{px} {CY} H {cx - rad - 20}', 'ax-wire', 'marker-end="url(#ax-tip)"'))
        o.append(g(blk, step=k if k else None))
    return stage(''.join(o))


# A50 · the admin: a real edit, captured from the product, and the timings behind it
T_A50 = 'An admin edit re-plans affected students at once, logged.'


def admin():
    o = [t(0, 22, 'REAL PRODUCT · ONE OF ADOBE’S EIGHT CASES, SAVED', 'lbl-eyebrow'),
         g(f'<image href="assets/v3/apxa/admin_case@2x.png" x="-12" y="40" width="984" height="504.5"/>', m='place')]
    N = [t(1060, 22, 'MEASURED ON AN EARLIER BUILD', 'lbl-eyebrow'),
         t(1060, 110, '343 ms', 'ax-big ax-acc'), t(1060, 148, 'median week re-plan', 'ax-l'), t(1060, 176, '436 ms for 95 in 100 · 1,142 re-plans', 'ax-s'),
         t(1060, 290, '1.39 s', 'ax-big'), t(1060, 328, 'median goal switch', 'ax-l'),
         t(1060, 450, '1 row', 'ax-big'), t(1060, 488, 'in the edit log for every change', 'ax-l'), t(1060, 516, 'A bad value is refused and put back.', 'ax-s')]
    o.append(g(N, step=1))
    o.append(t(0, 640, 'Each case saves through the same route an agent would use, and the student is re-planned at once.', 'lbl-caption'))
    return stage(''.join(o))


# A51 · the time machine, drawn natively: copies of a student run ahead; the real record stays put
T_A51 = 'The time machine runs a student 60 days ahead, on a copy.'


def timemachine():
    o = [t(0, 22, 'TODAY, THEN AHEAD ON THROWAWAY COPIES', 'lbl-eyebrow'), t(1100, 22, 'up to 5 personas · 5 scenarios a run', 'ax-s', 'end')]
    X0, X1, Y = 40, 1100, 120
    PX = (X1 - X0) / 60
    o.append(ln(X0, Y, X1, Y, 'ax-rule'))
    for d in (0, 7, 30, 60):
        x = X0 + d * PX
        o += [ln(x, Y - 8, x, Y + 8, 'ax-rule'), t(x, Y - 22, 'today' if d == 0 else f'+{d} days', 'ax-s', 'middle')]
    o.append(ci(X0, Y, 13, 'ax-node-acc'))
    per = [('steady', 60), ('skips weekends', 48), ('crams before exams', 56), ('drifts off', 22), ('over-achiever', 60)]
    S = []
    for k, (name, days) in enumerate(per):
        y = 200 + k * 64
        S += [p(f'M{X0} {Y} C {X0} {y}, {X0} {y}, {X0 + 60} {y} H {X0 + days * PX}', 'ax-wire ax-sim'), ci(X0 + days * PX, y, 8, 'ax-node-c'),
              t(X0 + 80, y - 14, name, 'ax-s')]
    S.append(t(X0 + 24, 560, 'the real student’s record never moves', 'ax-s ax-acc'))
    o.append(g(S, step=1))
    ev = ['A weak quiz', 'A strong quiz', 'Grades entered', 'A goal change', 'Fewer hours', 'A moved course']
    E = [t(1210, 22, 'EVENTS YOU CAN INJECT', 'lbl-eyebrow')]
    for k, e in enumerate(ev):
        y = 50 + k * 62
        E += [r(1210, y, 300, 46, 'ax-chip', 23), ic('bolt', 1226, y + 11, 22, 'ax-ic-a'), t(1260, y + 31, e, 'ax-l')]
    o.append(g(E, step=2))
    o.append(g([ln(0, 620, W, 620, 'ax-rule'), t(0, 666, 'EVERY RUN CHECKS FOR', 'lbl-eyebrow'),
                t(0, 706, 'a false Proven  ·  practice that never moves  ·  plan changes with no reason (must be 0)', 'ax-l ax-ink'),
                t(W, 706, 'Every number it shows is tagged Simulated.', 'ax-s', 'end')], step=3))
    return stage(''.join(o))


# the claim check behind slide 18's 97 of 100 (topic order, demo column): the full check and the lighter one the demo runs, on the same sentences
N_CLAIM = 'The full claim check caught 141 of 145 planted errors; the demo’s lighter check caught 112.'


def claimcheck():
    rows = [('Topic order', '“AR and MA models requires ARIMA and differencing.”', 100, 96, 97), ('Counts', 'a number the tools never returned', 15, 15, 15),
            ('Courses', 'a topic placed in a course that doesn’t teach it', 15, 15, 0), ('Proof', '“mastered”, with nothing to back it', 15, 15, 0)]
    cols = [(630, 'FULL CHECK, IN TESTING', 3), (1190, 'LIGHTER CHECK, IN THE DEMO', 4)]
    o = [t(0, 22, 'FALSE SENTENCES WE PLANTED', 'lbl-eyebrow')] + [t(x, 22, name, 'lbl-eyebrow') for x, name, _ in cols]
    y = 60
    for row in rows:
        name, eg, n = row[:3]
        h = 116 if n > 25 else 84
        mid = y + h / 2
        o += [ln(0, y, W, y), t(0, mid - 6, name, 'ax-h3'), t(0, mid + 26, eg, 'ax-l')]
        for x, _, k in cols:
            lines = -(-n // 25)
            y0 = mid - (lines - 1) * 9
            o += [ci(x + 6 + i % 25 * 14, y0 + i // 25 * 18, 5, 'ax-fill-good' if i < row[k] else 'ax-fill-bad') for i in range(n)]
            o.append(t(x + 372, mid + 9, f'{row[k]} of {n}', 'ax-h3'))
        y += h
    o.append(ln(0, y, W, y, 'ax-rule'))
    for name, sub, a, b, c in [('False sentences caught', 'one dot each: green caught, red missed', '141 of 145', '112 of 145', 'ax-big-s'),
                               ('Good sentences wrongly blocked', 'lower is better', '0 of 245', '1 of 245', 'ax-h3'),
                               ('Harder set: mixed wording, loose names', 'false topic-order claims, never used for tuning', '112 of 117', '27 of 117', 'ax-h3')]:
        h = 94 if c == 'ax-big-s' else 82
        o += [t(0, y + h / 2 - 2, name, 'ax-h3'), t(0, y + h / 2 + 29, sub, 'ax-l'), t(630, y + h / 2 + 12, a, c), t(1190, y + h / 2 + 12, b, c)]
        y += h
        o.append(ln(0, y, W, y))
    o.append(t(0, 738, 'We built every sentence from our own skill graph. None come from real chats.', 'ax-l'))
    return stage(''.join(o))


DATA_B = {T_A9: a9(), T_A10: a10(), T_A11: a11(), T_A12: a12(), T_A13: a13(), T_A14: a14(), T_A15: a15()}
ENG_B = {T_A33: system(), T_A35: retrieval(), T_A36: graphsql(), T_A37: door(), T_A38: timecost(), T_A40: safety(),
         T_A42: limits(), T_A43: rollout(), T_A47: memory(), T_A48: voice(), T_A49: privacy(), T_A50: admin(), T_A51: timemachine()}
BODIES = {**DATA_B, **ENG_B}
TITLES = {T_A9: N_A9, T_A11: N_A11, T_A13: N_A13, T_A33: N_SYS, T_A35: N_RET, T_A36: N_SQL, T_A37: N_DOOR, T_A38: N_TIME,
          T_A40: N_SAFE, T_A43: N_ROLL, T_A48: N_VOICE}
CLS = {k: 'apxa' for k in BODIES}
TRACK = {}
_new = lambda title, body: {'title': title, 'body': body, 'cls': 'appx apxa', 'appx': True}
AFTER = {T_A12: [_new(N_MADE, made()), _new(N_CHECKED, checked())],
         T_A15: [_new(N_PIPE, pipe())],
         T_A33: [_new(N_TURN, turn()), _new(N_CTX, context()), _new(N_TOOLS, tools())],
         T_A35: [_new(N_CITE, cites())],
         T_A37: [_new(N_SCALE, scale())],
         T_A51: [_new(N_CLAIM, claimcheck())]}
SKIP = {T_A39, 'The whole system runs from one compose file.', T_A46}
