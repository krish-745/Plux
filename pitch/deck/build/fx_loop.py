"""Four speeds, one plan: the engine rings (labels on the rings, direction arrows, dotted semester ring)
with one callout per ring, and short arrows where an inner loop feeds the next ring out.
Exposes LOOP_BODY (HTML for the slide body, about 1696×760). Styles in assets/fx_loop.css."""
import math
from pathlib import Path

W, H = 1696, 760
CX, CY = 848, 382
MASCOT = (Path(__file__).resolve().parent.parent / 'assets/brand/mascot.svg').read_text()

# key, label, radius, colour class, timescale, number, caption, leader angle (deg, SVG y-down), callout (x, y, side)
RINGS = [
    ('answer', 'Every answer', 112, 'r-amber', 'seconds', '70%', 'the chance of success the next question aims for', 32, (1242, 448, 'r')),
    ('proof', 'Every proof', 182, 'r-pis', 'days', '3.3%', 'of badges didn’t hold up on new questions', 212, (34, 140, 'l')),
    ('week', 'Every week', 252, 'r-paper', 'the calendar', '29 → 21', 'sessions a week when free hours halved', -32, (1242, 118, 'r')),
    ('sem', 'Every semester', 322, 'r-faint', 'the courses', '169/169', 'plans keep every institute rule', 148, (34, 470, 'l')),
]
# what each loop hands to the next ring out (drawn at the bottom, between rings)
FEEDS = ['updates', 'reshapes', 'feeds']
CALL_W, CALL_H = 420, 188


def _pt(r, deg):
    a = math.radians(deg)
    return CX + r * math.cos(a), CY + r * math.sin(a)


def _build():
    s = [f'<svg class="loop-svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
         '<defs><marker id="lp-tip" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
         '<path d="M1 1 L8 5 L1 9" class="lp-tip"/></marker></defs>']
    # rings, outermost first
    for k, lab, r, cls, *_ in reversed(RINGS):
        s.append(f'<circle class="ring {cls}" cx="{CX}" cy="{CY}" r="{r}"/>')
        # direction: a chevron on the right of each ring, pointing down (clockwise)
        x = CX + r
        s.append(f'<path class="chev {cls}" d="M{x - 12} {CY - 4} L{x} {CY + 10} L{x + 12} {CY - 4}"/>')
    # feeds: short arrows at the bottom, from each ring to the next one out
    for i, verb in enumerate(FEEDS):
        r0, r1 = RINGS[i][2], RINGS[i + 1][2]
        y0, y1 = CY + r0 + 10, CY + r1 - 12
        cls = RINGS[i][3]
        s.append(f'<line class="feed {cls}" x1="{CX}" y1="{y0}" x2="{CX}" y2="{y1}" marker-end="url(#lp-tip)"/>')
        s.append(f'<text class="feed-t {cls}" x="{CX + 14}" y="{y0 + 24}">{verb}</text>')
    # leaders to callouts
    for k, lab, r, cls, ts, num, cap, ang, (x, y, side) in RINGS:
        px, py = _pt(r, ang)
        ex = x if side == 'r' else x + CALL_W
        ey = y + CALL_H / 2
        s.append(f'<path class="leader {cls}" d="M{px:.0f} {py:.0f} L{ex} {ey}"/>')
        s.append(f'<circle class="knot {cls}" cx="{px:.0f}" cy="{py:.0f}" r="8"/>')
    # pills on top of each ring (drawn last so they sit over the ring lines)
    for k, lab, r, cls, *_ in RINGS:
        w = 34 + len(lab) * 13.2
        s.append(f'<rect class="pill {cls}" x="{CX - w / 2:.0f}" y="{CY - r - 21}" width="{w:.0f}" height="42" rx="21"/>'
                 f'<text class="pill-t {cls}" x="{CX}" y="{CY - r + 8}" text-anchor="middle">{lab}</text>')
    s.append('</svg>')
    calls = ''
    for k, lab, r, cls, ts, num, cap, ang, (x, y, side) in RINGS:
        calls += (f'<div class="lp-call {cls}" style="left:{x}px;top:{y}px">'
                  f'<div class="lp-k"><i></i>{lab}<span>{ts}</span></div>'
                  f'<div class="lp-n">{num}</div><div class="lp-c">{cap}</div></div>')
    core = f'<div class="lp-core" style="left:{CX}px;top:{CY}px"><img src="assets/brand/mascot.svg" alt=""></div>'
    return f'<div class="loop4">{"".join(s)}{core}{calls}</div>'


LOOP_BODY = _build()
