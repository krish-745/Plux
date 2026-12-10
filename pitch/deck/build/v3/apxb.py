"""v3 lane apxb: the appendix's learner, mastery, planner and algorithms pages, redrawn on the quiet walnut ground.
Every body is one stage (1696 x 740): an SVG for marks plus absolutely placed HTML for wrapped sentences.
Colours come only from tokens via assets/v3/apxb.css. Motion: data-step / data-m attributes (see BRIEF.md)."""
import html as _h
import math

W, H = 1696, 740
BODIES, TITLES, CLS, TRACK, AFTER, SKIP = {}, {}, {}, {}, {}, set()


# ── toolkit ──────────────────────────────────────────────────────────────────
def M(kind=None, step=None, d=None, **kw):
    a = ''
    if step is not None: a += f' data-step="{step}"'
    if kind: a += f' data-m="{kind}"'
    if d is not None: a += f' data-d="{d}"'
    for k, v in kw.items(): a += f' data-{k}="{v}"'
    return a


def esc(s): return _h.escape(s, quote=False)


def stage(svg, html='', cls=''):
    return (f'<div class="ab-st {cls}"><svg class="ab-svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet">'
            f'<defs><marker id="ab-tip" viewBox="0 0 12 12" refX="8" refY="6" markerWidth="12" markerHeight="12" '
            f'markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M2 2 L9 6 L2 10" class="ab-tipm"/></marker></defs>'
            f'{svg}</svg>{html}</div>')


def t(x, y, s, cls='a-sm', anchor='start', extra=''):
    a = '' if anchor == 'start' else f' text-anchor="{anchor}"'
    return f'<text x="{x}" y="{y}" class="{cls}"{a}{extra}>{s}</text>'


def ln(x1, y1, x2, y2, cls='s-hair', extra=''):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="{cls}"{extra}/>'


def dot(x, y, r, cls='f-ink', extra=''):
    return f'<circle cx="{x}" cy="{y}" r="{r}" class="{cls}"{extra}/>'


def box(x, y, w, html, cls='', style='', extra=''):
    """A positioned HTML text block over the stage (for sentences that wrap)."""
    return f'<div class="ab-tx {cls}" style="left:{x}px;top:{y}px;width:{w}px;{style}"{extra}>{html}</div>'


def g(inner, extra='', cls=''):
    c = f' class="{cls}"' if cls else ''
    return f'<g{c}{extra}>{inner}</g>'


def scale(lo, hi, x0, x1):
    return lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)


def axis(x0, x1, y, ticks, sx, fmt='{:.2f}', label_lo='', label_hi=''):
    o = ln(x0, y, x1, y, 's-axis')
    for v in ticks:
        x = sx(v)
        o += ln(x, y - 6, x, y + 6, 's-axis') + t(x, y + 32, fmt.format(v), 'a-xs a-num', 'middle')
    if label_lo: o += t(x0, y + 62, label_lo, 'a-xs', 'start')
    if label_hi: o += t(x1, y + 62, label_hi, 'a-xs', 'end')
    return g(o, M('fade'))


def dotplot(rows, lo, hi, x0, x1, y0, gap, label_w=520, fmt='{:.4f}', ticks=(), axis_lbl=('', ''), note_x=None, step=None):
    """One row per item on a shared number line: label left, a hairline guide, the dot, its value beside it.
    rows: (label, value, kind) kind in us/good/bad/mute/ref, or (label, value, kind, note)."""
    sx = scale(lo, hi, x0, x1)
    o = ''
    for i, r in enumerate(rows):
        lab, v, kind = r[0], r[1], r[2]
        note = r[3] if len(r) > 3 else ''
        y = y0 + i * gap
        lc = 'a-lab' if kind == 'us' else 'a-sm'
        row = t(x0 - 28, y + 8, lab, lc + (' a-acc' if kind == 'us' else ''), 'end')
        row += ln(x0, y, x1, y, 's-guide')
        if v is not None:
            x = sx(v)
            fc = {'us': 'f-acc', 'good': 'f-good', 'bad': 'f-bad', 'mute': 'f-mute', 'ref': 'f-ref'}.get(kind, 'f-ink')
            row += dot(x, y, 11 if kind == 'us' else 8, fc)
            row += t(x + (18 if kind != 'us' else 22), y + 8, fmt.format(v), 'a-num ' + ('a-lab a-acc' if kind == 'us' else 'a-xs2'))
        if note:
            row += t(note_x or x1 + 30, y + 8, note, 'a-xs', 'start')
        o += g(row, M('rise' if kind != 'us' else 'mark', step=step if kind != 'us' or step is None else step, d=None))
    if ticks:
        o += axis(x0, x1, y0 + len(rows) * gap - gap / 2 + 8, ticks, sx, '{:.2f}' if hi - lo > 0.05 else '{:.3f}', *axis_lbl)
    return o


def maths(lines, x, y, w, size=26, cls='', extra=''):
    """A maths block set large: one formula per line, monospace; a line starting with '#' is a comment in words."""
    out = ''
    for l in lines:
        if l == '':
            out += '<div class="mx-gap"></div>'
        elif l.startswith('#'):
            out += f'<div class="mx-c">{esc(l[1:].strip())}</div>'
        else:
            out += f'<div class="mx-l">{esc(l)}</div>'
    return box(x, y, w, out, 'ab-math ' + cls, f'font-size:{size}px', extra)


try:
    from v3.tex import tex
except ImportError:  # pragma: no cover
    from tex import tex


def texm(lines, x, y, w, size=24, cls='', extra=''):
    '''Typeset maths, one line each: TeX source by default; '#text' a small spoken caption; '@text' a plain sentence; '' a gap.
    KaTeX sets maths at 1.21em, so size 22 gives 26.6px formulas.'''
    out = ''
    for l in lines:
        if l == '':
            out += '<div class="tg"></div>'
        elif l.startswith('#'):
            out += f'<div class="tc">{esc(l[1:].strip())}</div>'
        elif l.startswith('@'):
            out += f'<div class="ts">{l[1:].strip()}</div>'
        else:
            out += f'<div class="tl">{tex(l, display=True)}</div>'
    return box(x, y, w, out, 'ab-tex ' + cls, f'font-size:{size}px', extra)


def words(items, x, y, w, cls='', extra='', numbered=False):
    """Plain sentences, one per line, separated by space (no boxes)."""
    o = ''.join(f'<p>{(f"<b>{i + 1}</b>" if numbered else "")}{s}</p>' for i, s in enumerate(items))
    return box(x, y, w, o, 'ab-words ' + cls + (' num' if numbered else ''), '', extra)


def eyebrow(x, y, s, anchor='start'):
    return t(x, y, s, 'lbl-eyebrow', anchor)


def ui(src, w, x, y, cls='', extra=''):
    """A real product capture (2x, transparent), sized by width only."""
    return f'<img class="ab-ui {cls}" src="{src}" style="left:{x}px;top:{y}px;width:{w}px" alt=""{extra}>'


def put(key, body, title=None, track=None, extra_cls=''):
    BODIES[key] = body
    CLS[key] = 'apxb ' + extra_cls
    if title: TITLES[key] = title
    if track: TRACK[key] = track


def add_after(key, title, body, track=None, extra_cls=''):
    AFTER.setdefault(key, []).append({'title': title, 'body': body, 'track': track, 'cls': 'appx apxb ' + extra_cls, 'appx': True})


# ═════════════════════════════════════════════════════════════════════════════
#  STUDENTS
# ═════════════════════════════════════════════════════════════════════════════

def s_interviews():
    """30 students as 30 threads: 27 start a plan, 21 break, 17 pick it up again."""
    o, x0, gap = '', 70, 34
    top, brk, bot = 120, 330, 560
    for i in range(30):
        x = x0 + i * gap
        if i >= 27:   # no plan
            o += dot(x, top, 5, 'f-mute', M('fade', d=40 * i))
            continue
        made = f'<path d="M{x} {top} V{brk if i < 21 else bot}" class="s-thread"/>'
        o += g(dot(x, top, 6, 'f-ink') + made, M('draw', d=25 * i))
        if i < 21:
            o += g(f'<path d="M{x - 9} {brk + 4} l18 18 M{x + 9} {brk + 4} l-18 18" class="s-break"/>', M('fade', step=1, d=20 * i))
            if i < 17:
                o += g(f'<path d="M{x} {brk + 54} V{bot}" class="s-thread acc"/>' + dot(x, brk + 54, 6, 'f-acc'), M('draw', step=2, d=30 * i))
    # brackets and counts
    xr = x0 + 29 * gap + 40
    def brace(y1, y2, n, lab, cls, st=None):
        return g(f'<path d="M{xr} {y1} h14 V{y2} h-14" class="s-brace"/>' + t(xr + 34, (y1 + y2) / 2 - 4, n, 'a-big a-num ' + cls)
                 + t(xr + 34, (y1 + y2) / 2 + 30, lab, 'a-sm'), M('rise', step=st))
    o += t(x0 - 8, 72, '30 students, one thread each', 'lbl-eyebrow')
    o += brace(top - 10, top + 40, '27', 'made a plan', 'a-ink')
    o += brace(brk - 10, brk + 30, '21', 'dropped it', 'a-bad', 1)
    o += brace(bot - 60, bot, '17', 'started again', 'a-acc', 2)
    o += t(x0 - 8, 640, 'Three never made one.', 'a-xs')
    # right column: what else they told us, as tallies of 30
    rx = 1290
    rows = [('Dropped at least one tool', 22), ('Would take a friend’s intro or more time', 18), ('Paid for study material', 16),
            ('Prepared for an exam in a week or less', 16), ('Had competing goals', 13), ('Avoided practice', 9)]
    side = t(rx, 72, 'And in the same 30', 'lbl-eyebrow')
    for k, (lab, n) in enumerate(rows):
        y = 120 + k * 82
        marks = ''.join(f'<rect x="{rx + j * 13}" y="{y + 18}" width="9" height="22" rx="1.5" class="{"f-ink" if j < n else "f-hair"}"/>' for j in range(30))
        side += g(t(rx, y, lab, 'a-sm') + marks + t(rx + 30 * 13 + 8, y + 37, str(n), 'a-xs2 a-num'), M('rise', step=3, d=60 * k))
    quote = box(70, 660, 1100, '“So why would I practise DSA now?”', 'ab-quote', '', M('words', step=3))
    return stage(o + side, quote)


put('27 of 30 made a plan. 21 dropped it, 17 restarted.', s_interviews(),
    title='27 of 30 made a plan. 21 dropped it, and 17 started again.')


def s_goals():
    """92 students as 92 dots: 43 kept their goal, 27 changed once, 22 twice or more."""
    groups = [(43, 'kept their first goal', 'f-mute', 'a-ink'), (27, 'changed it once', 'f-ink', 'a-ink'), (22, 'changed it twice or more', 'f-acc', 'a-acc')]
    o, x, cols, r, pitch = '', 40, 6, 13, 34
    for gi, (n, lab, fc, tc) in enumerate(groups):
        rows = math.ceil(n / cols)
        dots = ''.join(dot(x + (j % cols) * pitch + r, 140 + (j // cols) * pitch + r, r, fc) for j in range(n))
        blk = g(dots, M('rise', step=None if gi == 0 else gi, d=0))
        lab_y = 140 + 8 * pitch + 40
        blk += g(t(x, lab_y + 12, str(n), 'a-big a-num ' + tc) + t(x, lab_y + 50, lab, 'a-sm'), M('rise', step=None if gi == 0 else gi, d=120))
        o += blk
        x += cols * pitch + 110
    o += t(40, 30, '92 survey answers, one dot each', 'lbl-eyebrow')
    # bracket over the two changed groups
    bx0, bx1 = 40 + cols * pitch + 110, x - 110
    o += g(f'<path d="M{bx0} 118 v-14 H{bx1 - 20} v14" class="s-brace"/>' + t((bx0 + bx1 - 20) / 2, 92, '49 changed their main goal', 'a-lab a-acc', 'middle'), M('rise', step=2, d=300))
    # right: what the rest of the survey adds
    rx = 1220
    side = t(rx, 90, 'Still, they mean it', 'lbl-eyebrow')
    for k, (n, lab) in enumerate([(61, 'rate their goal confidence 4 or 5 out of 5'), (57, 'would follow an interest despite weak grades')]):
        y = 150 + k * 170
        bar = ''.join(f'<rect x="{rx + j * 4.9}" y="{y + 64}" width="3.4" height="30" class="{"f-ink" if j < n else "f-hair"}"/>' for j in range(92))
        side += g(t(rx, y + 30, str(n), 'a-mid a-num') + t(rx + 70, y + 30, 'of 92', 'a-xs') + bar
                  + t(rx, y + 128, lab, 'a-sm'), M('rise', step=3, d=100 * k))
    quote = box(rx, 520, 460, '“I realised that it was not for me.”', 'ab-quote', '', M('words', step=3, d=400))
    note = box(40, 640, 1100, 'So a plan has to survive a change of goal. Plux re-plans when the goal moves, and keeps the proofs the student already has.', 'ab-cap', '', M('rise', step=3, d=600))
    return stage(o + side, quote + note)


put('49 of 92 students changed their main goal.', s_goals(), title='49 of 92 students changed their main goal, 22 of them twice or more.')


def s_week():
    """Four small views of a student's week, each its own form, split by hairlines (survey l4 in spoken English)."""
    o = ln(848, 20, 848, 700, 's-hair') + ln(40, 370, 1656, 370, 's-hair')
    # A. hours: a column histogram
    ax, ay = 60, 70
    o += eyebrow(ax, ay, 'Hours a week outside class')
    hist = [('0–2', 27), ('2–5', 27), ('5–10', 27), ('10–15', 8), ('15+', 10)]
    cols = ''
    for i, (lab, v) in enumerate(hist):
        x = ax + 20 + i * 140
        h = v * 5.6
        cls = 'f-ink' if i < 3 else 'f-mute'
        cols += f'<rect x="{x}" y="{310 - h}" width="96" height="{h}" class="{cls}" rx="3"/>' + t(x + 48, 300 - h, f'{v}%', 'a-xs2 a-num', 'middle') + t(x + 48, 342, lab + ' h', 'a-xs', 'middle')
    o += g(cols, M('grow-y'))
    o += g(f'<path d="M{ax + 20} 126 h{2 * 140 + 96}" class="s-brace-h"/>' + t(ax + 20 + (2 * 140 + 96) / 2, 114, '75 of 92 study under 10 hours', 'a-lab a-acc', 'middle'), M('rise', step=1))
    # B. electives: horizontal bars, counts of students
    bx, by = 900, 70
    o += eyebrow(bx, by, 'Why they picked an elective')
    bars = ''
    for i, (lab, v, cls) in enumerate([('Easy grading', 33, 'f-acc'), ('Interest', 10, 'f-ink'), ('Fits the goal', 9, 'f-ink')]):
        y = by + 50 + i * 66
        bars += t(bx, y + 26, lab, 'a-sm') + f'<rect x="{bx + 200}" y="{y}" width="{v * 14}" height="36" rx="3" class="{cls}"/>' + t(bx + 214 + v * 14, y + 27, f'{v} students', 'a-xs2 a-num')
    o += g(bars, M('grow'))
    o += g(t(bx, by + 268, '26 weren’t sure of the minor rules. 15 weren’t eligible for the minor they wanted.', 'a-xs'), M('rise', step=1))
    # C. tools: dot lollipops, share of 92
    cx, cy = 60, 420
    o += eyebrow(cx, cy, 'What they study with')
    lol = ''
    for i, (lab, v, kind) in enumerate([('AI chat', 78, 'f-ink'), ('YouTube', 68, 'f-ink'), ('Coding platforms', 42, 'f-mute'), ('Textbooks', 39, 'f-mute')]):
        y = cy + 52 + i * 52
        lol += t(cx + 200, y + 7, lab, 'a-sm', 'end') + ln(cx + 224, y, cx + 224 + v * 5.4, y, 's-lolli') + dot(cx + 224 + v * 5.4, y, 9, kind) + t(cx + 244 + v * 5.4, y + 7, f'{v}%', 'a-xs2 a-num')
    o += g(lol, M('grow'))
    o += g(t(cx + 224, cy + 330, 'None of these know the student’s own courses.', 'a-xs'), M('rise', step=1))
    # D. practice: two 92-tick strips
    dx, dy = 900, 420
    o += eyebrow(dx, dy, 'Practice that counts')
    for i, (n, lab) in enumerate([(58, 'had no mock or timed set in three months'), (72, 'have never taken an online course')]):
        y = dy + 50 + i * 136
        strip = ''.join(f'<rect x="{dx + j * 7.6}" y="{y + 44}" width="5" height="40" rx="1" class="{"f-ink" if j < n else "f-hair"}"/>' for j in range(92))
        o += g(t(dx, y + 28, f'{n} of 92', 'a-lab a-num') + t(dx + 126, y + 28, lab, 'a-sm') + strip, M('rise', d=120 * i))
    return stage(o)


put('Electives are picked for easy grading, not for goals.', s_week(), title='Most study under 10 hours a week and pick easy electives.')
SKIP |= {'Most students study less than ten hours a week.', 'In their words.',
         'Change one input, and the plan changes the right way.'}


def s_synthetic():
    """Real survey vs our synthetic test students: one dumbbell per trait, the gap named."""
    rows = [('Goal never changed', 47, 86), ('Changed goal once', 29, 11), ('CGPA 8 to 9', 39, 7), ('CGPA 7 to 8', 29, 40),
            ('Studies 0 to 2 h a week', 27, 5), ('Studies 2 to 5 h a week', 27, 48), ('Studies 5 to 10 h a week', 27, 39), ('First year', 16, 7)]
    x0, x1, y0, gap = 400, 1110, 120, 66
    sx = scale(0, 100, x0, x1)
    o = t(x0, 64, 'Share of each group', 'lbl-eyebrow')
    o += g(dot(x0 + 330, 58, 8, 'f-ink') + t(x0 + 346, 65, '92 real students', 'a-xs') + dot(x0 + 560, 58, 8, 'f-acc') + t(x0 + 576, 65, '169 synthetic', 'a-xs'), M('fade'))
    for i, (lab, real, syn) in enumerate(rows):
        y = y0 + i * gap
        d = syn - real
        r = t(x0 - 28, y + 8, lab, 'a-sm', 'end') + ln(x0, y, x1, y, 's-guide') + ln(sx(real), y, sx(syn), y, 's-gap')
        r += dot(sx(real), y, 9, 'f-ink') + t(sx(real), y - 18, f'{real}%', 'a-xs2 a-num', 'middle')
        r2 = dot(sx(syn), y, 9, 'f-acc') + t(sx(syn), y - 18, f'{syn}%', 'a-xs2 a-num a-acc', 'middle')
        r2 += t(x1 + 40, y + 8, f'{"+" if d > 0 else "−"}{abs(d)} points', 'a-xs2 a-num ' + ('a-bad' if abs(d) >= 20 else ''))
        o += g(r, M('rise', d=50 * i)) + g(r2, M('in-l', step=1, d=50 * i))
    o += g(ln(x0, y0 + 8 * gap - 20, x1, y0 + 8 * gap - 20, 's-axis') + ''.join(t(sx(v), y0 + 8 * gap + 12, f'{v}%', 'a-xs a-num', 'middle') for v in (0, 25, 50, 75, 100)), M('fade'))
    side = words(['Our 169 test students are synthetic, and every profile says so.',
                  'They change goal far less than real students, and fewer of them have top grades.',
                  'So anything we measure on them is labelled simulated. Real-student claims come only from real logs.'],
                 1330, 110, 330, '', M('rise', step=2))
    return stage(o, side)


put('The 169 synthetic profiles span thirteen goals.', s_synthetic(), title='Our 169 test students differ from real ones, and we say how.')


# ═════════════════════════════════════════════════════════════════════════════
#  HOW PLUX COMPARES (from the team's research notes; competitor names as plain wordmark chips, no logos)
# ═════════════════════════════════════════════════════════════════════════════
COMP_COLS = ['Plans from your goal', 'Saves the plan', 'Knows your college', 'Re-plans after a miss', 'Proves each skill', 'Help is free', 'Shows sources']
COMP = [  # Y yes · P partly · N no · '' = no note
    ('Adobe Learning Manager', 'Y', 'Y', 'P', 'N', '', 'N', 'Y'), ('StudyFetch', 'Y', '', '', '', '', 'N', ''),
    ('Educative', 'Y', 'N', '', '', '', 'N', ''), ('DataCamp', 'Y', 'N', 'N', 'N', '', 'N', ''),
    ('StudySmarter', '', '', '', '', '', 'N', ''), ('Wondering', '', '', 'N', 'N', '', 'N', ''),
    ('NotebookLM', 'N', '', 'N', '', '', '', 'Y'), ('ChatGPT', '', '', 'N', '', '', '', ''),
    ('Khan Academy', '', '', 'N', '', 'Y', 'Y', ''), ('NPTEL + SWAYAM', 'N', '', 'P', '', '', '', '')]


def _mark(v, x, y, us=False):
    if us: return dot(x, y, 12, 'f-acc')
    if v == 'Y': return dot(x, y, 11, 'f-ink')
    if v == 'P': return dot(x, y, 11, 'f-ink-o') + f'<path d="M{x} {y - 11} a11 11 0 0 1 0 22 z" class="f-ink"/>'
    if v == 'N': return f'<circle cx="{x}" cy="{y}" r="10" class="s-bad" style="stroke-width:3"/>'
    return ln(x - 6, y, x + 6, y, 's-axis')


def s_rivals():
    cx0, cw, y0, rh = 340, 96, 148, 46   # room above for the slanted heads, clear of the title
    o, html = '', ''
    for j, c in enumerate(COMP_COLS):   # column heads at an angle, so they stay large
        x = cx0 + j * cw
        o += f'<text x="{x - 6}" y="{y0 - 22}" class="a-xs2" transform="rotate(-34 {x - 6} {y0 - 22})">{c}</text>'
    for i, row in enumerate(COMP):
        y = y0 + 20 + i * rh
        r = ln(40, y + 24, cx0 + 6 * cw + 30, y + 24, 's-hair')
        r += ''.join(_mark(v, cx0 + j * cw, y) for j, v in enumerate(row[1:]))
        o += g(r, M('rise', d=35 * i))
        html += box(0, y - 18, 300, f'<span class="ab-chip">{row[0]}</span>', '', 'text-align:right')
    yp = y0 + 20 + len(COMP) * rh + 22
    o += g(''.join(_mark('Y', cx0 + j * cw, yp, True) for j in range(7)), M('in-l', step=1))
    html += box(0, yp - 20, 300, '<span class="ab-chip us">Plux</span>', '', 'text-align:right', M('in-l', step=1))
    ly = yp + 64
    o += g(dot(60, ly, 9, 'f-ink') + t(78, ly + 7, 'yes', 'a-xs') + dot(150, ly, 9, 'f-ink-o') + f'<path d="M150 {ly - 9} a9 9 0 0 1 0 18 z" class="f-ink"/>'
           + t(168, ly + 7, 'partly', 'a-xs') + f'<circle cx="260" cy="{ly}" r="8" class="s-bad" style="stroke-width:3"/>' + t(278, ly + 7, 'no', 'a-xs')
           + ln(338, ly, 350, ly, 's-axis') + t(362, ly + 7, 'no note, so no guess', 'a-xs'), M('fade'))
    ins = ('<p class="hot"><strong>We found none that re-plans after a miss and tells you why.</strong></p>'
           '<p class="hot"><strong>We found none that plans from your college’s own rules:</strong> its courses, prerequisites and credit caps.</p>'
           '<p><strong>Six of the ten</strong> put help behind a paywall or charge points for it.</p>'
           '<p>In Educative and DataCamp, the plan is <strong>a chat reply that isn’t saved.</strong></p>'
           '<p><strong>Khan Academy</strong> does prove skills one by one, but it isn’t tied to a degree.</p>')
    html += box(1080, 40, 590, '<div class="lbl-eyebrow" style="margin-bottom:22px">What the grid says</div>' + ins, 'ab-insight', '', M('rise', step=2))
    html += box(1080, 650, 590, 'From our own notes on each product. Plux is a prototype on one college’s data.', 'ab-cap', '', M('fade', step=2))
    return stage(o, html)


def s_axes():
    """Four things a student would ask for, each a line from one pole to the other; products sit where our notes put them."""
    axes = [('A generic goal', 'Your college’s rules', [('ChatGPT', .04), ('NotebookLM', .04), ('Khan Academy', .04), ('Adobe Learning Manager', .34, 'a'), ('NPTEL + SWAYAM', .56)]),
            ('A plan that stays put', 'Re-plans after a miss', [('Adobe Learning Manager', .04), ('DataCamp', .04), ('Wondering', .04)]),
            ('Help costs money or points', 'Help is free', [('Adobe Learning Manager', .04), ('StudyFetch', .04), ('Educative', .04), ('DataCamp', .04), ('Khan Academy', .86)]),
            ('Streaks and points', 'A proof for each skill', [('Khan Academy', .82)])]
    x0, x1, y0, gap = 290, 1110, 70, 172
    o, html = '', ''
    for i, (lo, hi, items) in enumerate(axes):
        y = y0 + i * gap
        o += g(ln(x0, y, x1, y, 's-axis') + ln(x0, y - 8, x0, y + 8, 's-axis') + ln(x1, y - 8, x1, y + 8, 's-axis'), M('fade', d=60 * i))
        html += box(0, y - 15, x0 - 28, lo, 'ab-pole', 'text-align:right')
        html += box(x1 + 26, y - 15, 210, hi, 'ab-pole hi')
        spots = {}
        for it in items:
            spots.setdefault((it[1], it[2] if len(it) > 2 else 'b'), []).append(it[0])
        for (v, where), names in spots.items():
            x = x0 + v * (x1 - x0)
            o += dot(x, y, 7, 'f-mute')
            chips = ''.join(f'<span class="ab-chip sm">{nm}</span>' for nm in names)
            if where == 'a':
                html += box(x - 12, y - 56, 520, chips, 'ab-chips', '', M('rise', d=60 * i))
            elif v < .6:
                html += box(x - 12, y + 18, 280 if len(names) == 3 else 520, chips, 'ab-chips', '', M('rise', d=60 * i))
            else:
                html += box(x - 508, y + 18, 520, chips, 'ab-chips r', '', M('rise', d=60 * i))
        xp = x0 + .97 * (x1 - x0)
        o += g(dot(xp, y, 13, 'f-acc'), M('mark', step=1, d=90 * i))
        html += box(xp - 50, y - 58, 100, '<span class="ab-chip us">Plux</span>', '', 'text-align:center', M('rise', step=1, d=90 * i))
    side = ('<div class="lbl-eyebrow" style="margin-bottom:20px">The closest rival</div>'
            '<p><strong>Adobe Learning Manager is mature.</strong> Its path agent turns a goal and weekly hours into a path, and its assistant cites sources.</p>'
            '<p>It is built around a company’s catalogue, and it doesn’t re-plan from quiz results.</p>'
            '<p class="hot"><strong>Plux plans a degree:</strong> inside the college’s rules, re-planned after a miss, a proof for each skill.</p>'
            '<p>Our weak spot: one college’s data, as a prototype.</p>')
    html += box(1376, 30, 310, side, 'ab-insight sm', '', M('rise', step=2))
    return stage(o, html)


add_after('The 169 synthetic profiles span thirteen goals.', 'We checked ten rivals and found none that plans from the college’s rules.', s_rivals())
add_after('The 169 synthetic profiles span thirteen goals.', 'The closest rival plans for employees. Plux plans a degree.', s_axes())


# ═════════════════════════════════════════════════════════════════════════════
#  MASTERY (story level; the maths lives in the Algorithms chapter, which absorbs the duplicates)
# ═════════════════════════════════════════════════════════════════════════════
SKIP |= {'FSRS-7 beats FSRS-6 by 0.031, and our old ladder by 0.094.',          # → schedulers (algorithms)
         'Nightly refits ship only if they beat the current weights.',           # → two strikes + refit guard
         'The IRT picker against eight alternatives.',                           # → thirteen predictors
         'Two bugs we found by measuring, not by reading code.',                 # → hand-over slide + decision log
         'Calibrate difficulty against the whole bank, not one night.',          # → six ways to learn difficulty
         'Proven: 80% sure, two clean passes, one unseen question.',             # → proof rule (algorithms)
         'Simulated: the proof rule catches more, but errs more too.',           # → old score rule
         'A new question’s difficulty settles after about ten answers.',         # cut: third copy of the same curve
         'Answers too fast to be real are ignored.',                             # → fast guesses and stuck
         'One timeline shows every course, topic and proof.',                    # cut: the demo shows it
         'The split changes with the student’s week.',                           # → where the minutes go
         'Rooms offer interviews, pitches and vivas for each goal.',             # cut: main slide 14 and the demo
         'How we worked: measure, write it down, then decide.',                  # → decision log
         'The guard refused weights that switched forgetting off.',              # → two strikes + refit guard
         'Knowing what a student already knows beats a cold start.',             # → thirteen predictors
         'On a second dataset, the memory model wins again.',                    # → schedulers
         'How a student answers, not just whether, halves bad badges.'}          # → each answer counts


def _recall(t, I, d=0.0705):
    """Power-law forgetting with a long tail, scaled so recall falls to 90% after I days (the shape of the shipped model)."""
    a = (0.9 ** (-1 / d) - 1) / I
    return (1 + a * t) ** (-d)


def s_lapse():
    x0, x1 = 150, 1450
    sx = scale(0, 120, x0, x1)
    def lane(ytop, reviews, again=None, label='', step=None):
        sy = lambda r: ytop + (1 - r) / 0.30 * 230
        o = ''
        for v in (1.0, 0.9, 0.8, 0.7):
            o += ln(x0, sy(v), x1, sy(v), 's-dash' if v == 0.9 else 's-guide') + t(x0 - 18, sy(v) + 7, f'{int(v * 100)}%', 'a-xs a-num', 'end')
        # never reviewed, dotted
        pts = ' '.join(f'{sx(d):.1f},{sy(_recall(d, 4.8)):.1f}' for d in [i * 0.5 for i in range(241)])
        o += f'<polyline points="{pts}" class="s-dash" style="stroke-dasharray:2 7"/>'
        # sawtooth: each interval from 100% down to 90% at the next review
        days = [0] + reviews + [120]
        path = ''
        for k in range(len(days) - 1):
            a, b = days[k], days[k + 1]
            I = b - a
            if k == len(days) - 2 and k > 0:   # the last, open interval keeps growing past the chart's edge
                I = max(b - a, (days[k] - days[k - 1]) * 2.6)
            pts = [(a + i * (b - a) / 60) for i in range(61)]
            seg = ' L'.join(f'{sx(d):.1f} {sy(_recall(d - a, I)):.1f}' for d in pts)
            path += f'{" L" if k else "M"}{sx(a):.1f} {sy(1):.1f} L{seg}'   # one joined line: each review lifts it back to 100%
        o += g(f'<path d="{path}" class="s-acc" style="stroke-width:3.5"/>', M('draw', step=step))
        for r in reviews:
            cls = 'f-bad' if again is not None and r == again else 'f-ink'
            o += g(dot(sx(r), sy(0.9) if r != again else sy(0.9) + 26, 8, cls), M('rise', step=step))
        if again is not None:
            o += g(t(sx(again) - 8, sy(0.9) + 62, 'missed it', 'a-xs2 a-bad', 'end'), M('rise', step=step))
        o += t(x0, ytop - 26, label, 'a-lab')
        return o
    good = [5, 31]
    lapse = [5, 31, 32, 34, 39, 49, 69, 107]
    o = lane(60, good, None, 'Right at every review: two reviews in 120 days')
    o += lane(400, lapse, 31, 'One miss at day 31: the gaps start short, then grow again', step=1)
    o += g(ln(x0, 670, x1, 670, 's-axis') + ''.join(t(sx(v), 700, str(v), 'a-xs a-num', 'middle') for v in range(0, 121, 20))
           + t(x1, 730, 'days since the skill was proven', 'a-xs', 'end'), M('fade'))
    html = words(['Plux reviews a proven skill when recall is due to fall to 90%.',
                  'Each review it passes pushes the next one further out.',
                  'Miss one, and the reviews start short again. The proof isn’t lost on the first miss.'], 1490, 90, 200, 'sm')
    html += box(1490, 560, 200, 'Dotted: never reviewed, about 73% by day 120. One simulated card.', 'ab-cap')
    return stage(o, html)


put('One lapse, and the reviews start short again.', s_lapse())


def _mascot(x, y, size):
    import re
    from pathlib import Path
    s = re.sub(r'<title>.*?</title>', '', (Path(__file__).resolve().parents[2] / 'assets/brand/mascot.svg').read_text())
    s = s.replace('fill="#d8a25e"', 'class="f-acc"').replace('fill="#f6f0e4"', 'class="f-ink"')
    return re.sub(r'<svg [^>]*?viewBox', f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox', s, 1)


def s_catch():
    """The practice screen drawn natively: Plux has answered 0 on purpose; three ways to respond. Pins say what happens."""
    wx, wy, ww, wh = 60, 20, 1000, 690
    o = f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="28" class="f-stock"/>'
    o += t(wx + ww / 2, wy + 64, 'Recursion', 'a-xs2', 'middle')
    o += t(wx + ww / 2, wy + 140, 'What does factorial(4) return?', 'a-mid', 'middle')
    for k, s in enumerate(['factorial(4) = 4 × factorial(3)', 'factorial(3) = 3 × factorial(2)', 'factorial(2) = 2 × factorial(1)', 'factorial(1): base case']):
        x = wx + 290 + k * 22
        o += f'<rect x="{x}" y="{wy + 180 + k * 44}" width="390" height="36" rx="6" class="f-hair"/>' + t(x + 195, wy + 205 + k * 44, s, 'a-xs a-mono', 'middle')
    for k, v in enumerate(['0', '6', '24', '25']):
        x = wx + 110 + k * 200
        cls = 'f-acc-o' if v == '0' else 'f-ink-o'
        o += f'<rect x="{x}" y="{wy + 380}" width="180" height="96" rx="16" class="{cls}" style="{"" if v == "0" else "stroke:var(--hair);stroke-width:2"}"/>' + t(x + 90, wy + 444, v, 'a-mid a-num', 'middle')
    btns = [('That’s wrong', 'f-good', 'a-lab', 220), ('Looks right', 'f-ink-o', 'a-lab', 190), ('Talk me through it', 'f-ink-o', 'a-sm', 250)]
    bx = wx + 160
    for lab, fc, tc, w in btns:
        o += f'<rect x="{bx}" y="{wy + 506}" width="{w}" height="64" rx="32" class="{fc}" style="{"stroke:var(--hair);stroke-width:2" if fc != "f-good" else ""}"/>'
        o += t(bx + w / 2, wy + 547, lab, tc + (' a-ground' if fc == 'f-good' else ''), 'middle')
        bx += w + 18
    o += f'<rect x="{wx + 40}" y="{wy + 590}" width="300" height="56" rx="18" class="f-good" style="opacity:.9"/>' + t(wx + 190, wy + 627, 'My answer: 0. Catch it?', 'a-sm a-ground', 'middle')
    o += _mascot(wx + 350, wy + 580, 96)
    # pins
    pins = [((wx + 84, wy + 428), 150, 'Plux answers first, and on some rounds it answers wrong on purpose.', None),
            ((wx + 134, wy + 538), 360, 'The student judges the answer: it’s wrong, it looks right, or talk me through it.', 1),
            ((wx + 18, wy + 618), 560, 'Catching the mistake means checking each step, not trusting the screen.', 2)]
    html = ''
    for k, ((ax, ay), ty, s, st) in enumerate(pins):
        o += g(dot(ax, ay, 19, 'f-acc') + t(ax, ay + 8, str(k + 1), 'a-lab a-ground a-num', 'middle'), M('mark', step=st))
        o += g(dot(1150, ty + 16, 19, 'f-acc') + t(1150, ty + 24, str(k + 1), 'a-lab a-ground a-num', 'middle'), M('mark', step=st))
        html += box(1190, ty, 500, s, 'ab-pin', '', M('rise', step=st))
    return stage(o, html)


put('Sometimes Plux answers wrong, and the student must catch it.', s_catch(), title='Sometimes Plux answers wrong, and the student must catch it.')


def s_cant():
    """Five limits, each with a tiny picture of why."""
    rows = []
    o, html = '', ''
    y0, gap = 20, 142
    # 1 day one ≈ flat guess
    y = y0
    sx = scale(0.538, 0.541, 60, 340)
    o += g(ln(60, y + 60, 340, y + 60, 's-axis') + dot(sx(0.5392), y + 60, 11, 'f-acc') + dot(sx(0.5395), y + 60, 11, 'f-mute', ' style="opacity:.85"')
           + t(sx(0.5392) - 16, y + 38, '0.5392', 'a-xs2 a-num a-acc', 'end') + t(sx(0.5395) + 16, y + 38, '0.5395', 'a-xs2 a-num'), M('rise'))
    html += box(420, y + 18, 1200, '<strong>On day one, Plux is close to a guess.</strong> Before a student’s first answer, its error is 0.5392, against 0.5395 for a flat guess.', 'ab-lim')
    # 2 one course
    y = y0 + gap
    sq = ''.join(f'<rect x="{60 + (k % 10) * 28}" y="{y + 28 + (k // 10) * 28}" width="20" height="20" rx="3" class="{"f-acc" if k == 0 else "f-hair"}"/>' for k in range(30))
    o += g(sq, M('rise', d=60))
    html += box(420, y + 18, 1200, '<strong>One course taught our models.</strong> The picker and the memory model learned from one databases course with 1,261 students.', 'ab-lim')
    # 3 no learning-gain test
    y = y0 + 2 * gap
    o += g(ln(60, y + 100, 340, y + 100, 's-axis') + ln(60, y + 100, 60, y + 10, 's-axis') + f'<path d="M70 {y + 90} L330 {y + 30}" class="s-dash" style="stroke-dasharray:4 10"/>'
           + t(200, y + 72, 'not tested', 'a-xs', 'middle'), M('rise', d=120))
    html += box(420, y + 18, 1200, '<strong>We haven’t shown that students learn faster.</strong> We predict their next answers well. A learning-gain test needs a real trial.', 'ab-lim')
    # 4 final exam r = 0.08
    y = y0 + 3 * gap
    import random
    rnd = random.Random(8)
    cloud = ''.join(dot(70 + rnd.random() * 260, y + 18 + rnd.random() * 84, 4, 'f-mute') for _ in range(70))
    o += g(cloud + ln(60, y + 108, 340, y + 108, 's-axis') + t(340, y + 10, 'r = 0.08', 'a-xs2 a-num', 'end'), M('rise', d=180))
    html += box(420, y + 18, 1200, '<strong>The final-exam check was unusable.</strong> Quiz scores and final-exam marks barely moved together, so it can’t judge a badge.', 'ab-lim')
    # 5 programming course's own exam
    y = y0 + 4 * gap
    o += g(f'<rect x="60" y="{y + 30}" width="{14.9 * 14}" height="26" rx="3" class="f-mute"/>' + t(60 + 14.9 * 14 + 12, y + 50, '14.9%', 'a-xs2 a-num')
           + f'<rect x="60" y="{y + 68}" width="{16.5 * 14}" height="26" rx="3" class="f-acc"/>' + t(60 + 16.5 * 14 + 12, y + 88, '16.5%', 'a-xs2 a-num a-acc'), M('grow', d=240))
    html += box(420, y + 18, 1200, '<strong>On the programming course’s own exam, our badges did slightly worse.</strong> 16.5% of our badges didn’t hold up, against 14.9% for “finished the work”.', 'ab-lim')
    return stage(o, html)


put('What we can’t claim yet: prediction, not learning.', s_cant(), title='What we can’t claim yet: we predict answers, not learning.')


# ═════════════════════════════════════════════════════════════════════════════
#  PLANNER
# ═════════════════════════════════════════════════════════════════════════════
def s_rules():
    """The planner as a sieve: every rule narrows the plans; the student's own picks are the only thing it may relax."""
    rules = [('Offered this semester', 'catalogue'), ('Prerequisites come first', 'catalogue'), ('At most 28 credits a semester', 'rulebook'),
             ('At most 32 contact hours a week', 'rulebook'), ('Open-elective slots', 'programme'), ('One course per slot, no clashes', 'timetable'),
             ('Every core course of the programme', 'programme'), ('The student’s own picks', 'the student')]
    o, html = '', ''
    cx, top, gap = 790, 120, 64
    # candidate plans raining in
    import random
    rnd = random.Random(3)
    o += g(''.join(dot(cx - 380 + rnd.random() * 760, 30 + rnd.random() * 60, 4, 'f-mute') for _ in range(90)), M('fade'))
    for i, (lab, src) in enumerate(rules):
        y = top + i * gap
        half = 400 - i * 40
        us = src == 'the student'
        o += g(ln(cx - half, y, cx + half, y, 's-acc' if us else 's-ink2') + t(cx - half - 22, y + 8, lab, 'a-sm' + (' a-acc' if us else ''), 'end')
               + t(cx + half + 22, y + 8, src, 'a-xs'), M('rise', d=60 * i))
    yb = top + len(rules) * gap - 10
    o += g(dot(cx, yb + 30, 12, 'f-acc') + t(cx, yb + 74, 'one plan', 'a-lab a-acc', 'middle'), M('mark', step=1))
    html += words(['<strong>Then it picks the best plan:</strong> the most goal coverage, then earlier semesters, then course code. Ties break the same way every run.',
                   '<strong>When nothing fits,</strong> it drops the fewest of the student’s own picks. It never bends an institute rule.',
                   '<strong>35 students</strong> went from a relaxed plan to a fully valid one when we switched to this planner.',
                   '<strong>169 of 169</strong> synthetic test plans pass the checker, each solved in 1.6 s or less. It checks credits, contact hours, prerequisites, offerings, slots, CGPA, permissions and backlogs.'],
                  1340, 120, 350, 'sm', M('rise', step=1))
    return stage(o, html)


put('The planner’s rulebook, objective and fallback.', s_rules(), title='Every rule narrows the plan. Only the student’s picks can bend.')


def s_cases():
    """Adobe's 8 cases × 3 students, as a ledger: what changed in each plan; the refusals name the rule."""
    studs = ['Mechanical → software', 'Economics → quant', 'Computer science → founder']
    cases = [('Weekly hours cut', ['390 → 240 min, 62 → 38 items', '295 → 120 min, 56 → 22 items', '480 → 240 min, 93 → 45 items']),
             ('No elective headroom', ['Refused: 3 required slots stay', 'Refused: 1 required slot stays', 'Refused: 3 required slots stay']),
             ('CGPA crosses 7.5', ['7.4 → 7.6: courses unchanged', '7.91 → 7.3: standing updated', '6.94 → 7.6: standing only']),
             ('A course moves semester', ['MEX39 moves; MEX40 replaces it', 'HSX25 moves; HSX26 replaces it', 'CSX29 moves; CSX30 replaces it']),
             ('Quiz answered wrong', ['12 wrong: stays in practice'] * 3),
             ('Quiz answered right', ['3 of 3 right: proven, next topic', '6 of 6 right: proven, next topic', '1 of 1 right: proven, next topic']),
             ('Goal changed', ['Software → AI: weekly topics swap', 'Quant → finance: sem 7 courses swap', 'Founder → software: sems 7, 8 swap']),
             ('An edit that breaks a rule', ['Refused: it’s a compulsory course'] * 3)]
    o, html = '', ''
    cx0, cw, y0, rh = 400, 430, 56, 68   # the room left under case 8 carries the reasons
    for j, s in enumerate(studs):
        html += box(cx0 + j * cw, 6, cw - 30, s, 'ab-colhead')
    for i, (lab, cells) in enumerate(cases):
        y = y0 + i * rh
        last = i == len(cases) - 1
        if not last: o += ln(40, y + rh - 10, 1690, y + rh - 10, 's-hair')
        o += t(40, y + 38, str(i + 1), 'a-mid a-num ' + ('a-good' if last else 'a-mute'))
        html += box(100, y + 10, 280, lab, 'ab-rowhead' + (' good' if last else ''))
        for j, c in enumerate(cells):
            html += box(cx0 + j * cw, y + 12, cw - 40, c, 'ab-cell' + (' good' if last else ''), '', M('rise', d=30 * i))
    html += box(cx0, y0 + 8 * rh + 24, 1250, 'Why refuse: without its required electives (case 2) or a compulsory course (case 8), the student can’t finish the degree. '
                'Plux names the rule and keeps the old plan. These 6 refusals are the right answer, not failed tests. '
                '8 cases × 3 students = 24 edits: 18 applied, 6 refused, run on the new core loop. The three students are synthetic. '
                'Slide [[S:Every plan starts from]]’s “3 of 3” rows are cases 1, 4, 7 and 6: the plan moved the right way for all three students.', 'ab-cell')
    return stage(o, html)


put('Adobe’s 8 cases, before and after.', s_cases(), title='Adobe’s 8 cases, case by case, and why 6 were refused.')


def s_minutes():
    """Where tonight's minutes go: a waterfall from the normal split to this student's split, then the four week types."""
    steps_ = [('A normal course day', 60, None), ('CPI 6.0, below the 7.0 target', 6, '+'), ('A full point below target', 10, '+'),
              ('Latest SPI 0.5 below CPI', 2.5, '+'), ('4 of 10 course skills still weak', 4, '+')]
    o, html = '', ''
    x0, y0, gap, sc = 380, 70, 72, 9.0
    run = 0
    for i, (lab, v, sign) in enumerate(steps_):
        y = y0 + i * gap
        a = run
        run = run + v
        o += t(x0 - 26, y + 30, lab, 'a-sm', 'end')
        o += g(f'<rect x="{x0 + a * sc}" y="{y + 6}" width="{v * sc}" height="38" rx="3" class="{"f-ink" if sign is None else "f-acc"}"/>'
               + t(x0 + run * sc + 14, y + 33, (f'+{v:g}' if sign else f'{v:g}%'), 'a-xs2 a-num ' + ('a-acc' if sign else '')), M('grow', step=None if i == 0 else 1, d=90 * i))
        if i:
            o += ln(x0 + a * sc, y - 28, x0 + a * sc, y + 6, 's-guide')
    y = y0 + len(steps_) * gap
    o += g(ln(x0, y, x0 + 100 * sc, y, 's-axis') + f'<rect x="{x0}" y="{y + 18}" width="{82.5 * sc}" height="52" rx="3" class="f-acc"/>'
           + f'<rect x="{x0 + 82.5 * sc}" y="{y + 18}" width="{17.5 * sc}" height="52" rx="3" class="f-ink"/>'
           + t(x0 + 18, y + 53, 'Coursework 82.5%: 198 of 240 minutes', 'a-lab a-ground') + t(x0 + 100 * sc + 18, y + 53, 'Goal 17.5%: 42 min', 'a-lab')
           + t(x0 - 26, y + 53, 'This student, tonight', 'a-lab', 'end'), M('rise', step=2))
    # the four kinds of week
    ky = y + 170
    o += eyebrow(x0 - 300, ky - 40, 'The starting split moves with the week')
    for k, (lab, c) in enumerate([('Normal course day', 60), ('Protect CPI', 75), ('Goal sprint', 45), ('Exam window', 80)]):
        x = x0 - 300 + k * 330
        o += g(t(x, ky, lab, 'a-sm') + f'<rect x="{x}" y="{ky + 16}" width="{c * 2.8}" height="20" rx="2" class="f-acc"/>'
               + f'<rect x="{x + c * 2.8}" y="{ky + 16}" width="{(100 - c) * 2.8}" height="20" rx="2" class="f-ink"/>' + t(x, ky + 64, f'{c} coursework · {100 - c} goal', 'a-xs a-num'), M('rise', step=3, d=60 * k))
    html += box(x0 + 100 * sc + 60, 70, 300, 'Required work and due reviews go in first. A course session that also serves the goal counts once.', 'ab-cap')
    html += box(x0 + 100 * sc + 60, 230, 300, 'Illustrative student, synthetic inputs.', 'ab-cap')
    html += box(x0 + 100 * sc + 60, 290, 300, 'The goal starts at 40% on a normal day. Signals move time to coursework; only Goal Sprint moves it back.', 'ab-cap')
    return stage(o, html)


put('Here’s where the minutes go.', s_minutes(), title='Tonight’s 240 minutes: 198 for coursework, 42 for the goal.')


def s_saturday():
    """Plan-field: a kept-free Saturday. The two blocks slide to the days either side; reviews stay put; the cap holds."""
    days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    o, html = '', ''
    x0, base, cw, sc = 160, 600, 190, 4.2
    cap = 90
    o += g(ln(x0 - 20, base - cap * sc, x0 + 7 * cw, base - cap * sc, 's-dash-acc') + t(x0 - 34, base - cap * sc + 7, '90 min cap', 'a-xs2 a-acc', 'end')
           + ln(x0 - 20, base, x0 + 7 * cw, base, 's-axis'), M('fade'))
    for i, d in enumerate(days):
        x = x0 + i * cw
        o += t(x + 70, base + 40, d, 'a-sm', 'middle')
        if d == 'Sat':
            o += g(f'<rect x="{x}" y="{base - 60 * sc}" width="140" height="{60 * sc}" rx="6" class="s-dash" style="fill:none"/>'
                   + t(x + 70, base - 60 * sc - 54, 'Kept free', 'a-lab', 'middle') + t(x + 70, base - 60 * sc - 24, 'hackathon', 'a-xs', 'middle'), M('fade', step=1))
            continue
        o += g(f'<rect x="{x}" y="{base - 30 * sc + 2}" width="140" height="{30 * sc - 4}" rx="6" class="f-ink"/>'
               + f'<rect x="{x}" y="{base - 60 * sc + 2}" width="140" height="{30 * sc - 4}" rx="6" class="f-ink"/>', M('grow-y', d=40 * i))
        if d in ('Fri', 'Sun'):
            o += g(f'<rect x="{x}" y="{base - 90 * sc + 2}" width="140" height="{30 * sc - 4}" rx="6" class="f-acc"/>' + t(x + 70, base - 75 * sc + 8, 'moved', 'a-sm a-ground', 'middle'), M('rise', step=1, d=200))
        if d in ('Mon', 'Wed', 'Fri', 'Sun'):
            o += g(f'<rect x="{x + 56}" y="{base - (90 if d in ("Fri", "Sun") else 60) * sc - 52}" width="28" height="28" rx="4" class="f-good"/>', M('rise', d=300))
    sat = x0 + 5 * cw
    o += g(f'<path d="M{sat - 8} {base - 75 * sc} H{sat - cw + 150}" class="s-acc" marker-end="url(#ab-tip)"/>'
           + f'<path d="M{sat + 148} {base - 75 * sc} H{sat + cw - 8}" class="s-acc" marker-end="url(#ab-tip)"/>', M('draw', step=1, d=120))
    o += g(f'<rect x="{x0}" y="30" width="22" height="22" rx="4" class="f-good"/>' + t(x0 + 34, 48, 'a review stays where memory needs it', 'a-xs')
           + f'<rect x="{x0 + 470}" y="30" width="22" height="22" rx="4" class="f-acc"/>' + t(x0 + 504, 48, 'a block that moved', 'a-xs'), M('fade'))
    html += box(x0 + 7 * cw + 10, 120, 190, 'The week still adds up, and no day goes over the cap.', 'ab-cap', '', M('rise', step=1))
    html += box(x0 + 7 * cw + 10, 560, 190, 'Illustrative week.', 'ab-cap')
    return stage(o, html)


add_after('Here’s where the minutes go.', 'Keep Saturday free, and the week still adds up.', s_saturday())


# ═════════════════════════════════════════════════════════════════════════════
#  ALGORITHMS (every fact and formula from research/algorithms.md; the proof gate is the count rule)
# ═════════════════════════════════════════════════════════════════════════════
A_ = 'Algorithms: what the core loop runs, and everything it was tested against.'


def s_loop():
    """Chapter opener: the core loop as one ring of eight jobs; for each, what ships and what it was tested against."""
    jobs = [('Pick the next question', 'Practice aimed at a 70% chance, reviews at 90%', 'Information-gain, blended and gated pickers'),
            ('Weigh each answer', 'Credit and weight from hints, retries and time', 'Right or wrong only'),
            ('Predict the next answer', 'Ability model that starts from the student', 'Elo, grid IRT, LKT, PFA, BKT, a hand-over'),
            ('Learn question difficulty', 'Nightly fit, with the whole bank anchored', 'No anchor, tonight-only, joint and 3PL fits'),
            ('Decide “proven”', 'Two clean passes, then a fresh check alone', '16 rules on real data, 20 gates in a toy world'),
            ('Schedule reviews', 'FSRS-7, every answer counts, two strikes', 'Fixed ladder, Leitner, SM-2, FSRS-6, half-life'),
            ('Spot trouble', 'A fast-guess filter and a stuck rule', 'Two-of-three, wheel-spin, a learned detector'),
            ('Start a new skill', 'The student’s ability elsewhere, then the transcript', 'Every skill from zero')]
    cx, cy, rx, ry = 848, 372, 420, 230
    o = f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" class="s-dash"/>'
    html = ''
    for i, (job, ships, tried) in enumerate(jobs):
        a = -math.pi / 2 + i * 2 * math.pi / 8
        x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
        o += g(dot(x, y, 14, 'f-acc') + t(x, y + 7, str(i + 1), 'a-xs2 a-ground a-num', 'middle'), M('mark', d=70 * i))
        c = math.cos(a)
        w = 380
        if abs(c) < 0.2:
            w, al = 560, 'center'
            bx = x - w / 2
            by = y - 128 if math.sin(a) < 0 else y + 24
        else:
            sn = math.sin(a)
            by = y - 44 if abs(sn) < 0.2 else (y - 104 if sn < 0 else y - 6)
            bx, al = (x + 30, 'left') if c > 0 else (x - 30 - w, 'right')
        html += box(bx, by, w, f'<div class="lj">{job}</div><div class="ls">{ships}</div><div class="lt">Tried: {tried}</div>', 'ab-job', f'text-align:{al}', M('rise', d=70 * i))
    html += box(cx - 160, cy - 30, 320, 'One loop runs on every answer.', 'ab-hub', 'text-align:center')
    return stage(o, html)


put(A_, s_loop(), title='Eight jobs in the core loop: what ships, and what we tried.')


def s_ability():
    o, html = '', ''
    # the curve: chance right against (ability − difficulty), with a guess floor; unsure = flatter
    x0, x1, yb, yt = 860, 1650, 560, 130
    sx = scale(-4, 4, x0, x1); sy = lambda p: yb - p * (yb - yt)
    c = 0.25
    sure = ' L'.join(f'{sx(z):.1f} {sy(c + (1 - c) / (1 + math.exp(-z))):.1f}' for z in [i / 10 for i in range(-40, 41)])
    unsure = ' L'.join(f'{sx(z):.1f} {sy(c + (1 - c) / (1 + math.exp(-z / math.sqrt(1 + math.pi * 2.5 / 8)))):.1f}' for z in [i / 10 for i in range(-40, 41)])
    o += g(ln(x0, yb, x1, yb, 's-axis') + ln(x0, yb, x0, yt, 's-axis') + ln(sx(0), yb, sx(0), yt, 's-guide')
           + t(x1, yb + 40, 'student’s ability minus the question’s difficulty', 'a-xs', 'end') + t(x0 - 14, yt + 6, '100%', 'a-xs a-num', 'end')
           + t(x0 - 14, sy(c) + 6, 'guess', 'a-xs', 'end') + ln(x0, sy(c), x1, sy(c), 's-guide'), M('fade'))
    o += g(f'<path d="M{unsure}" class="s-ink2" style="stroke-dasharray:6 8"/>', M('draw', step=1))
    o += g(f'<path d="M{sure}" class="s-acc"/>', M('draw'))
    o += g(t(sx(1.9), sy(0.93) - 6, 'sure of the student', 'a-xs2 a-acc', 'end') + t(sx(2.2), sy(0.72) + 34, 'unsure: a gentler curve', 'a-xs2'), M('rise', step=1))
    html += texm(['#chance right: a guess floor, then ability against difficulty, softened when unsure',
                  r'p = c + (1-c)\,\sigma(z), \qquad z = \frac{\theta - b}{\sqrt{1 + \pi v/8}}',
                  '#after each first try, 3 Newton steps',
                  r'w = 0.7^{\text{hints}}\ \ (\times 0.5 \text{ if revealed})',
                  r'v_0 = \min(0.5,\ v + 0.010), \qquad q = \sigma(t - b), \qquad r = (1-c)\,q\,(1-q)',
                  r'\text{grad} = \frac{w\,(y-p)\,r}{p(1-p)} - \frac{t-\theta}{v_0}, \qquad \text{info} = \frac{w\,r^2}{p(1-p)} + \frac{1}{v_0}',
                  r't \leftarrow t + \operatorname{clip}(\text{grad}/\text{info},\ \pm 0.60), \qquad \theta \leftarrow t',
                  r'v \leftarrow 1 \Big/ \left(\frac{1}{v_0} + \frac{w\,r^2}{p(1-p)}\right)'], 0, 0, 820, 23)
    html += words(['<strong>θ</strong> is ability, <strong>v</strong> how unsure we are, <strong>b</strong> difficulty. <strong>c</strong> is a lucky guess: 1 over the options for MCQ, 0.10 for multi-select, 0.02 otherwise.'], 860, 0, 800, 'sm')
    html += box(760, 640, 920, '<b class="acc">0.4291</b> log loss on 299,566 real answers · <b>0.804</b> AUC · <b>0.017</b> calibration error', 'ab-stat', '', M('rise', step=2))
    return stage(o, html)


put('The ability model predicts every first try from the student’s ability and the question’s difficulty.', s_ability(),
    title='Ability against difficulty predicts every first try.')


def s_target():
    o, html = '', ''
    x0, x1, y = 80, 1600, 130
    sx = scale(0, 1, x0, x1)
    o += g(ln(x0, y, x1, y, 's-axis') + ''.join(ln(sx(v / 10), y - 8, sx(v / 10), y + 8, 's-axis') + t(sx(v / 10), y + 40, f'{v * 10}%', 'a-xs a-num', 'middle') for v in range(0, 11)), M('fade'))
    o += g(f'<rect x="{sx(.5)}" y="{y - 70}" width="{sx(.9) - sx(.5)}" height="56" rx="6" class="s-band"/>' + dot(sx(.7), y, 14, 'f-acc')
           + t(sx(.7), y - 86, 'Practice: aim at 70%, band ± 20', 'a-lab a-acc', 'middle'), M('grow'))
    o += g(f'<rect x="{sx(.82)}" y="{y + 64}" width="{sx(.98) - sx(.82)}" height="44" rx="6" class="s-band-ink"/>' + dot(sx(.9), y, 12, 'f-ink')
           + t(sx(.9), y + 140, 'Reviews: aim at 90%, band ± 8', 'a-lab', 'middle'), M('grow', step=1))
    # pick order
    order = ['A review re-check', 'A review that is due', 'A proof check', 'Practice']
    oy = 330
    o += eyebrow(x0, oy - 20, 'What comes first')
    for k, s in enumerate(order):
        x = x0 + k * 340
        o += g(dot(x + 14, oy + 30, 14, 'f-acc' if k == 3 else 'f-ink') + t(x + 14, oy + 37, str(k + 1), 'a-xs2 a-ground a-num', 'middle') + t(x + 40, oy + 38, s, 'a-sm')
               + (f'<path d="M{x + 290} {oy + 30} h30" class="s-ink2" marker-end="url(#ab-tip)"/>' if k < 3 else ''), M('in-l', step=2, d=80 * k))
    html += words(['Seven in ten is hard enough to learn from, and easy enough to keep going.',
                   'Inside the band, Plux picks the least-answered question, so new questions get calibrated.',
                   'A review tests memory, not the edge of ability: a 70% question fails 3 in 10 even for someone who remembers.',
                   '70% is our design choice, not fitted to data. We haven’t yet measured how often students actually get 7 in 10 right.'], x0, 430, 820, 'sm', M('rise', step=2))
    html += texm(['#practice: inside the band first',
                  r'\text{in band: fewest answers, then } |p - 0.70|',
                  r'\text{none in band: } |p - 0.70|, \text{ then most information } I',
                  r'I = \frac{\big((1-c)\,q\,(1-q)\big)^2}{p\,(1-p)}',
                  '#review',
                  r'\text{fresh in band} \to \text{in band} \to \text{closest}'], 980, 400, 716, 23)
    return stage(o, html)


put('Plux aims each practice question at a 70% chance, and each review at 90%.', s_target(), title='Practice aims at a 70% chance. Reviews aim at 90%.')


def s_difficulty():
    o, html = '', ''
    pts = [('0–9', .5449), ('10–29', .4627), ('30–99', .4553), ('100–299', .4508), ('300+', .4256)]
    x0, x1, yb, yt = 760, 1600, 470, 90
    sy = lambda v: yb - (v - .40) / (.56 - .40) * (yb - yt)
    xs = [x0 + 60 + k * (x1 - x0 - 120) / 4 for k in range(5)]
    o += g(ln(x0, yb, x1, yb, 's-axis') + ''.join(t(x, yb + 36, lab, 'a-xs a-num', 'middle') for x, (lab, _) in zip(xs, pts))
           + t(x1, yb + 70, 'answers the question has had', 'a-xs', 'end') + ''.join(ln(x0, sy(v), x1, sy(v), 's-guide') + t(x0 - 14, sy(v) + 6, f'{v:.2f}', 'a-xs a-num', 'end') for v in (.42, .46, .50, .54))
           + t(x0, yt - 26, 'Error on new questions, lower is better', 'lbl-eyebrow'), M('fade'))
    path = ' L'.join(f'{x:.1f} {sy(v):.1f}' for x, (_, v) in zip(xs, pts))
    o += g(f'<path d="M{path}" class="s-acc"/>' + ''.join(dot(x, sy(v), 9, 'f-acc') + t(x + 14, sy(v) - 14, f'{v:.4f}', 'a-xs2 a-num') for x, (_, v) in zip(xs, pts)), M('draw'))
    html += texm(['#start from the teacher’s rating, about −3 to +3',
                  r'b_0 = \frac{\text{rating} - 5.5}{1.5}',
                  '#nightly, 5 Newton steps, prior N(b₀, 4.0)',
                  r'a_{\text{eff}} = \frac{1}{\sqrt{1 + \pi\, v_{\text{student}}/8}}',
                  r'P = c + (1-c)\,\sigma\big(a_{\text{eff}}\,(\theta - b)\big)',
                  r'b \leftarrow b + \frac{g - (b - b_0)/4.0}{1/4.0 + \text{info}}',
                  r'|b - b_0| \le 3.0 \text{ per night}',
                  '#calibrated after 3 answers; the anchor shifts every calibrated b so that',
                  r'\operatorname{mean}(b - b_0) = 0'], 0, 10, 790, 24)
    html += words(['<strong>A teacher’s rating barely predicts true difficulty:</strong> they agree at 0.26. After calibration, 0.98.',
                   'Only clean answers count: first sight, first try, no hint, not a fast guess.'], x0, 580, 900, 'sm', M('rise', step=1))
    return stage(o, html)


put('Question difficulty starts as a teacher’s rating and is re-estimated every night from clean answers.', s_difficulty(),
    title='A question’s difficulty starts as a guess, then learns nightly.')


def _mult(s):
    '''“credit × 0.7” → typeset; plain phrases stay words.'''
    if not s: return ''
    if s.startswith('credit') or s.startswith('weight'):
        head, _, rest = s.partition(' ')
        return tex(r'\text{' + head + '}' + (r'\ ' + rest.replace('×', r'\times ') if rest else ''))
    if s.startswith('× '):
        num, _, tail = s[2:].partition(' ')
        return tex(r'\times ' + num) + ' ' + tail
    return s


def s_credit():
    o, html = '', ''
    rows = [('Right, first try, no help', 'credit 1', 'weight 1'), ('Wrong', 'credit 0', 'weight 1'), ('Solution revealed', 'credit 0', 'weight × 0.5'),
            ('Each hint before answering', 'credit × 0.7', 'a worked step counts twice'), ('Each extra attempt', 'credit × 0.5', '× 0.85 for code and long answers'),
            ('A lesson opened since the last answer', 'credit × 0.8', ''), ('Answer changed before submitting', 'credit × 0.85', ''),
            ('Slower than twice the expected time', 'credit × 0.85', ''), ('Fast MCQ right, under 0.2× expected', '', 'weight × 0.5'),
            ('A question seen before', '', 'weight × 0.5'), ('Second miss in a row', '', 'weight × 1.25')]
    y0, gap = 30, 58
    o += eyebrow(40, y0, 'How it was answered') + eyebrow(560, y0, 'Credit: what it shows') + eyebrow(940, y0, 'Weight: how much to trust it')
    for i, (lab, cr, w) in enumerate(rows):
        y = y0 + 50 + i * gap
        o += g(t(40, y, lab, 'a-sm') + ln(40, y + 20, 1320, y + 20, 's-hair'), M('rise', d=30 * i))
        html += box(560, y - 30, 370, _mult(cr), 'ab-texs acc', '', M('rise', d=30 * i)) + box(940, y - 30, 400, _mult(w), 'ab-texs', '', M('rise', d=30 * i))
    # slope: bad badges, right/wrong only vs every signal
    sx0, sx1, yt, yb = 1430, 1630, 150, 560
    sy = lambda v: yb - v / 12 * (yb - yt)
    o += g(ln(sx0, sy(10.3), sx1, sy(4.8), 's-acc') + dot(sx0, sy(10.3), 10, 'f-mute') + dot(sx1, sy(4.8), 12, 'f-acc')
           + t(sx0, sy(10.3) - 22, '10.3%', 'a-mid a-num', 'middle') + t(sx1, sy(4.8) + 62, '4.8%', 'a-mid a-num a-acc', 'middle')
           + t(sx0, yb + 40, 'right or wrong', 'a-xs', 'middle') + t(sx1, yb + 40, 'every signal', 'a-xs', 'middle'), M('draw', step=1))
    html += box(1360, 40, 336, 'Badges that didn’t hold up, on algebra-tutor logs', 'ab-cap', 'text-align:center')
    html += box(1360, 640, 336, 'Right or wrong alone is what most tutors use.', 'ab-cap', 'text-align:center', M('rise', step=1))
    return stage(o, html)


put('Each answer counts by how it was answered, not only whether it was right.', s_credit(), title='Each answer counts by how it was answered, not just if.')


def s_proof():
    o, html = '', ''
    # belief over ability, with the mastery line
    x0, x1, yb = 40, 640, 300
    sx = scale(-3, 4, x0, x1)
    bell = lambda z: math.exp(-(z - 1.6) ** 2 / (2 * 0.8 ** 2))
    pts = [(-3 + i * 0.05) for i in range(141)]
    curve = ' L'.join(f'{sx(z):.1f} {yb - bell(z) * 190:.1f}' for z in pts)
    bar = 0.85
    area = f'M{sx(bar):.1f} {yb} L' + ' L'.join(f'{sx(z):.1f} {yb - bell(z) * 190:.1f}' for z in pts if z >= bar) + f' L{sx(4):.1f} {yb} Z'
    o += g(ln(x0, yb, x1, yb, 's-axis') + t(x1, yb + 34, 'ability on this skill', 'a-xs', 'end'), M('fade'))
    o += g(f'<path d="{area}" class="s-area"/>' + f'<path d="M{curve}" class="s-acc"/>', M('draw'))
    o += g(ln(sx(bar), yb, sx(bar), 70, 's-dash') + t(sx(bar) - 10, 62, '70% on a typical question', 'a-xs2', 'end'), M('rise'))
    o += t(x0, 30, 'Plux keeps a full belief, not one score', 'lbl-eyebrow')
    html += texm(['#each answer reshapes the belief, weighted by how it was answered',
                  r'\text{post}(\theta) \propto \text{post}(\theta)\, P(\theta)^{w y}\, \big(1 - P(\theta)\big)^{w(1-y)}',
                  '#forgetting pulls it back toward the prior',
                  r'f = 0.5^{\,\text{days}/30}, \qquad \text{post} \leftarrow f\,\text{post} + (1-f)\,\text{prior}',
                  '#mastery is the belief’s share above a 70% chance on the reference question',
                  r'\text{mastery} = \Pr\!\left(\theta \ge b_{\text{ref}} + \ln\frac{0.7}{0.3}\right)'], 0, 372, 730, 24)
    # the gate, with the real cards
    gx = 760
    o += t(gx, 30, 'The proof itself is a count', 'lbl-eyebrow')
    html += ui('assets/ui/cards/databases-progress@2x.png', 150, gx, 70, '', M('place'))
    marks = [('clean pass', 'family one'), ('clean pass', 'family two'), ('fresh check', 'unseen, alone')]
    for k, (a, b) in enumerate(marks):
        x = gx + 190 + k * 160
        o += g(dot(x + 30, 200, 24, 'f-good') + f'<path d="M{x + 19} 200 l8 8 l14 -16" class="s-ink" style="stroke:var(--ground);stroke-width:4"/>'
               + t(x + 30, 254, a, 'a-xs2', 'middle') + t(x + 30, 280, b, 'a-xs', 'middle'), M('rise', step=1, d=200 * k))
    html += ui('assets/ui/cards/databases-proven@2x.png', 160, gx + 690, 62, '', M('place', step=1, d=700))
    html += box(gx, 330, 840, 'Hints and repeats never count toward a proof. Advanced asks for more: two hard passes, one of them timed.', 'ab-cap')
    # held up on real students
    hy = 440
    o += t(gx, hy, 'Didn’t hold up on the next three new questions', 'lbl-eyebrow')
    sx2 = scale(0, 40, gx + 230, gx + 900)
    for k, (course, us, fin) in enumerate([('Databases', 3.3, 7.1), ('Algebra tutor', 4.8, 14.1), ('Programming', 23.4, 37.0)]):
        y = hy + 60 + k * 70
        o += g(t(gx + 200, y + 7, course, 'a-sm', 'end') + ln(sx2(us), y, sx2(fin), y, 's-gap') + dot(sx2(fin), y, 9, 'f-mute') + dot(sx2(us), y, 11, 'f-acc')
               + t(sx2(us), y - 18, f'{us}%', 'a-xs2 a-num a-acc', 'middle') + t(sx2(fin), y - 18, f'{fin}%', 'a-xs2 a-num', 'middle'), M('rise', step=2, d=80 * k))
    o += g(dot(gx + 230, hy + 270, 8, 'f-acc') + t(gx + 246, hy + 277, 'Plux proof', 'a-xs') + dot(gx + 400, hy + 270, 8, 'f-mute') + t(gx + 416, hy + 277, 'finished the work', 'a-xs'), M('fade', step=2))
    return stage(o, html)


put('The proof rule keeps a full belief over ability and needs a fresh, unaided check.', s_proof(), title='Proven means two clean passes, then a fresh check alone.')


def s_memory():
    o, html = '', ''
    x0, x1, yb, yt = 40, 900, 470, 70
    sx = scale(0, 30, x0, x1); sy = lambda r: yb - (r - .5) / .5 * (yb - yt)
    fast = lambda t_: (1 + 0.9 * t_) ** -0.55
    slow = lambda t_: (1 + 0.03 * t_) ** -0.5
    blend = lambda t_: 0.35 * fast(t_) + 0.65 * slow(t_)
    tt = [i * 0.1 for i in range(301)]
    P = lambda f: ' L'.join(f'{sx(x):.1f} {sy(max(f(x), .5)):.1f}' for x in tt)
    o += g(ln(x0, yb, x1, yb, 's-axis') + ln(x0, yb, x0, yt, 's-axis') + ''.join(t(x0 - 12, sy(v) + 6, f'{int(v * 100)}%', 'a-xs a-num', 'end') for v in (.5, .75, 1))
           + t(x1, yb + 36, 'days since the last review', 'a-xs', 'end'), M('fade'))
    o += g(f'<path d="M{P(fast)}" class="s-dash"/>' + t(sx(2.2) + 8, sy(.6) + 10, 'fast memory', 'a-xs2'), M('draw', step=1))
    o += g(f'<path d="M{P(slow)}" class="s-dash"/>' + t(sx(24), sy(slow(24)) - 16, 'slow memory', 'a-xs2', 'middle'), M('draw', step=1))
    o += g(f'<path d="M{P(blend)}" class="s-acc"/>', M('draw'))
    # where blend crosses 90%
    tc = next(x for x in tt if blend(x) <= .9)
    o += g(ln(x0, sy(.9), x1, sy(.9), 's-dash-acc') + dot(sx(tc), sy(.9), 11, 'f-acc') + t(sx(9.5), sy(.9) - 16, 'review when recall falls to 90%', 'a-lab a-acc'), M('mark', step=2))
    html += texm(['#recall blends a slow and a fast memory',
                  r'R(t) = \frac{w_1 r_1 + w_2 r_2}{w_1 + w_2}, \qquad r_1 \text{ same shape on } S_f',
                  r'r_2 = (1 + k_2 t)^{-d_2}, \qquad k_2 \propto \frac{e^{(D-5)(w_{32}-0.3)}}{S}',
                  r'w_1 = w_{27}\, S_f^{-w_{29}}, \qquad w_2 = w_{28}\, S^{w_{30}}\, e^{(D-5)(w_{31}-0.5)}',
                  '#stability after a pass, after a fail; then difficulty',
                  r"S' = S\,\big(1 + e^{w_0-1.5}\,(11-D)\,S^{-w_1}\,(e^{(1-R)w_2} - 1)\big)",
                  r"S' = \min\!\big(S,\ w_3\,((S+1)^{w_4} - 1)\,e^{(1-R)w_5}\big)",
                  r"D' = 0.01\,D_0 + 0.99\,\big(D - w_6\,(g-3)(10-D)/9\big)"], 930, 0, 766, 22)
    html += words(['FSRS-7: 34 weights, checked line by line against the reference. The card starts when the skill is proven.', 'Every answer updates the card, same-day ones too. Wrong is Again, right with a hint or slow is Hard, else Good.'], 930, 470, 766, 'sm')
    sx2 = scale(.53, .66, 300, 1600)
    yy = 668
    o += g(ln(300, yy, 1600, yy, 's-axis') + t(280, yy + 7, 'Log loss, 12,345 real reviews', 'a-xs', 'end')
           + ''.join(dot(sx2(v), yy, 11 if k == 0 else 8, c) + t(sx2(v), yy - 22 if k != 1 else yy + 38, f'{lab} {v:.4f}', 'a-xs2 a-num ' + ('a-acc' if k == 0 else ''), 'middle')
                     for k, (lab, v, c) in enumerate([('ours', .5508, 'f-acc'), ('flat guess', .5442, 'f-ref'), ('FSRS-6', .5996, 'f-mute'), ('old fixed steps', .6450, 'f-mute')])), M('rise', step=2))
    return stage(o, html)


put('The memory model blends a fast and a slow memory to time each review.', s_memory(), title='A fast and a slow memory decide when to review.')


def s_strikes():
    o, html = '', ''
    # two strikes
    o += t(40, 30, 'Two strikes before a lapse', 'lbl-eyebrow')
    nodes = [(90, 120, 'f-ink', 'A due review is missed'), (90, 230, 'f-acc', 'At risk: one fresh re-check, aimed at 90%')]
    for x, y, c, s in nodes:
        o += g(dot(x, y, 14, c) + t(x + 34, y + 8, s, 'a-sm'), M('rise'))
    o += g(ln(90, 134, 90, 216, 's-ink2', ' marker-end="url(#ab-tip)"'), M('draw'))
    o += g(f'<path d="M90 244 V320 H140" class="s-good" marker-end="url(#ab-tip)"/>' + t(160, 328, 'Pass: retained', 'a-lab a-good')
           + f'<path d="M90 300 V400 H140" class="s-bad" marker-end="url(#ab-tip)"/>' + t(160, 408, 'Fail: lapsed. Back to practice, card kept.', 'a-lab a-bad'), M('draw', step=1))
    # the refit guard: three gates
    gx = 820
    o += t(gx, 30, 'A nightly refit ships only through three gates', 'lbl-eyebrow')
    gates = [('At least 1,000 reviews to learn from', True), ('Better on held-out students: 0.513 vs 0.544', True), ('', False)]
    for k, (s, ok) in enumerate(gates):
        y = 110 + k * 120
        o += g(f'<rect x="{gx}" y="{y - 30}" width="14" height="70" rx="3" class="{"f-good" if ok else "f-bad"}"/>' + (t(gx + 40, y + 12, s, 'a-sm') if s else ''), M('rise', step=2, d=250 * k))
    html += box(gx + 40, 330, 820, 'Still forgets: ' + tex(r'R(1\,\text{day}) - R(30\,\text{days}) \ge 0.05') + '. These gave 0.023.', 'ab-texs bad', '', M('rise', step=2, d=500))
    o += g(t(gx, 462, 'Refused.', 'a-mid a-bad'), M('mark', step=2, d=900))
    html += box(gx, 486, 860, 'Students did better after longer gaps (0.741 right a day later, 0.800 after 31+ days), so the tuned weights switched forgetting off. The guard caught it.', 'ab-cap', '', M('rise', step=2, d=1000))
    html += texm(['#the refit maps recall to a first-try chance, scored by log loss on later-day reviews',
                  r'p = 0.25 + 0.70\,R',
                  '@25% of students held out by hash. Coordinate descent on 31 weights, steps 50%, 25%, 10%, pulled toward the standard weights.'], 40, 500, 740, 24)
    return stage(o, html)


put('Two strikes before a lapse, and a nightly refit that must pass three checks.', s_strikes(), title='Two strikes before a lapse, three gates before new weights.')


def s_guess():
    o, html = '', ''
    o += t(40, 30, 'A fast guess moves nothing', 'lbl-eyebrow')
    import random
    rnd = random.Random(5)
    x0, x1, y = 40, 760, 170
    sx = scale(0, 60, x0, x1)
    o += g(ln(x0, y, x1, y, 's-axis') + t(x1, y + 36, 'seconds to answer', 'a-xs', 'end') + ln(sx(6), y - 90, sx(6), y + 12, 's-dash-acc')
           , M('fade'))
    html += box(sx(6) + 10, y - 132, 640, tex(r'\text{limit} = \max(2\,\text{s},\ 0.15 \times \text{expected time})'), 'ab-texs acc', '', M('fade'))
    o += g(''.join(dot(sx(rnd.uniform(0.5, 5.5)), y - 20 - rnd.random() * 50, 5, 'f-bad') for _ in range(12))
           + ''.join(dot(sx(rnd.uniform(7, 58)), y - 20 - rnd.random() * 50, 5, 'f-mute') for _ in range(60)), M('rise'))
    # right rates
    for k, (lab, v, c) in enumerate([('Right when flagged too fast', 17.0, 'f-bad'), ('Right otherwise', 70.2, 'f-ink')]):
        yy = 270 + k * 64
        o += g(t(x0, yy + 26, lab, 'a-sm') + f'<rect x="{x0 + 320}" y="{yy + 6}" width="{v * 5}" height="30" rx="3" class="{c}"/>' + t(x0 + 334 + v * 5, yy + 30, f'{v}%', 'a-xs2 a-num'), M('grow', step=1, d=150 * k))
    html += box(x0, 420, 720, '<strong>2.6%</strong> of 5.85 million first tries were flagged. A guess is too fast and either wrong or easy to guess.', 'ab-cap', '', M('rise', step=1))
    # stuck
    sx0 = 900
    o += t(sx0, 30, 'Stuck is a flag, not a push', 'lbl-eyebrow')
    seq = ['n', 'n', 'y', 'n']
    for k, v in enumerate(seq):
        x = sx0 + 30 + k * 90
        o += g(dot(x, 130, 30, 'f-good' if v == 'y' else 'f-bad') + t(x, 140, '✓' if v == 'y' else '✕', 'a-lab a-ground', 'middle'), M('rise', step=2, d=80 * k))
    o += g(t(sx0 + 400, 124, 'at most 1 of the last 4 right', 'a-sm') + t(sx0 + 400, 156, 'mastery rose less than 0.05', 'a-sm'), M('rise', step=2))
    html += texm([r'\begin{aligned} \text{stuck} \iff\ & \text{answers this episode} \ge 5 \\ \wedge\ & \text{right first time in the last 4} \le 1 \\ \wedge\ & \text{mastery rise across those 4} < 0.05 \end{aligned}'], sx0, 200, 780, 21)
    html += words(['<strong>Next skill:</strong> due reviews first, then the first unproven skill whose prerequisites are proven or score at least 0.60.',
                   'Moving a stuck student on cost proofs in the simulator, so Plux only flags it.'], sx0, 400, 760, 'sm', M('rise', step=2))
    return stage(o, html)


put('Fast guesses and stuck streaks are caught by two simple rules.', s_guess(), title='Fast guesses and stuck streaks are caught by two rules.')


def s_warm():
    o, html = '', ''
    x0, x1, yb = 40, 900, 330
    sx = scale(-3, 3, x0, x1)
    def bump(m, sd, cls, h=1.0):
        pts = [(-3 + i * 0.04) for i in range(151)]
        return f'<path d="M' + ' L'.join(f'{sx(z):.1f} {yb - h * 120 * math.exp(-(z - m) ** 2 / (2 * sd ** 2)) * (0.6 / sd) ** 0.5:.1f}' for z in pts) + f'" class="{cls}"/>'
    o += g(ln(x0, yb, x1, yb, 's-axis') + t(x1, yb + 34, 'the student’s starting level on the new skill', 'a-xs', 'end'), M('fade'))
    srcs = [(0.9, 0.87, 'a grade of 85%'), (0.3, 1.0, 'a passed core course'), (-0.2, 1.2, 'a tested prerequisite')]
    for k, (m, sd, lab) in enumerate(srcs):
        o += g(bump(m, sd, 's-dash') + t(sx(m), yb - 168 - k * 26, lab, 'a-xs2', 'middle'), M('draw', d=150 * k))
    o += g(bump(0.45, 0.6, 's-acc', 1.25) + t(sx(0.45), yb - 264, 'combined: surer, never below the 0.35 floor', 'a-lab a-acc', 'middle'), M('draw', step=1))
    html += texm(['#each source gives a pull and a strength',
                  r'r = \theta - b_{\text{ref}}, \qquad \text{population } \mathcal{N}(0,1)',
                  r'\text{grade: } z = \operatorname{clip}\!\big((g - 0.70)/0.15,\ \pm 2.5\big), \quad m = 0.5\,z',
                  r'\text{core course: } \rho = 0.9 \times 0.5, \quad \text{prerequisite: } \rho = 0.6 \text{ down}, 0.2 \text{ up}',
                  '#combined',
                  r'P = 1 + \sum_i \Big(\frac{1}{v_i} - 1\Big)',
                  r'r_0 = \frac{1}{P} \sum_i \frac{m_i}{v_i}, \qquad v_0 = \max(1/P,\ 0.35)',
                  '#within the loop',
                  r'\theta_{\text{skill}}(\text{start}) = \theta_{\text{learner}}, \qquad v = 0.5',
                  r'\theta_{\text{learner}} \leftarrow \theta_{\text{learner}} + \max\!\big(0.1,\ 1/\sqrt{n+1}\big)\,(y - p)'], 940, 0, 756, 22)
    sx2 = scale(.425, .442, 60, 880)
    yy = 520
    o += g(ln(40, yy, 900, yy, 's-axis') + t(40, yy - 76, 'Log loss on real data', 'lbl-eyebrow')
           + f'<rect x="{sx2(.4285)}" y="{yy - 14}" width="{sx2(.4306) - sx2(.4285)}" height="28" rx="14" class="f-acc"/>' + t((sx2(.4285) + sx2(.4306)) / 2, yy - 28, 'start from the student: 0.4285 to 0.4306', 'a-xs2 a-acc', 'middle')
           + f'<rect x="{sx2(.438)}" y="{yy - 14}" width="{sx2(.439) - sx2(.438)}" height="28" rx="14" class="f-mute"/>' + t((sx2(.438) + sx2(.439)) / 2, yy - 28, 'cold start: 0.438 to 0.439', 'a-xs2', 'middle'), M('rise', step=2))
    html += box(40, 570, 860, 'Each source pulls with its own strength; surer sources pull harder. Nothing here can make a skill proven: only its own answers can.', 'ab-cap', '', M('rise', step=2))
    return stage(o, html)


put('A new skill starts from what the student already shows elsewhere.', s_warm(), title='A new skill starts from what the student already shows.')


def _broken_dotplot(rows, x0, y0, gap, segs, note_x=None, label_size='a-sm'):
    """Dot plot with an axis break: segs = [(lo, hi, xa, xb), …]."""
    def sx(v):
        for lo, hi, xa, xb in segs:
            if lo <= v <= hi: return xa + (v - lo) / (hi - lo) * (xb - xa)
        return segs[-1][3]
    o = ''
    for i, r in enumerate(rows):
        lab, v, kind = r[:3]
        note = r[3] if len(r) > 3 else ''
        y = y0 + i * gap
        us = kind == 'us'
        row = t(x0 - 24, y + 7, lab, ('a-lab a-acc' if us else label_size), 'end')
        for lo, hi, xa, xb in segs:
            row += ln(xa, y, xb, y, 's-guide')
        fc = {'us': 'f-acc', 'mute': 'f-mute', 'ref': 'f-ref', 'bad': 'f-bad', 'good': 'f-good'}.get(kind, 'f-ink')
        x = sx(v)
        row += dot(x, y, 10 if us else 7, fc) + t(x + 16, y + 7, f'{v:g}' if not isinstance(v, str) else v, 'a-xs2 a-num' + (' a-acc' if us else ''))
        if note: row += t(note_x, y + 7, note, 'a-xs')
        o += g(row, M('rise' if not us else 'mark', d=25 * i))
    yax = y0 + len(rows) * gap - gap / 2 + 4
    for lo, hi, xa, xb in segs:
        o += ln(xa, yax, xb, yax, 's-axis') + t(xa, yax + 30, f'{lo:g}', 'a-xs a-num', 'middle') + t(xb, yax + 30, f'{hi:g}', 'a-xs a-num', 'middle')
    if len(segs) > 1:
        xb = segs[0][3]; xa = segs[1][2]
        o += f'<path d="M{xb + 8} {yax + 10} l10 -20 M{xa - 18} {yax + 10} l10 -20" class="s-ink2"/>'
    return o


def s_predictors():
    rows = [('Fast-K Elo, from the student’s ability', .4285, 'ink', 'tied, but no uncertainty'), ('Grid IRT, from the student’s ability', .4287, 'ink', 'tied, slower'),
            ('Ability model, from the student (ships)', .4291, 'us', 'AUC 0.804'), ('LKT, refitted here', .4306, 'ink', 'close; the fallback'),
            ('Fast-K Elo, cold start (old opener)', .4382, 'mute', 'replaced'), ('PFA', .4387, 'mute', 'cold start'), ('Grid IRT, cold start', .4390, 'mute', 'cold start'),
            ('Ability model, cold start', .4394, 'mute', 'cold start'), ('LKT with another dataset’s weights', .4402, 'mute', 'replaced; worst calibrated'),
            ('LKT, then hand over to IRT', .4402, 'mute', 'fired on just 14 answers'), ('Question difficulty only', .4443, 'ref', 'reference'),
            ('BKT, fitted', .5279, 'bad', 'barely beats flat'), ('Flat pass rate', .5395, 'ref', 'reference')]
    o = t(40, 24, 'Log loss on 299,566 answers, lower is better', 'lbl-eyebrow')
    o += _broken_dotplot(rows, 560, 64, 48, [(.426, .446, 580, 1100), (.525, .545, 1180, 1320)], note_x=1400, label_size='a-sm')
    return stage(o)


put('Thirteen predictors on 1,261 real students: starting from the student’s own ability is what wins.', s_predictors(),
    title='Thirteen predictors on 1,261 students: start from the student.')


def s_oneline():
    rows = [('BKT', r'p = K(1-\text{slip}) + (1-K)\,\text{guess}, \qquad K \leftarrow \text{post} + (1-\text{post})\,\text{learn}', ''),
            ('PFA', r'p = \sigma\big(\beta_0 + \beta_b\, b + \beta_w \ln(1+\text{wins}) + \beta_f \ln(1+\text{fails})\big)', ''),
            ('LKT', r'\text{PFA} + \big(\text{trace} \leftarrow 0.7\,\text{trace} + 2y - 1\big)', 'plus the learner’s own wins, fails, trace'),
            ('Fast-K Elo', r'R \leftarrow R + \max\!\big(0.2,\ 1/\sqrt{n+1}\big)\,(y-p), \qquad p = c + (1-c)\,\sigma(R - b)', ''),
            ('Grid IRT', r'41 \text{ points on } [-4,\, 4]', 'multiply each by p or 1 − p, renormalise'),
            ('Laplace IRT', '', 'Gaussian belief, Newton update (the shipped ability model)'),
            ('Hand-over', r'\text{LKT until IRT variance} \le v \text{ and } \ge n \text{ clean answers, then IRT}', ''),
            ('Blend', r'p = w\,p_{\text{LKT}} + (1-w)\,p_{\text{grid}}', 'w chosen on development data'),
            ('Gated', r'\text{grid IRT if its variance} \le \tau, \text{ else LKT}', ''),
            ('Information gain', r'I = H\big(\mathbb{E}[p]\big) - \sum \text{mass}\cdot H(p)', 'ask what most narrows the belief')]
    o, html = '', ''
    for i, (name, mth, say) in enumerate(rows):
        y = 20 + i * 70
        us = name == 'Laplace IRT'
        o += g(t(300, y + 34, name, 'a-lab' + (' a-acc' if us else ''), 'end') + ln(40, y + 58, 1690, y + 58, 's-hair'), M('rise', d=30 * i))
        inner = (tex(mth) if mth else '') + (f'<span class="say">{say}</span>' if say else '')
        html += box(340, y + 8, 1350, inner, 'ab-texs row' + (' acc' if us else ''), '', M('rise', d=30 * i))
    return stage(o, html)


put('The predictors we compared, one line of maths each.', s_oneline())


def s_handover():
    o, html = '', ''
    rows = [('Hand over at variance 0.6', .4399, 'mute', '1.9% handed over'), ('Hand over at variance 0.7', .4395, 'mute', '9.0% handed over'),
            ('Hand over at variance 0.8', .4389, 'mute', '16.5% handed over'), ('Ability model from the first answer', .4291, 'us')]
    o += t(40, 24, 'Log loss on real students, lower is better', 'lbl-eyebrow')
    o += dotplot(rows, .427, .442, 480, 1000, 80, 56, fmt='{:.4f}', ticks=(.43, .435, .44), note_x=1030)
    # the leak that flipped the ranking: a slope chart
    lx = 140
    o += t(40, 380, 'A bug that flipped the ranking', 'lbl-eyebrow')
    sy = lambda v: 640 - (v - .42) / .025 * 220
    for (a, b, cls, lab) in [(.4224, .4402, 's-mute', 'old model'), (.4280, .4291, 's-acc', 'ability model')]:
        o += g(ln(lx + 160, sy(a), lx + 520, sy(b), cls) + dot(lx + 160, sy(a), 8, 'f-mute' if cls == 's-mute' else 'f-acc') + dot(lx + 520, sy(b), 8, 'f-mute' if cls == 's-mute' else 'f-acc')
               + t(lx + 146, sy(a) + 7, f'{a}', 'a-xs2 a-num', 'end') + t(lx + 536, sy(b) + 7, f'{b} {lab}', 'a-xs2 a-num' + (' a-acc' if cls == 's-acc' else '')), M('draw', step=1))
    o += g(t(lx + 160, 680, 'with the leak', 'a-xs', 'middle') + t(lx + 520, 680, 'fixed', 'a-xs', 'middle'), M('fade', step=1))
    html += box(40, 700, 900, 'On two-skill questions the second prediction could see the answer. A test now pins the fix.', 'ab-cap', '', M('rise', step=1))
    # simulated engines
    sx0 = 1060
    o += t(sx0, 380, 'Simulated, four engines, 384 cases', 'lbl-eyebrow')
    for k, (lab, v, c) in enumerate([('Ability model + FSRS', 75.42, 'f-acc'), ('Old engine + ladder', 73.87, 'f-mute'), ('LKT opening', 69.07, 'f-mute'), ('Unified loop', 68.69, 'f-mute')]):
        y = 420 + k * 56
        o += g(t(sx0, y + 24, lab, 'a-sm') + f'<rect x="{sx0 + 260}" y="{y + 4}" width="{(v - 60) * 18}" height="28" rx="3" class="{c}"/>' + t(sx0 + 272 + (v - 60) * 18, y + 26, f'{v}%', 'a-xs2 a-num'), M('grow', step=2, d=80 * k))
    html += box(sx0, 660, 620, 'Final accuracy, bars from 60%. Blends and gated pickers sat within noise of a fixed order.', 'ab-cap', '', M('rise', step=2))
    return stage(o, html)


put('Handing over from one model to another never beat the ability model from the start.', s_handover(), title='Switching models midway never beat one model from the start.')


def s_anchor():
    rows = [('Teacher rating, never re-estimated', .545, 'mute'), ('Anchor only tonight’s questions (old code)', .4747, 'bad'),
            ('Shifted starting values, old anchor', .4725, 'mute'), ('Anchor the whole bank (ships)', .4378, 'us'),
            ('No anchor', .4342, 'ink'), ('True difficulty, for reference', .4292, 'ref')]
    o = t(40, 24, 'Error on new questions, lower is better', 'lbl-eyebrow')
    o += dotplot(rows, .42, .55, 560, 1100, 84, 70, fmt='{:.4f}', ticks=(.42, .46, .50, .54))
    html = words(['<strong>No anchor scores a little better, but the scale can drift</strong> as the bank grows. Anchoring keeps it fixed. With tuned settings: 0.4239 anchored, 0.4190 not. The finished code re-ran at 0.4398.',
                  'The old code anchored only tonight’s questions, which erased what each question had learned.'], 1200, 70, 480, 'sm')
    tried = [('Shrunk pass rate', 'Brier 0.2024'), ('Joint 1PL fit, anchored', '0.2019'), ('3PL fit', '0.2085'), ('Feature prior for new questions', '0.1426 vs 0.1669'), ('Background re-fit, simulated', 'RMSE 0.839 → 0.281')]
    o += t(1200, 420, 'Also tried', 'lbl-eyebrow')
    for k, (a, b) in enumerate(tried):
        o += t(1200, 460 + k * 40, a, 'a-xs2') + t(1690, 460 + k * 40, b, 'a-xs2 a-num', 'end')
    return stage(o, html)


put('Six ways to learn question difficulty; anchoring the whole bank fixed a bug.', s_anchor(), title='Anchoring the whole question bank fixed how difficulty learns.')


def s_oldrule():
    o, html = '', ''
    html += texm(['#one Elo score: it moved fast early and slowed down later',
                  r'b = 0.5\,(\text{rating} - 5.5), \qquad K_n = \frac{2.0}{1 + 0.1\,n_{\text{eff}}}',
                  r'\theta \leftarrow \operatorname{clip}\!\big(\theta + K_n\, w\,(y - \sigma(\theta - b)),\ \pm 8\big)',
                  r'\text{forget: } \theta \leftarrow \theta \cdot 2^{-\text{days}/30}, \qquad \text{score} = \sigma(\theta)',
                  '#ready: score ≥ 0.75 and ≥ 3 real answers, plus the same 2 clean passes and fresh check'], 0, 0, 760, 23)
    # trade-off scatter (simulated)
    x0, x1, yb, yt = 820, 1500, 470, 80
    sx = scale(0, 8, x0, x1); sy = scale(89, 95, yb, yt)
    o += g(ln(x0, yb, x1, yb, 's-axis') + ln(x0, yb, x0, yt, 's-axis') + t(x1, yb + 36, 'wrong badges →', 'a-xs', 'end')
           + f'<text x="{x0 - 20}" y="{yt}" class="a-xs" text-anchor="end">masters caught</text>' + t(x0 - 14, sy(90) + 6, '90%', 'a-xs a-num', 'end') + t(x0 - 14, sy(94) + 6, '94%', 'a-xs a-num', 'end')
           + t(x0, yt - 40, 'Simulated: 300 learners × 3 runs, 30 days', 'lbl-eyebrow'), M('fade'))
    for (lab, wx, mc, q, c) in [('Old score rule', 1.9, 90.6, 7, 'f-mute'), ('Plux proof rule', 6.0, 93.2, 10, 'f-acc'), ('Plux, stricter bar', 3.9, 93.8, 13, 'f-ink')]:
        dx, an, dy = (0, 'middle', -46) if lab == 'Plux, stricter bar' else (20, 'start', 0)
        o += g(dot(sx(wx), sy(mc), 12, c) + t(sx(wx) + dx, sy(mc) - 6 + dy, lab, 'a-xs2' + (' a-acc' if c == 'f-acc' else ''), an) + t(sx(wx) + dx, sy(mc) + 20 + dy, f'{wx}% wrong · {mc}% caught · {q} questions', 'a-xs a-num', an), M('rise', step=1))
    # on real students
    o += t(40, 400, 'On 1,261 real students', 'lbl-eyebrow')
    for k, (lab, lo, hi, old, new, fmt) in enumerate([('Right on the next three new questions', .82, .92, .860, .899, '{:.3f}'),
                                                       ('Badges that didn’t hold up', 0, 10, 7.6, 3.3, '{:g}%')]):
        yy = 500 + k * 140
        s2 = scale(lo, hi, 60, 660)
        o += g(t(40, yy - 56, lab, 'a-sm') + ln(60, yy, 660, yy, 's-axis') + ln(s2(old), yy, s2(new), yy, 's-gap')
               + dot(s2(old), yy, 9, 'f-mute') + dot(s2(new), yy, 11, 'f-acc')
               + t(s2(old), yy + 34, 'old rule ' + fmt.format(old), 'a-xs2 a-num', 'middle') + t(s2(new), yy + 34, 'Plux ' + fmt.format(new), 'a-xs2 a-num a-acc', 'middle'), M('rise', step=2, d=120 * k))
    html += box(820, 580, 860, '<strong>One score can’t say how sure it is.</strong> Plux keeps a full belief, so a lucky streak doesn’t look like mastery.', 'ab-lim2', '', M('rise', step=2))
    return stage(o, html)


put('The old score rule: one Elo score that moved fast early and slowed down later.', s_oldrule(), title='The old score rule couldn’t say how sure it was.')


def s_seventeen():
    rows = [('Plux proof rule, every signal (ships)', .899, 'us', '3.3% · 34.1%'), ('Same, stricter bar', .895, 'ink', '3.0% · 22.3%'),
            ('Same, right/wrong and difficulty only', .892, 'ink', '4.0%'), ('Beta score on weighted credit', .883, 'mute', '5.5% · 23.6%'),
            ('LKT predicts at least 0.80', .879, 'mute', '4.2% · 6.7%'), ('Grid 1PL score', .870, 'mute', '6.3% · 38.3%'), ('Elo score, default bar', .869, 'mute', '6.9% · 39.1%'),
            ('Old score rule (bar 0.75)', .860, 'mute', '7.6% · 44.6%'), ('BKT, P(known) at least 0.95', .855, 'mute', '6.8% · 23.7%'), ('Elo on clean answers', .852, 'mute', '6.1% · 6.7%'),
            ('BKT score', .849, 'mute', '8.9% · 49.7%'), ('3 clean right, 3 different questions', .845, 'mute', '7.8% · 74.6%'), ('3 right in a row', .844, 'mute', '7.9% · 75.6%'),
            ('Elo score, bar 0.85', .836, 'mute', '8.5% · 6.3%'), ('SPRT on 1PL', .818, 'mute', '11.4% · 17.8%'), ('Bayes grid 1PL', .817, 'mute', '5.9% · 4.4%'),
            ('Finished the work', .711, 'bad', '7.1% · 87.9%')]
    o = t(40, 18, 'Share right on the next three new questions, after the badge', 'lbl-eyebrow') + t(1390, 18, 'Didn’t hold up · covered', 'lbl-eyebrow')
    o += dotplot(rows, .70, .91, 560, 1290, 52, 37, fmt='{:.3f}', ticks=(.70, .75, .80, .85, .90), note_x=1390)
    return stage(o, box(1390, 700, 320, 'DBE-KT22: one public databases course, 1,261 students. Their logs replayed, not our students.', 'ab-cap'))


put('Seventeen ways to decide “proven”, on 1,261 real students: ours holds up best.', s_seventeen(), title='Seventeen “proven” rules on real students’ logs: ours holds up best.')


def s_toy():
    rows = [('4 of last 5', 77.8, 162), ('Streak of 4', 73.3, 120), ('Elo', 77.0, 139), ('Guess-aware Elo', 64.8, 71), ('Parallel Elo', 65.9, 41),
            ('Conservative Elo', 50.0, 6), ('Two-state Bayes', 71.2, 80), ('Beta-binomial', 60.0, 15), ('Wilson bound', 50.0, 18), ('Bernoulli e-process', 100.0, 1)]
    o, html = '', ''
    x0, sc = 300, 7.6
    o += t(40, 24, 'False proofs: badges given to simulated non-masters', 'lbl-eyebrow')
    o += g(ln(x0 + 5 * sc, 50, x0 + 5 * sc, 50 + len(rows) * 58, 's-good') + t(x0 + 5 * sc + 8, 50 + len(rows) * 58 + 26, '5% safety bar', 'a-xs2 a-good'), M('draw', step=1))
    for i, (lab, f, n) in enumerate(rows):
        y = 60 + i * 58
        o += g(t(x0 - 20, y + 26, lab, 'a-sm', 'end') + f'<rect x="{x0}" y="{y + 6}" width="{f * sc}" height="30" rx="3" class="f-bad"/>' + t(x0 + f * sc + 12, y + 29, f'{f:g}% of {n} proof' + ('s' if n != 1 else ''), 'a-xs2 a-num'), M('grow', d=40 * i))
    html += words(['<strong>Gave no proofs at all:</strong> grid 3PL posterior, SPRT, mixture e-process, Hoeffding sequence, sequential GLR, uncertain-difficulty IRT, selective-risk threshold.',
                   '<strong>A second toy world:</strong> DINA with two skills 91.8% false of 147, Glicko-style 50% of 2, Urnings 89.1% of 110.',
                   'None met the 5% bar, so the real-data comparison decided the rule.'], 1260, 60, 430, 'sm', M('rise', step=1))
    return stage(o, html)


put('Simulated: twenty proof gates in a toy world, and none was safe enough to ship.', s_toy(), title='Simulated: twenty simple proof gates, none safe enough to ship.')


def s_closed():
    pts = [('2 clean of 2, different families', 97.8, 65.9), ('3 clean of 3, different families', 85.1, 55.0), ('Bayes grid 1PL', 38.2, 30.9),
           ('Bayes grid, guess floor', 26.1, 27.2), ('Bayes grid, stricter bar', 1.5, 7.1), ('Elo on clean answers', 31.3, 27.2), ('SPRT on 1PL', 20.8, 23.8), ('Second engine’s rule', 28.5, 9.5)]
    o, html = '', ''
    x0, x1, yb, yt = 140, 1100, 620, 70
    sx = scale(0, 100, x0, x1); sy = scale(0, 70, yb, yt)
    o += g(ln(x0, yb, x1, yb, 's-axis') + ln(x0, yb, x0, yt, 's-axis') + ''.join(t(sx(v), yb + 32, f'{v}%', 'a-xs a-num', 'middle') for v in (0, 25, 50, 75, 100))
           + ''.join(t(x0 - 14, sy(v) + 6, f'{v}%', 'a-xs a-num', 'end') for v in (0, 20, 40, 60)) + t(x1, yb + 66, 'students certified', 'a-xs', 'end')
           + t(x0, yt - 30, 'False proofs', 'lbl-eyebrow'), M('fade'))
    o += g(f'<rect x="{x0}" y="{sy(5)}" width="{x1 - x0}" height="{yb - sy(5)}" class="s-band" style="fill:var(--good)"/>' + t(x1 - 10, sy(5) - 12, 'target: under 5%', 'a-xs2 a-good', 'end'), M('fade', step=1))
    offs = {'Bayes grid, guess floor': (-14, -14), 'Elo on clean answers': (16, 30), 'SPRT on 1PL': (-16, 30), 'Bayes grid 1PL': (16, -14), 'Second engine’s rule': (16, 6), 'Bayes grid, stricter bar': (16, -14)}
    for lab, c, f in pts:
        dx, dy = offs.get(lab, (-16, -14) if c > 80 else (16, -14))
        o += g(dot(sx(c), sy(f), 9, 'f-bad') + t(sx(c) + dx, sy(f) + dy, lab, 'a-xs2', 'end' if dx < 0 else 'start'), M('rise'))
    html += words(['Simulated learners whose skill fades unless it’s durable. Mastery means a true success rate of at least 0.80.',
                   'No gate reached the 5% target at a useful coverage.',
                   'So the loop moved to a running score plus one fresh, unaided check.'], 1220, 80, 470, 'sm', M('rise', step=1))
    return stage(o, html)


put('Simulated: in a closed loop, every gate without a running score gave too many false proofs.', s_closed(), title='Simulated: gates without a running score gave false proofs.')


def s_sched():
    rows = [('FSRS-7 tuned here (refused by the guard)', .5250, 'mute'), ('FSRS-7 standard, every answer (ships)', .5508, 'us'),
            ('FSRS-6, all weights fitted, every answer', .5598, 'ink'), ('FSRS-6, 9 weights fitted (old nightly fit)', .5680, 'ink'),
            ('FSRS-7 standard, later days only', .5687, 'ink'), ('FSRS-6 standard, every answer', .5811, 'ink'), ('FSRS-6 standard', .5996, 'ink'),
            ('Fixed ladder 1, 3, 7, 14, 30, 60, 120 days', .6450, 'bad'), ('Flat guess, for reference', .5442, 'ref')]
    o = t(40, 24, 'Log loss on 12,345 later-day reviews, 1,261 students', 'lbl-eyebrow')
    o += dotplot(rows, .52, .65, 560, 1100, 80, 56, fmt='{:.4f}', ticks=(.52, .56, .60, .64))
    html = words(['<strong>FSRS-7 beats FSRS-6 by 0.031</strong> (0.026 to 0.036 across students). Shipped: AUC 0.586, calibration error 0.053.',
                  'These students barely forget, so a flat guess is hard to beat.',
                  '<strong>A second dataset:</strong> the memory model beats fixed steps again, Brier −0.0030 (−0.0059 to −0.0002), 631 repeat answers, 69 held-out learners.',
                  'Also tried: Leitner and SM-2 in a toy world (37.0%, 36.6%), half-life regression, time-logistic and multi-scale counts on homework logs.'], 1250, 60, 440, 'sm')
    return stage(o, html)


put('Review schedulers we tried: the fixed ladder came last on real data.', s_sched(), title='Review schedulers we tried: the fixed ladder came last.')


def s_stuck():
    pts = [('Two of three', 2.3, 18.0, '2 of the last 3 wrong'), ('No streak in 10', 6.9, 7.1, 'no 3 right in a row in 10 tries'),
           ('Wheel-spin', 8.9, 0.71, '≥ 10 tries, never 3 in a row'), ('Learned detector', 13.9, 0.50, 'logistic on accuracy, hints, best run')]
    o, html = '', ''
    x0, x1, yb, yt = 140, 1000, 600, 80
    sx = scale(0, 16, x0, x1)
    sy = lambda v: yb - (math.log10(v) - math.log10(0.3)) / (math.log10(30) - math.log10(0.3)) * (yb - yt)
    o += g(ln(x0, yb, x1, yb, 's-axis') + ln(x0, yb, x0, yt, 's-axis') + ''.join(t(sx(v), yb + 32, str(v), 'a-xs a-num', 'middle') for v in (0, 4, 8, 12, 16))
           + ''.join(t(x0 - 14, sy(v) + 6, f'{v:g}', 'a-xs a-num', 'end') for v in (0.5, 1, 5, 10, 20)) + t(x1, yb + 66, 'warning, in answers before falling behind →', 'a-xs', 'end')
           + t(x0, yt - 30, 'False alarms per 100', 'lbl-eyebrow'), M('fade'))
    for lab, lead, fa, rule in pts:
        o += g(dot(sx(lead), sy(fa), 11, 'f-ink') + t(sx(lead) + 18, sy(fa) - 4, lab, 'a-xs2') + t(sx(lead) + 18, sy(fa) + 22, rule, 'a-xs'), M('rise'))
    html += box(1080, 60, 600, '<div class="lbl-eyebrow" style="margin-bottom:16px">What ships instead</div>', '')
    html += texm([r'\begin{aligned} & \text{answers this episode} \ge 5 \\ \wedge\ & \text{right in the last 4} \le 1 \\ \wedge\ & \text{mastery rise} < 0.05 \end{aligned}'], 1080, 100, 600, 22, '', M('rise', step=1))
    html += words(['It reads the mastery belief, so a slow climb isn’t called stuck.', 'It only flags. The student isn’t moved on.', 'Simulated learners, three seeds.'], 1080, 300, 600, 'sm', M('rise', step=1))
    return stage(o, html)


put('Simulated: four ways to spot a stuck student, and the one we kept.', s_stuck(), title='Simulated: four ways to spot a stuck student, and what ships.')


def s_engines():
    o, html = '', ''
    html += box(0, 10, 800, '<div class="lbl-eyebrow">First engine</div>', '')
    html += texm(['#belief: mastered or not, Beta emissions, transit 0.15',
                  r'\text{mastered } \mathrm{Beta}(8.0,\, 1.8), \qquad \text{not } \mathrm{Beta}(2.2,\, 4.2)',
                  r'\text{evidence } \kappa = \operatorname{clip}(w/3,\ 0.25,\ 1.5)',
                  r'\text{ability: } \theta \leftarrow \theta + 0.4\,\big(y - \sigma(\theta + d)\big)',
                  '#proven: 3 checks, 2 different passes, latest not a miss, and',
                  r'\Pr(\text{mastered}) \ge 0.85',
                  '#reviews: fixed ladder; repair after a miss',
                  r'f(r) = \sigma\Big(\operatorname{logit} P + 2 \sum_k e^{-0.7\,d_k}\,(r_k - r_{0,k})\Big)'], 0, 44, 800, 22)
    html += box(860, 10, 800, '<div class="lbl-eyebrow">Second engine</div>', '')
    html += texm(['@Belief: 3PL IRT, Gaussian, widened by forgetting.', '@Reviews: FSRS-6.',
                  '#proven: 3 different passed items, last not a miss, and',
                  r'\text{cautious mastery} \ge 0.81',
                  '@Diagnostic: most Fisher information, 12 questions, 10 minutes.'], 860, 44, 800, 22)
    rows = [('Final accuracy', 63.39, 61.62, '%', 70), ('Mastery error', 0.131, 0.184, '', 0.2), ('False proofs', 50.57, 48.18, '%', 60), ('Study minutes', 1241, 893, '', 1400)]
    o += t(40, 540, 'Simulated, 384 cases', 'lbl-eyebrow') + dot(380, 534, 8, 'f-ink') + t(396, 541, 'second', 'a-xs') + dot(500, 534, 8, 'f-mute') + t(516, 541, 'first', 'a-xs')
    for k, (lab, a, b, u, mx) in enumerate(rows):
        x = 40 + k * 420
        sc = 105 / mx
        fa = f'{a:,}{u}' if isinstance(a, int) else f'{a}{u}'
        fb = f'{b:,}{u}' if isinstance(b, int) else f'{b}{u}'
        o += g(t(x, 578, lab, 'a-sm') + f'<rect x="{x}" y="{725 - a * sc}" width="70" height="{a * sc}" rx="3" class="f-ink"/>' + f'<rect x="{x + 90}" y="{725 - b * sc}" width="70" height="{b * sc}" rx="3" class="f-mute"/>'
               + t(x + 35, 715 - a * sc, fa, 'a-xs2 a-num', 'middle') + t(x + 125, 715 - b * sc, fb, 'a-xs2 a-num', 'middle'), M('grow-y', step=1, d=80 * k))
    return stage(o, html)


put('Our first two engines, in maths, and how they compared in simulation.', s_engines(), title='Our first two engines, and how they compared in simulation.')


def s_learners():
    html = texm(['#dual trace: conceptual and activation strength',
                 r'P(\text{right}) = \sigma\big(5.5\,(0.76\,\text{conc} + 0.24\,\text{act} + \text{hint and retry boosts} - \text{demand})\big)',
                 r'\text{demand} = 0.08 + 0.82\,\frac{\text{rating} - 1}{9}, \qquad \text{decay} = \exp\!\big(-(\Delta t/\tau)^{\nu}\big), \text{ down to a floor}',
                 '#toy worlds: continuous, competency, memoriser, no-learning',
                 r'\text{memory} = (1 + \text{rate}\cdot\text{gap})^{-0.7}, \qquad \text{gain} = 0.14\,(1 - s)\,(0.35 + 0.65\,\text{prereq})'], 0, 0, 1100, 22)
    html += words(['<strong>They answer questions real logs can’t:</strong> what if we had picked a different question?',
                   'Every number they produce is labelled simulated.',
                   '<strong>They can’t show learning or mastery.</strong> Only real students with an independent test can.'], 1000, 40, 680, '', M('rise', step=1))
    o = ''
    yb, top = 690, 470
    # 1 demand by rating
    o += t(40, 440, 'Demand rises with the teacher rating', 'lbl-eyebrow')
    hs = 220
    bars = ''
    for r in range(1, 11):
        d = 0.08 + 0.82 * (r - 1) / 9
        x = 40 + (r - 1) * 46
        bars += f'<rect x="{x}" y="{yb - d * hs:.1f}" width="32" height="{d * hs:.1f}" rx="3" class="{"f-acc" if r in (1, 10) else "f-mute"}"/>' + t(x + 16, yb + 30, str(r), 'a-xs a-num', 'middle')
    bars += t(56, yb - 0.08 * hs - 12, '0.08', 'a-xs2 a-num a-acc', 'middle') + t(40 + 9 * 46 + 16, yb - 0.90 * hs - 12, '0.90', 'a-xs2 a-num a-acc', 'middle')
    o += g(ln(40, yb, 500, yb, 's-axis') + bars, M('grow-y', step=2))
    # 2 decay to a floor (shape only)
    x0, x1 = 620, 1080
    o += t(x0, 440, 'Memory fades to a floor', 'lbl-eyebrow')
    fl = 0.3
    sx = scale(0, 10, x0, x1); sy = lambda v: yb - v * (yb - top - 20)
    curve = ' L'.join(f'{sx(z):.1f} {sy(max(fl, math.exp(-(z / 2.5) ** 0.8))):.1f}' for z in [i / 10 for i in range(101)])
    o += g(ln(x0, yb, x1, yb, 's-axis') + ln(x0, yb, x0, top, 's-axis') + ln(x0, sy(fl), x1, sy(fl), 's-dash') + t(x1, sy(fl) - 12, 'floor', 'a-xs', 'end')
           + f'<path d="M{curve}" class="s-acc"/>' + t(x1, yb + 32, 'time since the skill was used', 'a-xs', 'end') + t(x0 + 14, top + 6, 'activation', 'a-xs'), M('draw', step=2, d=150))
    # 3 gain shrinks as skill grows
    x0, x1 = 1200, 1660
    o += t(x0, 440, 'Each practice gains less', 'lbl-eyebrow')
    sx = scale(0, 1, x0, x1); sy = lambda v: yb - v / 0.15 * (yb - top - 20)
    o += g(ln(x0, yb, x1, yb, 's-axis') + ln(x0, yb, x0, top, 's-axis')
           + ln(sx(0), sy(0.14), sx(1), sy(0), 's-acc') + ln(sx(0), sy(0.049), sx(1), sy(0), 's-ink2')
           + dot(sx(0), sy(0.14), 8, 'f-acc') + dot(sx(0), sy(0.049), 7, 'f-ink')
           + t(sx(0) + 18, sy(0.14) - 12, 'prerequisites known: 0.14', 'a-xs2 a-num a-acc') + t(sx(0) + 18, sy(0.049) - 14, 'not known: 0.049', 'a-xs2 a-num')
           + t(x1, yb + 32, 'current skill, 0 to 1', 'a-xs', 'end'), M('draw', step=2, d=300))
    return stage(o, html)


put('Simulated learners we test against, and what they can’t prove.', s_learners())
