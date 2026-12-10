"""v3 Lane C (engc): engineering and the agentic architecture, redrawn from the tech lead's figure library
(engineering-flow, plan-field, evidence-field) and architecture sheets (turn-flow, model door, tools, adaptability).
Sample round: 15 (first ideas dropped), 16 (planner), 18 (one agent turn), and a new slide after 18 (the whole
system: one door to the model, one database). Each body is one 1696 x 750 stage on the desk; colours come only from
the v3 tokens via assets/v3/engc.css. Motion: data-step / data-m attributes read by assets/v3/motion.js; the final
frame of every build is the static design."""
import samples as SMP

W, H = 1696, 750
T15 = 'We dropped our own first ideas after testing them on real data.'
T16 = 'Plux plans within every rule, then splits the free time.'
T18 = 'The agent proposes, code checks, and the student decides.'
T_SYS = 'One door to the model, one database, and code everywhere else.'

FB = 'style="transform-box:fill-box;transform-origin:center"'          # scale/place from the object's own centre
FB_L = 'style="transform-box:fill-box;transform-origin:0 50%"'         # grow from the left edge


def ic(name, x, y, size, cls=''):
    return SMP.icon(name, size, 2.2, cls).replace('<svg ', f'<svg x="{x}" y="{y}" ', 1)


def stage(svg, cls=''):
    return (f'<div class="ec-st {cls}"><svg class="ec-svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet">'
            '<defs><marker id="ec-tip" viewBox="0 0 12 12" refX="7" refY="6" markerWidth="14" markerHeight="14" '
            'markerUnits="userSpaceOnUse" orient="auto"><path d="M1 1.5 L9 6 L1 10.5 Z" class="ec-tip"/></marker>'
            '<marker id="ec-tip-a" viewBox="0 0 12 12" refX="7" refY="6" markerWidth="16" markerHeight="16" '
            'markerUnits="userSpaceOnUse" orient="auto"><path d="M1 1.5 L9 6 L1 10.5 Z" class="ec-tip-a"/></marker></defs>'
            f'{svg}</svg></div>')


def txt(x, y, s, cls='', anchor='start', attrs=''):
    return f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}" {attrs}>{s}</text>'


def g(inner, step=None, m=None, d=None, extra=''):
    a = ''.join(f' data-{k}="{v}"' for k, v in (('step', step), ('m', m), ('d', d)) if v is not None)
    return f'<g{a} {extra}>{"".join(inner) if isinstance(inner, list) else inner}</g>'


# ── 18 · One turn, three lanes. The title's three verbs are the three lanes; the turn is one thread.
# Beats: (arrive) the lanes and the student's message · (1) code first, two tool calls, the model's dashed proposal ·
# (2) the thread drops into code, three checks tick · (3) amber: the proposal reaches the student, Approve is ringed.
def turn():
    MY, CY, SY = 128, 378, 628          # lane centre lines: model, code, student
    base, b1, b1b, b2, b2b, b3, b3b = [], [], [], [], [], [], []
    for y in (252, 502):
        base.append(f'<line class="ec-hair" x1="0" y1="{y}" x2="{W}" y2="{y}"/>')
    for top, icn, who, verb in ((0, 'spark', 'Model', 'proposes'), (252, 'code', 'Code', 'checks'), (502, 'user', 'Student', 'decides')):
        base.append(ic(icn, 0, top + 22, 30, 'ec-ic'))
        base.append(f'<text x="44" y="{top + 47}" class="ec-lane">{who} <tspan class="ec-verb">{verb}</tspan></text>')
    msg = [f'<path class="ec-bubble" d="M0 {SY - 36} a26 26 0 0 1 26 -26 h238 a26 26 0 0 1 26 26 v48 a26 26 0 0 1 -26 26 h-238 a26 26 0 0 1 -26 -26z"/>',
           txt(24, SY - 7, 'Plan my week around', 'ec-msg'), txt(24, SY + 25, '5 hours instead.', 'ec-msg')]

    # beat 1: code first (guard, lane, context), then two tool calls the model asks for and code runs
    th = (f'M290 {SY} C 314 {SY}, 306 {CY}, 330 {CY} L 520 {CY} C 556 {CY}, 548 {MY}, 584 {MY} '
          f'C 606 {MY}, 602 {CY}, 624 {CY} C 646 {CY}, 642 {MY}, 664 {MY} '
          f'C 686 {MY}, 682 {CY}, 704 {CY} C 726 {CY}, 722 {MY}, 744 {MY} L 770 {MY}')
    b1.append(f'<path class="ec-thread" d="{th}"/>')
    for x, lab in ((356, 'guard'), (420, 'lane'), (488, 'context')):
        b1.append(f'<circle class="ec-code" cx="{x}" cy="{CY}" r="8"/>')
        b1.append(txt(x, CY + 40, lab, 'ec-l3', 'middle'))
    b1.append(txt(422, CY + 72, 'before any model call', 'ec-l3 ec-dim', 'middle'))
    for x in (624, 704):
        b1.append(f'<circle class="ec-code" cx="{x}" cy="{CY}" r="8"/>')
    b1.append(txt(664, CY + 40, 'runs 2 tools', 'ec-l3', 'middle'))
    b1.append(txt(664, MY - 38, '≤ 4 calls · 20 s', 'ec-l3', 'middle'))
    # the model's proposal: a draft, dashed (not saved, not true yet)
    b1b += [f'<rect class="ec-draft" x="770" y="{MY - 74}" width="316" height="148" rx="18"/>',
            txt(796, MY - 30, 'plan for 5 hours a week', 'ec-card-t ec-sm'),
            txt(796, MY + 4, 'this week 419 → 300 min', 'ec-l3'),
            txt(796, MY + 50, 'never writes the plan', 'ec-l3 ec-dim'),
            ic('lock', 1046, MY + 32, 22, 'ec-ic3')]

    # beat 2: code checks the proposal: three checks, each a tick
    b2.append(f'<path class="ec-thread" d="M1086 {MY} C 1124 {MY}, 1112 {CY}, 1150 {CY} L 1330 {CY}"/>')
    ticks = []
    for x, lab in ((1186, 'dry run'), (1252, 'rules'), (1316, 'claims')):
        ticks.append(g([f'<circle class="ec-ok" cx="{x}" cy="{CY}" r="15"/>',
                        f'<path class="ec-tick" d="M{x - 7} {CY} l5 5 l9 -10"/>',
                        txt(x, CY - 32, lab, 'ec-l3', 'middle')], m='mark', extra=FB))
    b2b += [g(ticks, step=2, extra='data-cascade="mark" data-d="520"'),
           g([txt(1316, CY + 50, '141 of 145 planted false claims caught', 'ec-l3', 'end'),
              txt(1316, CY + 80, 'on a copy, before anything is saved', 'ec-l3 ec-dim', 'end')], step=2, m='fade', d='900')]

    # beat 3: the student decides. The proposal arrives as the product's own card; Approve is ringed after a pause
    b3.append(f'<path class="ec-thread ec-mine" d="M1330 {CY} C 1366 {CY}, 1346 {SY}, 1374 {SY}" marker-end="url(#ec-tip-a)"/>')
    cx0 = 1386
    card = [f'<rect class="ec-card" x="{cx0}" y="{SY - 86}" width="{W - cx0}" height="172" rx="22"/>',
            txt(cx0 + 28, SY - 40, 'plan for 5 hours a week', 'ec-card-t ec-sm'),
            txt(cx0 + 28, SY - 8, '11 changes to this week', 'ec-l3'),
            f'<rect class="ec-approve" x="{cx0 + 28}" y="{SY + 18}" width="126" height="46" rx="23"/>',
            txt(cx0 + 91, SY + 48, 'Approve', 'ec-approve-t', 'middle'),
            f'<rect class="ec-notnow" x="{cx0 + 168}" y="{SY + 18}" width="112" height="46" rx="23"/>',
            txt(cx0 + 224, SY + 48, 'Not now', 'ec-l2b', 'middle')]
    b3b.append(g(card, step=3, m='place', d='420', extra=FB))
    b3b.append(g(f'<rect class="ec-ring" x="{cx0 + 21}" y="{SY + 11}" width="140" height="60" rx="30"/>', step=3, m='mark', d='1300', extra=FB))
    b3b.append(g([ic('undo', cx0 + 2, SY + 103, 22, 'ec-ic3'), txt(cx0 + 32, SY + 121, 'One tap undoes it.', 'ec-l3')], step=3, m='fade', d='1700'))
    b3b.append(g([f'<path class="ec-ruler" d="M300 {SY + 104} v-10 M300 {SY + 99} H 1330 M1330 {SY + 104} v-10"/>',
                  txt(815, SY + 84, 'one turn · 3.7 s on average', 'ec-l3', 'middle')], step=3, m='fade', d='1900'))

    svg = (g(base, m='fade') + g(msg, m='rise', d='120')
           + g(b1, step=1, m='draw') + g(b1b, step=1, m='place', d='650', extra=FB)
           + g(b2, step=2, m='draw') + ''.join(b2b)
           + g(b3, step=3, m='draw') + ''.join(b3b))
    return stage(svg, 'ec-turn')


# ── 16 · Every rule is a gate. Many ways to fill a degree go in; one plan comes out; its free time forks.
# Beats: (arrive) the gates · (1) the options run through them, most stop, one plan survives · (2) its free time forks.
def planner():
    gates = [('Credits', '≤ 28'), ('Hours', '≤ 32 a week'), ('Prereqs', 'first'), ('Offered', 'this term'),
             ('Slots', 'one each'), ('Core', 'courses'), ('Electives', 'in slots'), ('Clashes', 'none'),
             ('Your asks', 'bend first')]
    left, cy, top, bot = 0, 392, 120, 664
    gx = [224 + i * 98 for i in range(9)]            # 224 … 1008
    alive = [24, 17, 13, 10, 7, 5, 4, 3, 2, 1]        # survivors after each gate (illustrative)
    defs = ('<defs><linearGradient id="ec-emerge" gradientUnits="userSpaceOnUse" x1="812" y1="0" x2="1008" y2="0">'
            '<stop offset="0" style="stop-color:var(--mute)"/><stop offset="1" style="stop-color:var(--ink)"/></linearGradient></defs>')
    gate, run, win, fork = [], [], [], []
    # gates: institute rules are solid posts; the student's own asks a dashed one, because they bend first
    for i, (a, b) in enumerate(gates):
        x = gx[i]
        soft = i == 8
        gate.append(g([f'<line class="ec-post{" ec-post-soft" if soft else ""}" x1="{x}" y1="{top}" x2="{x}" y2="{bot}"/>',
                       txt(x, top - 54, a, 'ec-gate' + (' ec-gate-soft' if soft else ''), 'middle'),
                       txt(x, top - 24, b, 'ec-gate2', 'middle')]))
    gate.append(g([txt(0, top - 54, 'Each line is', 'ec-l3'), txt(0, top - 24, 'one candidate plan', 'ec-l3')]))
    # options: 24 strands spread at the left; each gate stops some; survivors draw in toward one plan
    n = alive[0]
    ys0 = [top + 28 + j * (bot - top - 56) / (n - 1) for j in range(n)]
    winner = 6
    others = [0, 23, 11, 5, 18, 2, 21, 8, 15, 13, 3, 20, 7, 17, 1, 22, 9, 14, 4, 19, 12, 16, 10]
    stop_at, k = {}, 0
    for gi in range(9):
        for _ in range(alive[gi] - alive[gi + 1]):
            stop_at[others[k]] = gi
            k += 1

    def y_at(j, gi):  # strand j's height at gate gi: pulled toward the plan's line as the field narrows
        f = ((gi + 1) / 9.0) ** 1.15
        return ys0[j] + (cy - ys0[j]) * f

    def curve(pts):
        d = f'M{pts[0][0]} {pts[0][1]:.1f}'
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            mx = (xa + xb) / 2
            d += f' C {mx:.1f} {ya:.1f}, {mx:.1f} {yb:.1f}, {xb} {yb:.1f}'
        return d

    for j in range(n):
        end = stop_at.get(j, 8)
        pts = [(left, ys0[j])] + [(gx[gi], y_at(j, gi)) for gi in range(end + 1)]
        run.append(f'<path class="ec-strand" d="{curve(pts)}"/>')
        if j == winner:  # the one that survives every gate brightens into the plan
            win.append(f'<path class="ec-strand ec-win" style="stroke:url(#ec-emerge)" d="{curve(pts[6:])} L 1112 {cy}"/>')
        else:
            x1, y1 = pts[-1]
            run.append(f'<line class="ec-stop" x1="{x1 - 8}" y1="{y1:.1f}" x2="{x1 + 8}" y2="{y1:.1f}"/>')
    win.append(f'<circle class="ec-code" cx="1112" cy="{cy}" r="9"/>')
    cap = [f'<path class="ec-ruler" d="M{gx[0]} {bot + 22} v10 M{gx[0]} {bot + 32} H {gx[7]} M{gx[7]} {bot + 22} v10"/>',
           txt((gx[0] + gx[7]) / 2, bot + 66, 'The institute’s rules always hold: 169 of 169 plans pass, each solved in 1.6 s or less.', 'ec-l3 ec-ko', 'middle')]

    # the plan's week: its free time becomes a band, then forks into the courses and the goal (normal week 60 / 40)
    x0, xf, x1, x2, xe = 1121, 1212, 1310, 1420, W - 176
    hc, hg = 96, 64
    band_top = cy - (hc + hg) / 2
    top_c, top_g = 196, 532
    fork.append(g(f'<path class="ec-band-c" d="M{x0} {band_top} L {xf} {band_top} C {x1} {band_top}, {x1} {top_c}, {x2} {top_c} L {xe} {top_c} '
                  f'L {xe} {top_c + hc} L {x2} {top_c + hc} C {x1} {top_c + hc}, {x1} {band_top + hc}, {xf} {band_top + hc} L {x0} {band_top + hc} Z"/>',
                  step=2, m='grow', extra=FB_L))
    fork.append(g(f'<path class="ec-band-g" d="M{x0} {band_top + hc} L {xf} {band_top + hc} C {x1} {band_top + hc}, {x1} {top_g}, {x2} {top_g} L {xe} {top_g} '
                  f'L {xe} {top_g + hg} L {x2} {top_g + hg} C {x1} {top_g + hg}, {x1} {band_top + hc + hg}, {xf} {band_top + hc + hg} L {x0} {band_top + hc + hg} Z"/>',
                  step=2, m='grow', d='120', extra=FB_L))
    fork.append(g([txt(x0 + 6, band_top - 16, 'free time', 'ec-l3'),
                   txt(xe + 22, top_c + 42, 'Courses', 'ec-split'), txt(xe + 22, top_c + 76, '60%', 'ec-split-n'),
                   txt(xe + 22, top_g + 30, 'Goal', 'ec-split ec-acc'), txt(xe + 22, top_g + 64, '40%', 'ec-split-n ec-acc'),
                   txt(x0 + 6, top_g + hg + 50, 'A normal week. Exams 80 / 20, breaks 25 / 75.', 'ec-l3 ec-ko')], step=2, m='fade', d='620'))

    svg = (defs + g(gate, extra='data-cascade="fade"')
           + g(run, step=1, m='draw') + g(win, step=1, m='draw', d='700') + g(cap, step=1, m='fade', d='1300')
           + ''.join(fork))
    return stage(svg, 'ec-plan')


# ── 15 · Three first ideas, measured on real answers. Each moves left (less wrong) from chalk to what ships.
# Beats: (arrive) the scale and the three first ideas, in chalk · (1–3) one row per click: the first idea is struck
# through, the arrow runs to what ships, and its number counts down from the old one.
def dropped():
    x0, x1, v0, v1 = 600, 1480, 0.42, 0.66
    X = lambda v: x0 + (v - v0) / (v1 - v0) * (x1 - x0)
    rows = [  # question, old idea, old value, new idea, new value, what the data showed
        ('When to review', 'Fixed ladder', 0.645, 'Memory model', 0.551, 'Best in our simulator. Last on real data.'),
        ('Which question next', 'Old opener', 0.440, 'Ability model', 0.429, 'Its hand-over fired on 14 of 299,566 answers.'),
        ('How hard a new question is', 'Nightly reset', 0.475, 'Whole-bank anchor', 0.440, 'The reset erased what each question had learned.'),
    ]
    ys = [96, 312, 528]
    axis_y = 668
    axis = [txt(0, axis_y + 40, 'Each row is its own test: how wrong a model’s guesses are about real students’ next answers.', 'ec-l3 ec-ko'),
            txt(0, axis_y + 72, 'Lower is better. Arrows point to what ships.', 'ec-l3 ec-ko')]
    out = [g(axis, m='fade')]
    for step, ((q, old, ov, new, nv, why), y) in enumerate(zip(rows, ys), 1):
        xo, xn = X(ov), X(nv)
        words = q.split(' ')
        if len(q) > 20:
            ql = txt(0, y - 8, ' '.join(words[:3]), 'ec-q') + txt(0, y + 32, ' '.join(words[3:]), 'ec-q')
        else:
            ql = txt(0, y + 12, q, 'ec-q')
        # what we tried first: chalk, on its own track
        out.append(g([ql, f'<path class="ec-track" d="M{xn - 64:.1f} {y - 9} v18 M{xn - 64:.1f} {y} H {xo + 48:.1f} M{xo + 48:.1f} {y - 9} v18"/>',
                      f'<g class="ec-chalk"><circle class="ec-old" cx="{xo:.1f}" cy="{y}" r="13"/>'
                      f'<text x="{xo + 30:.1f}" y="{y - 4}" class="ec-oldt">{old}</text></g>',
                      txt(f'{xo + 30:.1f}', y + 30, f'{ov:.3f}', 'ec-oldv')], m='rise', d=str(80 * (step - 1))))
        # the click: struck through, then the arrow runs to what ships, and its number counts down from the old one
        beat = [g(f'<line class="ec-strike ec-chalk" x1="{xo + 26:.1f}" y1="{y - 13}" x2="{xo + 34 + len(old) * 15.5:.1f}" y2="{y - 11}"/>', step=step, m='draw')]
        if xo - xn > 70:
            beat.append(g(f'<line class="ec-move" x1="{xo - 18:.1f}" y1="{y}" x2="{xn + 24:.1f}" y2="{y}" marker-end="url(#ec-tip-a)"/>', step=step, m='draw', d='380'))
        beat.append(g(f'<circle class="ec-new" cx="{xn:.1f}" cy="{y}" r="14"/>', step=step, m='mark', d='820', extra=FB))
        beat.append(g(txt(f'{xn - 28:.1f}', y - 4, new, 'ec-newt', 'end'), step=step, m='rise', d='880'))
        beat.append(txt(f'{xn - 28:.1f}', y + 30, f'{nv:.3f}', 'ec-newv', 'end', f'data-step="{step}" data-m="count" data-from="{ov}" data-d="880"'))
        beat.append(g(txt(f'{xn - 64:.1f}', y + 84, why, 'ec-why'), step=step, m='fade', d='1500'))
        out += beat
    return stage(''.join(out), 'ec-drop')


# ── new, after 18 · The whole system on one page: where the model lives. Everything is code on one machine;
# four parts call the model, all through one door; one line leaves the machine.
# Beats: (arrive) the machine and its five parts, all code · (1) one database under them · (2) the four model calls
# run into one door, and one line leaves the machine.
def system():
    bx, by, bw, bh = 0, 20, 1352, 660
    door_y = 304
    cols = [  # header, items (label, calls the model?)
        ('Student', [('Voice in', 0), ('Chat and taps', 0), ('Voice out', 0), ('Today view', 0)]),
        ('Core loop', [('Grade', 0), ('Mastery', 0), ('Planner', 0), ('Verifier', 0)]),
        ('Knowledge', [('Skill graph', 0), ('Notes by page', 0), ('Memory', 0), ('Profile', 0)]),
        ('Checks', [('Guard and lane', 0), ('Context', 0), ('Sentence check', 0), ('Ledger commit', 0)]),
        ('Agent', [('Agent loop', 1), ('15 tools', 0), ('Notes search', 1), ('Deeper pass', 1), ('PDF reader', 1)]),
    ]
    xs = [36, 296, 556, 816, 1076]
    y0, dy = 160, 72
    rail_y = 540
    machine = [f'<path class="ec-machine" d="M{bx + bw} {door_y - 46} V {by + 28} a28 28 0 0 0 -28 -28 H {bx + 28} a28 28 0 0 0 -28 28 '
               f'V {by + bh - 28} a28 28 0 0 0 28 28 H {bx + bw - 28} a28 28 0 0 0 28 -28 V {door_y + 46}"/>',
               txt(36, by + bh - 28, 'Everything inside runs on one machine.', 'ec-l3 ec-ko')]
    colg, drops, wires = [], [], []
    for ci, ((head, items), x) in enumerate(zip(cols, xs)):
        c = [txt(x, 92, head, 'ec-colh')]
        if head == 'Core loop':
            c.append(txt(x + 136, 92, 'no model', 'ec-l3'))
        for i, (lab, calls) in enumerate(items):
            y = y0 + i * dy
            c.append(f'<circle class="{"ec-calls" if calls else "ec-code"}" cx="{x + 6}" cy="{y - 8}" r="{7 if calls else 6}"/>')
            c.append(txt(x + 26, y, lab, 'ec-item'))
            if calls:
                ex = x + 26 + len(lab) * 11.6 + 14
                wires.append(f'<path class="ec-wire" d="M{ex:.0f} {y - 8} C {ex + 70:.0f} {y - 8}, {bw - 80} {door_y}, {bw - 10} {door_y}"/>')
        colg.append(g(c))
        if ci > 0:  # everything that keeps state keeps it in the one database
            yb = y0 + (len(items) - 1) * dy + 22
            drops.append(f'<line class="ec-drop" x1="{x + 6}" y1="{yb}" x2="{x + 6}" y2="{rail_y}"/>')
    db = drops + [f'<line class="ec-rail" x1="{xs[1]}" y1="{rail_y}" x2="{bw - 36}" y2="{rail_y}"/>']
    db += [f'<circle class="ec-code" cx="{x + 6}" cy="{rail_y}" r="6"/>' for x in xs[1:]]
    db += [ic('database', xs[1], rail_y + 22, 26, 'ec-ic'),
           txt(xs[1] + 38, rail_y + 44, 'Postgres: graph, notes, memory, plans, logs. The only store.', 'ec-l2')]
    px = 1590
    door = [f'<rect class="ec-door" x="{bw - 9}" y="{door_y - 40}" width="18" height="80" rx="9"/>']
    outl = [f'<line class="ec-out" x1="{bw + 9}" y1="{door_y}" x2="{px - 56}" y2="{door_y}" marker-end="url(#ec-tip)"/>']
    prov = [f'<circle class="ec-provider" cx="{px}" cy="{door_y}" r="48"/>', ic('spark', px - 16, door_y - 16, 32, 'ec-ic'),
            txt(px, door_y + 88, 'Model provider', 'ec-colh', 'middle'), txt(px, door_y + 120, 'the only call out', 'ec-l3', 'middle'),
            txt(bw + 30, door_y - 122, 'Model door', 'ec-colh ec-acc'),
            txt(bw + 30, door_y - 90, 'strips personal details,', 'ec-l3'),
            txt(bw + 30, door_y - 62, 'caches, 8 calls at once', 'ec-l3')]
    svg = (g(machine, m='fade') + g(colg, extra='data-cascade="rise"')
           + g(db, step=1, m='draw')
           + g(wires, step=2, m='draw') + g(door, step=2, m='mark', d='650', extra=FB)
           + g(outl, step=2, m='draw', d='900') + g(prov, step=2, m='fade', d='1200'))
    return stage(svg, 'ec-sys')


# ── A34 · The boundary. One wall down the stage: the model's five steps stand outside it, code's nine inside; each
# model step reaches the inside only through a check (a tick on the wall). Pipeline order, top to bottom.
A34 = 'What the model may do, and what only code may do.'


def boundary():
    steps = [  # step, model?, the check on it
        ('Read a goal from free text', 1, 'goal and skill ids from the graph, else a question'),
        ('Read the student’s rules', 1, 'fixed kinds and fields, else a question'),
        ('Stop an unknown course code', 0, 'checked against the catalogue, never echoed'),
        ('Tag courses to skills', 1, 'offline, from a shortlist only'),
        ('Estimate mastery', 0, 'unit tests; claims never count'),
        ('Prune candidate courses', 0, 'each prune carries a reason'),
        ('Choose courses and terms', 0, 'CP-SAT, then the independent validator'),
        ('Same input, same plan', 0, 'byte-identical across processes'),
        ('Explain why no plan exists', 0, 'the minimal set of clashing rules'),
        ('Check a plan', 0, 'the validator shares no code with the planner'),
        ('Re-plan after new evidence', 0, 'replan and diff tests'),
        ('Word the plan', 1, 'only facts given, else a template'),
        ('Word why it can’t be done', 1, 'only facts given, else a template'),
        ('Closed world on every output', 0, 'an unknown code stops the reply'),
    ]
    wx, y0, dy = 560, 104, 41
    cx = 1130                                         # the check column
    s = [txt(wx - 40, 40, 'THE MODEL MAY', 'ec-caps', 'end'), txt(wx - 40, 66, '5 of 14 steps', 'ec-l3', 'end'),
         txt(wx + 40, 40, 'ONLY CODE MAY', 'ec-caps'), txt(wx + 40, 66, '9 of 14 steps', 'ec-l3'),
         txt(cx, 40, 'THE CHECK ON IT', 'ec-caps')]
    rows = []
    for i, (step, model, check) in enumerate(steps):
        y = y0 + i * dy
        r = [f'<line class="ec-rowhair" x1="0" y1="{y + 16}" x2="{W}" y2="{y + 16}"/>'] if i < len(steps) - 1 else []
        if model:
            r += [txt(wx - 70, y, step, 'ec-item ec-ink', 'end'),
                  f'<circle class="ec-calls" cx="{wx - 46}" cy="{y - 7}" r="7"/>',
                  f'<line class="ec-cross" x1="{wx - 36}" y1="{y - 7}" x2="{cx - 24}" y2="{y - 7}"/>',
                  f'<circle class="ec-ok" cx="{wx}" cy="{y - 7}" r="11"/><path class="ec-tick" d="M{wx - 5} {y - 7} l3.6 3.6 l6.4 -7.2"/>']
        else:
            r += [f'<circle class="ec-code" cx="{wx + 46}" cy="{y - 7}" r="6"/>', txt(wx + 66, y, step, 'ec-item')]
        r.append(txt(cx, y, check, 'ec-l3'))
        rows.append(g(r))
    wall = f'<line class="ec-wall" x1="{wx}" y1="{y0 - 30}" x2="{wx}" y2="{y0 + (len(steps) - 1) * dy + 14}"/>'
    foot = [txt(0, y0 + len(steps) * dy + 36, 'A plan from free text costs 3 model calls, at most one retry each. With no model set it costs 0, and every step still runs.', 'ec-l3')]
    return stage(g(s, m='fade') + g(wall, m='draw') + g(rows, extra='data-cascade="fade"') + g(foot, m='fade'), 'ec-a34')


# ── A28 · The decision log as a ledger. Each line: what we believed (chalk, struck), the measurement that turned it,
# and what ships. The number that did the turning is the brightest thing on its line.
A28 = 'Every decision a measurement changed.'


def ledger():
    rows = [  # belief, number, what the number is, what ships
        ('Our review ladder is good enough', '0.645 vs 0.551', 'error on real reviews; it won only in our simulator', 'FSRS-7, with same-day reviews'),
        ('A hand-over rule helps the picker', '14 of 299,566', 'answers it ever fired on', 'The ability model alone'),
        ('Re-guess difficulty every night', '0.475 vs 0.440', 'the reset erased the day’s learning', 'Anchor the whole bank'),
        ('The old picker predicts better', '0.4402 vs 0.4291', 'once a leak in two-skill questions was fixed', 'Ours, and a test pins the fix'),
        ('Our first belief model is fine', '0.189 vs 0.081', 'belief error over 8 weeks', 'The belief model we ship'),
        ('A graph needs a graph database', '23.8 ms vs 0.7 ms', 'both answered 30 of 30', 'Recursive SQL in Postgres'),
        ('Store full-size embeddings', '¼ the storage', 'same note recall at 768 dims as at 3,072', '768 dimensions'),
    ]
    bx, mx, sx = 0, 560, 1290
    y0, dy = 128, 86
    s = [txt(bx, 40, 'WE BELIEVED', 'ec-caps'), txt(mx, 40, 'WE MEASURED', 'ec-caps'), txt(sx, 40, 'WE SHIP', 'ec-caps')]
    lines = []
    for i, (bel, num, what, ship) in enumerate(rows):
        y = y0 + i * dy
        r = [f'<line class="ec-rowhair" x1="0" y1="{y + 44}" x2="{W}" y2="{y + 44}"/>'] if i < len(rows) - 1 else []
        r += [f'<text x="{bx}" y="{y}" class="ec-belief">{bel}</text>',
              f'<line class="ec-strike ec-strike-q ec-chalk" x1="{bx - 4}" y1="{y - 8}" x2="{bx + len(bel) * 11.6:.0f}" y2="{y - 7}"/>',
              txt(mx, y - 2, num, 'ec-num'), txt(mx, y + 26, what, 'ec-l3'),
              f'<line class="ec-move" x1="{sx - 74}" y1="{y - 9}" x2="{sx - 30}" y2="{y - 9}" marker-end="url(#ec-tip-a)"/>',
              txt(sx, y, ship, 'ec-ship')]
        lines.append(g(r))
    return stage(g(s, m='fade') + g(lines, extra='data-cascade="fade"'), 'ec-a28')



# ═══════════════════════════ round 3 ═══════════════════════════
def nd(x, y, cls='ec-code', r=6):
    return f'<circle class="{cls}" cx="{x}" cy="{y}" r="{r}"/>'


# ── 17 · Adobe's eight cases on three students. Every run touches only the layer of the plan it should; the
# impossible edit is refused at a gate. Beats: (1) seven cases land: 21 changes, each named by the layer it moved ·
# (2) the impossible edit hits three gates: 3 refusals · (3) case 1 in minutes: the week shrinks for all three.
T17 = 'Adobe’s 8 cases on 3 students: 21 plans changed, 3 refused.'


def adobe():
    P = [('search_trees', 'Mechanical student', 'aiming for software', (603, 640)),
         ('probability', 'Economics student', 'aiming for quant', (640, 426)),
         ('pitching', 'CS student', 'aiming for a startup', (602, 640))]
    cases = [('Weekly hours cut', 'the week', 'the week', 'the week'), ('No room for electives', 'semesters', 'semesters', 'semesters'),
             ('CGPA crosses the minor line', 'the minor', 'semesters', 'standing only'), ('A course moves semester', 'semesters', 'semesters', 'semesters'),
             ('A quiz goes badly', 'the week', 'the week', 'the week + a new card'), ('A quiz goes well', 'the week', 'the week', 'the week'),
             ('The goal changes', 'the whole plan', 'the whole plan', 'the whole plan'), ('An impossible edit', None, None, None)]
    cx = [380, 620, 860]
    y0, dy = 196, 58
    head = []
    for (img, a, b, (iw, ih)), x in zip(P, cx):
        h = 76; w = round(iw / ih * h)
        head += [f'<image href="assets/cards/chalk/{img}.webp" x="{x}" y="0" width="{w}" height="{h}"/>',
                 txt(x, 112, a, 'ec-nt'), txt(x, 138, b, 'ec-s')]
    labels = [txt(0, 112, 'WHAT CHANGED', 'ec-caps'), txt(0, 138, 'in each run', 'ec-s')]
    rows_static, beat1, beat2 = [], [], []
    for i, (name, *vals) in enumerate(cases):
        y = y0 + i * dy
        rows_static.append(f'<line class="ec-rowhair" x1="0" y1="{y + 22}" x2="1110" y2="{y + 22}"/>' if i < 7 else '')
        rows_static.append(txt(0, y, name, 'ec-item ec-ink'))
        if vals[0]:
            beat1.append(g([nd(x + 6, y - 7, 'ec-new', 7) + txt(x + 24, y, v, 'ec-item') for x, v in zip(cx, vals)], step=1, m='fade'))
        else:
            for x in cx:
                beat2.append(g(f'<path class="ec-gatep" d="M{x - 2} {y - 22} v28 M{x + 16} {y - 22} v28"/>'
                               f'<line class="ec-gatebar" x1="{x - 8}" y1="{y - 9}" x2="{x + 22}" y2="{y - 9}"/>'
                               + txt(x + 36, y, 'refused', 'ec-item ec-ink ec-b'), step=2, m='mark', extra=FB))
    foot = txt(0, y0 + 7 * dy + 66, '8 cases × 3 students = 24 runs. Each refusal names the rule the edit would break, and the plan stays as it was.', 'ec-l3 ec-ko')
    # the tally and case 1, in minutes
    px = 1230
    tally1 = [txt(px, 60, '21', 'ec-tally ec-acc', 'start', 'data-step="1" data-m="count" data-d="200"'),
              g([txt(px + 96, 34, 'plans changed', 'ec-nt'), txt(px + 96, 62, 'each in the layer it should', 'ec-s')], step=1, m='fade', d='300')]
    tally2 = [g([txt(px, 158, '3', 'ec-tally'), txt(px + 96, 132, 'edits refused', 'ec-nt'), txt(px + 96, 160, 'each one impossible', 'ec-s')], step=2, m='fade', d='400')]
    hrs = [('Mechanical', '8 → 4 h a week', 479, 240), ('Economics', '5 → 2 h a week', 300, 119), ('CS', '8 → 4 h a week', 480, 240)]
    sc = 380 / 480
    c1 = [txt(px, 266, 'CASE 1 · MINUTES PLANNED A WEEK', 'ec-caps')]
    bars = []
    for i, (who, h, a, b) in enumerate(hrs):
        y = 326 + i * 112
        c1 += [txt(px, y, who, 'ec-nt'), txt(px + 140, y, h, 'ec-s'),
               f'<rect class="ec-before" x="{px}" y="{y + 18}" width="{a * sc:.0f}" height="16" rx="3"/>',
               txt(px + a * sc + 12, y + 32, f'{a}', 'ec-s')]
        bars.append(g(f'<rect class="ec-after" x="{px}" y="{y + 42}" width="{b * sc:.0f}" height="16" rx="3"/>', step=3, m='grow', d=str(150 * i), extra=FB_L))
        bars.append(g(txt(px + b * sc + 10, y + 56, f'{b}', 'ec-s ec-acc'), step=3, m='fade', d=str(150 * i + 600)))
    c1.append(txt(px, 326 + 3 * 112 - 10, 'before, then after', 'ec-s'))
    svg = (g(head + labels, m='fade') + g(rows_static, extra='data-cascade="fade"') + ''.join(beat1) + ''.join(beat2)
           + g(foot, m='fade') + ''.join(tally1) + ''.join(tally2) + g(c1, step=3, m='fade') + ''.join(bars))
    return stage(svg, 'ec-adobe')



BODIES = {T18: turn(), T16: planner(), T15: dropped(), A34: boundary(), A28: ledger(), T17: adobe()}
CLS = {k: 'engc' for k in BODIES}
AFTER = {T18: [{'title': T_SYS, 'body': system(), 'track': 'Engineering', 'cls': 'engc'}]}
