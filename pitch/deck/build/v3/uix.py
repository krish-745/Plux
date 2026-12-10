"""v3 Lane E (uix): real product elements instead of screenshot crops. Each element was rendered alone from the running
prototype (Playwright, 2x, transparent) into assets/ui/. Slides place the element on the desk as the hero object and pin
at most four short callouts to it with leader lines. Colours only from the v3 tokens (assets/v3/uix.css).

Motion (assets/v3/motion.js):
  7   arrive: the Today hero is set down · → pins 1–2 land · → pins 3–4 land
  9   arrive: the grade sheet is set down · → a matched row lifts into its review card · → an unsure row lifts into the ask card, then the confirm line
  14  arrive: the ring is set down · → one goal's rooms arrive · → the other goals' rooms are named"""

W, H = 1696, 750
T_TODAY = 'Today shows one next step that fits tonight’s free time.'
T_TRANS = 'Plux reads the real transcript, and the student confirms it.'
T_ARENA = 'Arena tests the goal itself: mocks, interviews and pitches.'


def M(kind=None, step=None, d=None):
    a = ''
    if step is not None: a += f' data-step="{step}"'
    if kind: a += f' data-m="{kind}"'
    if d is not None: a += f' data-d="{d}"'
    return a


def pinned(src, css_w, x, y, w, pins, step_of=None, extra=''):
    """src: element PNG (2x). css_w: the element's width in CSS px at capture (PNG width / 2).
    (x, y, w): where it sits on the 1696x750 stage. pins: [(ax, ay, lx, ly, text, sub, step, side)] with the anchor in
    capture CSS px relative to the PNG's top-left and the label's left/top in stage px. side 'l' = label on the left."""
    s = w / css_w
    lines, labels = [], []
    for ax, ay, lx, ly, text, sub, step, side in pins:
        px, py = x + ax * s, y + ay * s
        ex = lx - 14 if side != 'l' else lx + 14
        ey = ly + 21
        mid = (px + ex) / 2
        lines.append(f'<g{M("draw", step)}><path class="ux-lead" d="M{px:.0f} {py:.0f} C {mid:.0f} {py:.0f}, {mid:.0f} {ey:.0f}, {ex:.0f} {ey:.0f}"/>'
                     f'<circle class="ux-knot" cx="{px:.0f}" cy="{py:.0f}" r="7"/></g>')
        al = 'right' if side == 'l' else 'left'
        pos = f'right:{W - lx}px' if side == 'l' else f'left:{lx}px'
        labels.append(f'<div class="ux-lab {side}" style="{pos};top:{ly}px;text-align:{al}"{M("rise", step, 120)}>'
                      f'<div class="ux-w">{text}</div>' + (f'<div class="ux-e">{sub}</div>' if sub else '') + '</div>')
    return (f'<div class="ux-st"><img class="ux-el" src="assets/ui/{src}" alt="" style="left:{x}px;top:{y}px;width:{w}px"{M("place")}>'
            f'<svg class="ux-svg" viewBox="0 0 {W} {H}">{"".join(lines)}</svg>{"".join(labels)}{extra}</div>')


# 7 · Today: the real hero (fan of the week's steps, the mascot, tonight's one step, the time chips, the evening it fits).
# Capture is 692x524 CSS; anchors measured from the live DOM (origin = hero box − 24 px pad).
TODAY = pinned('today_hero@2x.png', 692, 40, 40, 880, [
    (596, 112, 1010, 40, 'The rest of the week waits in the fan', 'Every card is a step Plux already planned.', 1, 'r'),
    (560, 300, 1010, 232, 'One step, not a to-do list', 'Tonight’s check on one skill.', 1, 'r'),
    (532, 418, 1010, 424, 'Ten free minutes, a six-minute step', 'Pick 5, 10 or 30. The step always fits inside.', 2, 'r'),
    (456, 474, 1010, 596, 'Read from the student’s own week', '“Tonight at 7 pm”, from their timetable.', 2, 'r'),
])

# 9 · Transcript: a synthetic grade sheet (HTML, no institute, name and roll no. redacted) on the left; two of its rows
# lift into the real review (TranscriptReview capture, 632x932 CSS) on the right at 1.36x. Card bands in the capture
# (CSS y): Data Structures 16–194, Operating Systems 388–648; cards span x 16–616.
import math
SH_X, SH_Y, SH_W, SH_ROT = 20, 70, 580, -1.5
SH_ROWS = [('CS201', 'Data Structures', 4, 'AB', 'hl'), ('MA202', 'Probability and Statistics', 4, 'BB', ''),
           ('CS210', 'Operating Systems', 4, 'AB', 'hl'), ('HS9X', 'Film Appreciation', 2, 'AB', ''),
           ('EE204', 'Digital Systems', 4, 'BC', '')]
SH_H = 32 + 44 + 44 + 18 + 40 + 52 * len(SH_ROWS) + 32
def sheet_pt(x, y):
    cx, cy, t = SH_X + SH_W / 2, SH_Y + SH_H / 2, math.radians(SH_ROT)
    dx, dy = x - cx, y - cy
    return cx + dx * math.cos(t) - dy * math.sin(t), cy + dx * math.sin(t) + dy * math.cos(t)
def row_end(i):
    return sheet_pt(SH_X + SH_W - 10, SH_Y + 32 + 44 + 44 + 18 + 40 + 52 * i + 26)
TS, CX = 1.36, 1696 - 600 * 1.36
def card(y0, y1, top, step):
    return (f'<div class="ux-part" style="left:{CX:.0f}px;top:{top}px;width:{600 * TS:.0f}px;height:{(y1 - y0) * TS:.0f}px"{M("place", step)}>'
            f'<img src="assets/ui/transcript_review@2x.png" alt="" style="width:{632 * TS:.0f}px;left:{-16 * TS:.0f}px;top:{-y0 * TS:.0f}px"></div>')
def lead(i, ty, step):
    (x, y), ex = row_end(i), CX - 14
    m = (x + ex) / 2
    return (f'<g{M("draw", step)}><path class="ux-lead" d="M{x:.0f} {y:.0f} C {m:.0f} {y:.0f}, {m:.0f} {ty:.0f}, {ex:.0f} {ty:.0f}"/>'
            f'<circle class="ux-knot" cx="{x:.0f}" cy="{y:.0f}" r="7"/></g>')
rows = ''.join(f'<tr class="{c}"><td>{k}</td><td>{n}</td><td>{cr}</td><td>{g}</td></tr>' for k, n, cr, g, c in SH_ROWS)
SHEET = (f'<div class="ux-sheet" style="left:{SH_X}px;top:{SH_Y}px;width:{SH_W}px;height:{SH_H}px;transform:rotate({SH_ROT}deg)"{M("place")}>'
         f'<div class="ux-sh-top"><b>Grade sheet</b><span>Semester 3</span></div>'
         f'<div class="ux-sh-id"><i>Name</i><s style="width:170px"></s><i>Roll no.</i><s style="width:110px"></s></div>'
         f'<table><tr><th>Code</th><th>Course</th><th>Cr</th><th>Grade</th></tr>{rows}</table></div>')
D1, D2 = 50, 50 + 178 * TS + 26 + 50
TRANS = (f'<div class="ux-st ux-tr">{SHEET}'
         f'<svg class="ux-svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">{lead(0, D1 + 89 * TS, 1)}{lead(2, D2 + 130 * TS, 2)}</svg>'
         f'<div class="ux-gh" style="left:{CX:.0f}px;top:0"{M("rise", 1)}><b>Read and matched</b><span>code, credits and grade, off the page</span></div>'
         f'{card(16, 194, D1, 1)}'
         f'<div class="ux-gh" style="left:{CX:.0f}px;top:{D2 - 50:.0f}px"{M("rise", 2)}><b>Not sure? Plux asks</b><span>the student checks the match</span></div>'
         f'{card(388, 648, round(D2), 2)}'
         f'<div class="ux-foot"{M("rise", 2, 400)}><b>Nothing is saved until the student confirms.</b> The file itself is never kept.</div></div>')

# 14 · Arena: the ring as the hero, with one student's real rooms (software-engineer goal, N01) at a readable size.
# Ring capture 729x396 CSS (smallest text 14px) at 1.29x; roster 484x319 CSS (smallest 12.5px) at 1.45x.
ARENA = (f'<div class="ux-st ux-ar">'
         f'<img class="ux-el" src="assets/ui/arena_ring@2x.png" alt="The Arena ring" style="left:-12px;top:120px;width:940px"{M("place")}>'
         f'<div class="ux-gh" style="left:994px;top:20px"{M("rise", 1)}><b>Rooms for a software-engineer goal</b><span>picked for one student, from their plan</span></div>'
         f'<img class="ux-el" src="assets/ui/arena_rooms_software@2x.png" alt="Arena rooms for a software-engineer goal" style="left:982px;top:96px;width:702px"{M("place", 1)}>'
         f'<div class="ux-others"{M("rise", 2)}><span>Other goals, other rooms</span><i>Founder: pitches, customer interviews</i><i>Quant: probability tests, market-making</i></div></div>')

BODIES = {T_TODAY: TODAY, T_TRANS: TRANS, T_ARENA: ARENA}
CLS = {T_TODAY: 'uix', T_TRANS: 'uix', T_ARENA: 'uix'}
