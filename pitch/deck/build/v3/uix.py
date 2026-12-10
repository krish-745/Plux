"""v3 Lane E (uix): real product elements instead of screenshot crops. Each element was rendered alone from the running
prototype (Playwright, 2x, transparent) into assets/ui/. Slides place the element on the desk as the hero object and pin
at most four short callouts to it with leader lines. Colours only from the v3 tokens (assets/v3/uix.css).

Motion (assets/v3/motion.js):
  7   arrive: the Today hero is set down · → pins 1–2 land · → pins 3–4 land
  9   arrive: the matched rows are set down · → the flagged rows are set down beside them · → the confirm line
  14  arrive: the ring is set down · → the three goals' rooms arrive as a wave · → the caption lands"""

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
    (390, 26, 1010, 40, 'The rest of the week waits in the fan', 'Every card is a step Plux already planned.', 1, 'r'),
    (560, 300, 1010, 232, 'One step, not a to-do list', 'Tonight’s check on one skill.', 1, 'r'),
    (532, 418, 1010, 424, 'Sized to the evening', 'Pick 5, 10 or 30 minutes; the step fits.', 2, 'r'),
    (345, 506, 1010, 596, 'Read from the student’s own week', '“Tonight at 7 pm”, from their timetable.', 2, 'r'),
])

# 9 · Transcript: the real review (TranscriptReview), shown as its two kinds of row at about 1x. Capture 632x932 CSS:
# rows 1–2 (matched) are y 0–372, rows 3–4 (flagged) are y 364–932. Each group is the same PNG, windowed.
def part(y0, y1, s, step):
    h = (y1 - y0) * s
    return (f'<div class="ux-part" style="width:{632 * s:.0f}px;height:{h:.0f}px"{M("place", step)}>'
            f'<img src="assets/ui/transcript_review@2x.png" alt="" style="width:{632 * s:.0f}px;top:{-y0 * s:.0f}px"></div>')
TRANS = (f'<div class="ux-st ux-tr">'
         f'<div class="ux-grp"><div class="ux-gh"{M("rise")}><b>Read and matched</b><span>Code, semester, credits and grade, off the page</span></div>{part(0, 372, 0.98, None)}</div>'
         f'<div class="ux-grp"><div class="ux-gh"{M("rise", 1)}><b>Not sure? Plux asks</b><span>A guessed match or an unknown course waits for the student</span></div>{part(384, 932, 0.98, 1)}</div>'
         f'<div class="ux-foot"{M("rise", 2)}><b>Nothing is saved until the student confirms.</b> The file itself is never kept.</div></div>')

# 14 · Arena: the ring, then the real rooms Arena picks for three students with three different goals.
GOALS = [('arena_rooms_founder@2x.png', 'Product or founder', 'pitches, customer interviews', 393),
         ('arena_rooms_software@2x.png', 'Software engineer', 'mocks, technical rounds', 447),
         ('arena_rooms_quant@2x.png', 'Quant', 'probability, market-making', 491)]
cols = ''.join(f'<figure class="ux-goal"><figcaption><b>{g}</b><span>{why}</span></figcaption>'
               f'<img src="assets/ui/{f}" alt="Arena rooms for a {g.lower()} goal" style="height:{h * 0.95:.0f}px"></figure>'
               for f, g, why, h in GOALS)
ARENA = (f'<div class="ux-st"><img class="ux-el" src="assets/ui/arena_ring@2x.png" alt="" style="left:-10px;top:150px;width:500px"{M("place")}>'
         f'<div class="ux-goals" data-step="1" data-cascade="place">{cols}</div>'
         f'<div class="ux-cap"{M("rise", 2)}>Same ring, different rooms: each one is picked from the student’s goal.</div></div>')

BODIES = {T_TODAY: TODAY, T_TRANS: TRANS, T_ARENA: ARENA}
CLS = {T_TODAY: 'uix', T_TRANS: 'uix', T_ARENA: 'uix'}
