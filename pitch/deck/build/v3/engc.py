"""v3 Lane C (engc): engineering and the agentic architecture, redrawn from the tech lead's figure library
(engineering-flow, plan-field, evidence-field) and architecture sheets (turn-flow, model door, tools, adaptability).
Sample round: 15 (first ideas dropped), 16 (planner), 18 (one agent turn), and a new slide after 18 (the whole
system: one door to the model, one database). Each body is one 1696 x 750 stage on the desk; colours come only from
the v3 tokens via assets/v3/engc.css. Motion: data-step / data-m attributes read by assets/v3/motion.js; the final
frame of every build is the static design."""
import samples as SMP

W, H = 1696, 750
T15 = 'We tested our first ideas on real students’ answers and replaced all three.'
T16 = 'Plux plans within every rule, then splits the free time.'
T18 = 'The agent proposes, code checks, and the student decides.'
T_SYS = 'One machine runs it all. Only one call ever leaves it.'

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
# Order: the lanes and the student's message · code first, two tool calls, the model's dashed proposal ·
# the thread drops into code, three checks tick · amber: the proposal reaches the student, Approve is ringed.
def turn():
    MY, CY, SY = 128, 378, 628          # lane centre lines: model, code, student
    base, b1, b1b, b2, b2b, b3, b3b = [], [], [], [], [], [], []
    # one clock, left to right: no steps, only delays. Each part lands as the thread reaches it.
    def at(d, inner, m='fade', extra=''): return g(inner, step=0, m=m, d=str(d), extra=extra)
    for y in (252, 502):
        base.append(f'<line class="ec-hair" x1="0" y1="{y}" x2="{W}" y2="{y}"/>')
    for top, icn, who, verb in ((0, 'spark', 'Model', 'proposes'), (252, 'code', 'Code', 'checks'), (502, 'user', 'Student', 'decides')):
        base.append(ic(icn, 0, top + 22, 30, 'ec-ic'))
        base.append(f'<text x="44" y="{top + 47}" class="ec-lane">{who} <tspan class="ec-verb">{verb}</tspan></text>')
    msg = [f'<path class="ec-bubble" d="M0 {SY - 36} a26 26 0 0 1 26 -26 h238 a26 26 0 0 1 26 26 v48 a26 26 0 0 1 -26 26 h-238 a26 26 0 0 1 -26 -26z"/>',
           txt(24, SY - 7, 'Plan my week around', 'ec-msg'), txt(24, SY + 25, '5 hours instead.', 'ec-msg')]

    # beat 1: code first (guard, lane, context), then two tool calls the model asks for and code runs
    b1.append(at(500, f'<path class="ec-thread" d="M290 {SY} C 314 {SY}, 306 {CY}, 330 {CY} L 520 {CY}"/>', 'draw'))
    th = (f'M520 {CY} C 556 {CY}, 548 {MY}, 584 {MY} '
          f'C 606 {MY}, 602 {CY}, 624 {CY} C 646 {CY}, 642 {MY}, 664 {MY} '
          f'C 686 {MY}, 682 {CY}, 704 {CY} C 726 {CY}, 722 {MY}, 744 {MY} L 770 {MY}')
    b1.append(at(1150, f'<path class="ec-thread" d="{th}"/>', 'draw'))
    for x, lab, d in ((356, 'guard', 780), (420, 'lane', 880), (488, 'context', 1000)):
        b1.append(at(d, [f'<circle class="ec-code" cx="{x}" cy="{CY}" r="8"/>', txt(x, CY + 40, lab, 'ec-l3', 'middle')]))
    b1.append(at(1080, txt(422, CY + 72, 'before any model call', 'ec-l3 ec-dim', 'middle')))
    for x, d in ((624, 1400), (704, 1660)):
        b1.append(at(d, f'<circle class="ec-code" cx="{x}" cy="{CY}" r="8"/>'))
    b1.append(at(1720, [txt(664, CY + 40, 'runs 2 tools', 'ec-l3', 'middle'), txt(664, MY - 38, '≤ 4 calls · 20 s', 'ec-l3', 'middle')]))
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
    b2b += [g(ticks, step=0, extra='data-cascade="mark" data-d="2960"'),
           g([txt(1316, CY + 50, '141 of 145 planted false claims caught', 'ec-l3', 'end'),
              txt(1316, CY + 80, 'on a copy, before anything is saved', 'ec-l3 ec-dim', 'end')], step=0, m='fade', d='3240')]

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
    b3b.append(g(card, step=0, m='place', d='3900', extra=FB))
    b3b.append(g(f'<rect class="ec-ring" x="{cx0 + 21}" y="{SY + 11}" width="140" height="60" rx="30"/>', step=0, m='mark', d='4700', extra=FB))
    b3b.append(g([ic('undo', cx0 + 2, SY + 103, 22, 'ec-ic3'), txt(cx0 + 32, SY + 121, 'One tap undoes it.', 'ec-l3')], step=0, m='fade', d='4950'))
    b3b.append(g([f'<path class="ec-ruler" d="M300 {SY + 104} v-10 M300 {SY + 99} H 1330 M1330 {SY + 104} v-10"/>',
                  txt(815, SY + 84, 'one turn · 3.7 s on average', 'ec-l3', 'middle')], step=0, m='fade', d='5150'))

    svg = (g(base, m='fade') + g(msg, m='rise', d='120')
           + ''.join(b1) + at(2060, b1b, 'place', FB)
           + at(2520, b2, 'draw') + ''.join(b2b)
           + at(3520, b3, 'draw') + ''.join(b3b))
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
                  f'L {xe} {top_c + hc} L {x2} {top_c + hc} C {x1} {top_c + hc}, {x1} {band_top + hc}, {xf} {band_top + hc} L {x0} {band_top + hc} Z"/>'
                  f'<path class="ec-band-g" d="M{x0} {band_top + hc} L {xf} {band_top + hc} C {x1} {band_top + hc}, {x1} {top_g}, {x2} {top_g} L {xe} {top_g} '
                  f'L {xe} {top_g + hg} L {x2} {top_g + hg} C {x1} {top_g + hg}, {x1} {band_top + hc + hg}, {xf} {band_top + hc + hg} L {x0} {band_top + hc + hg} Z"/>',
                  step=2, m='grow', extra=FB_L))   # one actor, so both bands run left to right together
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
    """Three columns, one per first idea. Top: the idea in chalk (the past). Then two bars on one zero-based scale:
    how wrong each model was about real students' next answers. Each click strikes the chalk, the shipped bar
    grows beside it, and the reason lands underneath."""
    rows = [  # question, first idea, what we believed, old value, what ships, new value, delta line, why
        ('When should a student revise?', 'Same gaps for everyone', 'After 1 day, 3 days, 7 days, 14 days.', 0.645, 'Gaps for each student', 0.551,
         '15% less error', 'Fixed gaps came last in this test.'),
        ('Which question comes next?', 'Swap models midway', 'One to start, another to take over.', 0.440, 'One model throughout', 0.429,
         'Simpler, and just as accurate', 'It swapped on only 14 of 299,566 answers.'),
        ('How hard is a new question?', 'Start over every night', 'Work out its difficulty from scratch.', 0.475, 'Keep what we learned', 0.440,
         '7% less error', 'Starting over wiped out what we’d learned.'),
    ]
    base, top_v, hmax = 560, 0.70, 300
    hh = lambda v: v / top_v * hmax
    out = [g(txt(0, 26, 'How far off each idea was when predicting students’ answers. Shorter is better.', 'ec-l2'), m='fade')]
    for i in (1, 2):
        out.append(f'<line class="ec-col" x1="{i * 584 - 26}" y1="70" x2="{i * 584 - 26}" y2="730"/>')
    for step, (q, old, claim, ov, new, nv, delta, why) in enumerate(rows, 1):
        x = (step - 1) * 584
        bo, bn = x + 60, x + 280
        ho, hn = hh(ov), hh(nv)
        out.append(g([txt(x, 100, q, 'ec-qq'),
                      f'<g class="ec-chalk"><text x="{x}" y="156" class="ec-oldt big">{old}</text>'
                      f'<text x="{x}" y="196" class="ec-claim">{claim}</text></g>',
                      f'<rect class="ec-ob ec-chalk" x="{bo}" y="{base - ho:.1f}" width="150" height="{ho:.1f}" rx="6"/>',
                      txt(bo + 75, f'{base - ho - 16:.1f}', f'{ov:.3f}', 'ec-oldv big', 'middle'),
                      f'<line class="ec-base" x1="{x}" y1="{base}" x2="{x + 500}" y2="{base}"/>',
                      txt(bo + 75, base + 38, 'First idea', 'ec-bl', 'middle')], m='rise', d=str(90 * (step - 1))))
        w = len(old) * 17.5
        beat = [g(f'<line class="ec-strike ec-chalk" x1="{x - 4}" y1="145" x2="{x + w:.0f}" y2="147"/>', step=step, m='draw'),
                g(f'<rect class="ec-nb" x="{bn}" y="{base - hn:.1f}" width="150" height="{hn:.1f}" rx="6"/>', step=step, m='grow-y', d='320'),
                txt(bn + 75, f'{base - hn - 16:.1f}', f'{nv:.3f}', 'ec-newv big', 'middle',
                    f'data-step="{step}" data-m="count" data-from="{ov}" data-d="320"'),
                g(txt(bn + 75, base + 38, new, 'ec-bn', 'middle'), step=step, m='rise', d='520'),
                g(txt(x, 650, delta, 'ec-delta'), step=step, m='rise', d='760'),
                g(txt(x, 694, why, 'ec-why'), step=step, m='fade', d='900')]
        out += beat
    return stage(''.join(out), 'ec-drop3')


# ── new, after 18 · The whole system on one page: where the model lives. Everything is code on one machine;
# four parts call the model, all through one door; one line leaves the machine.
# Beats: (arrive) the machine and its five parts, all code · (1) one database under them · (2) the four model calls
# run into one door, and one line leaves the machine.
def system():
    bx, by, bw, bh = 0, 20, 1352, 548
    door_y = 304
    cols = [  # header, items (label, calls the model?)
        ('Student', [('Voice and chat', 0), ('Taps', 0), ('Today view', 0)]),
        ('Core loop', [('Grade', 0), ('Mastery', 0), ('Planner', 0)]),
        ('Knowledge', [('Skill graph', 0), ('Notes', 0), ('Memory', 0)]),
        ('Checks', [('Guard', 0), ('Sentence check', 0), ('Ledger commit', 0)]),
        ('Agent', [('Agent loop', 1), ('Notes search', 1), ('Deeper pass', 1), ('PDF reader', 1)]),
    ]
    xs = [36, 296, 556, 816, 1076]
    y0, dy = 196, 68
    rail_y = 476
    machine = [f'<path class="ec-machine" d="M{bx + bw} {door_y - 46} V {by + 28} a28 28 0 0 0 -28 -28 H {bx + 28} a28 28 0 0 0 -28 28 '
               f'V {by + bh - 28} a28 28 0 0 0 28 28 H {bx + bw - 28} a28 28 0 0 0 28 -28 V {door_y + 46}"/>',
               txt(36, by + 46, 'EVERYTHING INSIDE RUNS ON ONE MACHINE', 'ec-caps'),
               f'<circle class="ec-calls" cx="{bw - 420}" cy="{by + 40}" r="7"/>', txt(bw - 402, by + 47, 'calls the model', 'ec-s'),
               f'<circle class="ec-code" cx="{bw - 220}" cy="{by + 40}" r="6"/>', txt(bw - 202, by + 47, 'plain code', 'ec-s')]
    colg, drops, wires = [], [], []
    for ci, ((head, items), x) in enumerate(zip(cols, xs)):
        c = [txt(x, 126, head, 'ec-colh')]
        if head == 'Core loop':
            c.append(txt(x + 136, 126, 'no model', 'ec-l3'))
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
    door = [f'<rect class="ec-door" x="{bw - 13}" y="{door_y - 64}" width="26" height="128" rx="13"/>']
    outl = [f'<line class="ec-out" x1="{bw + 13}" y1="{door_y}" x2="{px - 56}" y2="{door_y}" marker-end="url(#ec-tip)"/>']
    prov = [f'<circle class="ec-provider" cx="{px}" cy="{door_y}" r="48"/>', ic('spark', px - 16, door_y - 16, 32, 'ec-ic'),
            txt(px, door_y + 88, 'Model provider', 'ec-colh', 'middle'), txt(px, door_y + 120, 'the only call out', 'ec-l3', 'middle'),
            txt(bw + 34, door_y - 122, 'Model door', 'ec-colh ec-acc'),
            txt(bw + 34, door_y - 90, 'strips personal details,', 'ec-l3'),
            txt(bw + 34, door_y - 62, 'caches, 8 calls at once', 'ec-l3')]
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


# ── 17 · Adobe's eight cases on three students. One picture carries it: case 1, the week as planned sessions, cut
# from 8 to 4 hours; the other seven cases sit quietly under it, each with the one part of the plan it moved.
# Beats: (arrive) three full weeks · (1) the cut: sessions drop out, minutes count down · (2) all eight cases.
T17 = 'Adobe’s 8 cases on 3 students: 21 plans changed, 3 refused.'


def adobe():
    who = [('search_trees', (603, 640), 'Mechanical student', '8 → 4 h a week', 42, 24, 479, 240),
           ('probability', (640, 426), 'Economics student', '5 → 2 h a week', 27, 18, 300, 119),
           ('pitching', (602, 640), 'CS student', '8 → 4 h a week', 29, 21, 480, 240)]
    tx, pitch, tw, th = 420, 25, 19, 44
    o = [txt(0, 20, 'CASE 1 · THE STUDENT CUTS WEEKLY HOURS · EACH TILE IS ONE PLANNED SESSION', 'ec-caps')]
    cut = []
    for i, (img, (iw, ih), name, hrs, s0, s1, m0, m1) in enumerate(who):
        y = 110 + i * 112
        h = 60; w = round(iw / ih * h)
        o += [f'<image href="assets/cards/chalk/{img}.webp" x="{(70 - w) / 2:.0f}" y="{y - 32}" width="{w}" height="{h}"/>',
              txt(90, y - 4, name, 'ec-nt'), txt(90, y + 24, f'{hrs} · {m0} min before', 'ec-s')]
        o += [f'<rect class="ec-tile" x="{tx + j * pitch}" y="{y - th / 2 - 6}" width="{tw}" height="{th}" rx="4"/>' for j in range(s0)]
        kept = ''.join(f'<rect class="ec-after" x="{tx + j * pitch}" y="{y - th / 2 - 6}" width="{tw}" height="{th}" rx="4"/>' for j in range(s1))
        gone = ''.join(f'<rect class="ec-gone" x="{tx + j * pitch}" y="{y - th / 2 - 6}" width="{tw}" height="{th}" rx="4"/>' for j in range(s1, s0))
        cut += [g(gone, step=1, m='fade', d=str(160 * i)), g(kept, step=1, m='fade', d=str(160 * i + 250)),
                txt(1500, y - 4, f'{m1} min', 'ec-num ec-acc', 'start', f'data-step="1" data-m="count" data-from="{m0}" data-d="{160 * i + 300}"'),
                g(txt(1500, y + 24, f'{s1} of {s0} sessions kept', 'ec-s'), step=1, m='fade', d=str(160 * i + 700))]
    cut.append(g(txt(1500, 60, 'after', 'ec-caps'), step=1, m='fade'))
    # all eight cases: what happens, and what Plux did about it (true for all three students)
    cases = [('Study hours are cut', 'Plans fewer sessions to fit'), ('No elective slots left', 'Takes out electives that no longer fit'),
             ('CGPA crosses the minor cutoff', 'Rechecks if a minor is allowed'), ('A course changes semester', 'Places it in its new semester'),
             ('A quiz goes badly', 'Goes back over the topic this week'), ('A quiz goes well', 'Swaps proven topics for new work'),
             ('The goal changes', 'Swaps courses and weekly sessions'), ('A request breaks a rule', 'Refuses, says why, keeps the plan')]
    L = [txt(0, 436, 'ALL 8 CASES, TESTED ON THE SAME 3 STUDENTS', 'ec-caps')]
    L += [txt(x, 482, s, 'ec-s') for c in (0, 860) for x, s in ((c + 30, 'What happens'), (c + 380, 'What Plux does'))]
    for k, (name, what) in enumerate(cases):
        x, y = (0, 860)[k // 4], 528 + (k % 4) * 54
        r = [txt(x, y, str(k + 1), 'ec-s'), txt(x + 30, y, name, 'ec-item'), txt(x + 380, y, what, 'ec-item ec-ink')]
        if k % 4 < 3:
            r.append(f'<line class="ec-rowhair" x1="{x}" y1="{y + 20}" x2="{x + 800}" y2="{y + 20}"/>')
        L.append(g(r))
    return stage(g(o, m='fade') + ''.join(cut) + g(L, step=2, extra='data-cascade="fade"'), 'ec-adobe')


BODIES = {T18: turn(), T16: planner(), T15: dropped(), A34: boundary(), A28: ledger(), T17: adobe()}
CLS = {k: 'engc' for k in BODIES}
# ── 19 · The whole system on one machine. Three lanes like 18 (agent, database, core loop) inside one dashed
# machine; its only exit is the amber model door on the right edge. Beats (all play on arrival, in step order):
# (0) the machine and the turn's thread · (1) the database rail and the agent's reads · (2) the student's amber
# answer enters the core loop, which closes · (3) the door lights and the one call goes out to the model.
def arch():
    R = 1330                                  # the machine's right edge (the wall with the door)
    AY, BY, CY = 125, 380, 600                # thread y: agent lane, database rail, core loop's top edge
    DOOR = 60                                 # the door's centre on the wall
    base, a, b, c, d = [], [], [], [], []
    base.append(f'<path class="ec-machine" d="M{R} {DOOR - 30} V 28 a28 28 0 0 0 -28 -28 H 28 a28 28 0 0 0 -28 28 '
                f'V 717 a28 28 0 0 0 28 28 H {R - 28} a28 28 0 0 0 28 -28 V {DOOR + 30}"/>')
    for y in (250, 500):
        base.append(f'<line class="ec-hair" x1="36" y1="{y}" x2="{R - 36}" y2="{y}"/>')
    for top, icn, who, verb in ((0, 'route', 'Agent', 'answers'), (250, 'database', 'Database', 'remembers'),
                                (500, 'cycle', 'Core loop', 'adapts')):
        base.append(ic(icn, 36, top + 26, 30, 'ec-ic'))
        base.append(txt(80, top + 50, who, 'ec-lane'))
        base.append(f'<text x="36" y="{top + 90}" class="ec-lane"><tspan class="ec-verb">{verb}</tspan></text>')
    base.append(txt(36, 620, 'no model inside', 'ec-l3'))

    def node(x, y, name, sub, kind='code', dy=40):
        out = []
        if kind == 'code':
            out.append(f'<circle class="ec-code" cx="{x}" cy="{y}" r="8"/>')
        elif kind == 'calls':
            out.append(f'<circle class="ec-calls" cx="{x}" cy="{y}" r="14"/>')
        elif kind == 'me':
            out.append(f'<circle class="ec-after" cx="{x}" cy="{y}" r="11"/>')
        elif kind == 'ok':
            out += [f'<circle class="ec-ok" cx="{x}" cy="{y}" r="15"/>', f'<path class="ec-tick" d="M{x - 7} {y} l5 5 l9 -10"/>']
        if name:
            out.append(txt(x, y + dy, name, 'ec-nt', 'middle'))
        if sub:
            out.append(txt(x, y + dy + 29, sub, 'ec-l3', 'middle'))
        return out

    # (0) one turn: the student's message runs through code, one agent loop, checked sentences, a reply
    a.append(f'<path class="ec-thread" d="M300 {AY} H 1110"/>')
    a += node(300, AY, 'student', 'types or speaks', 'me')
    a += node(440, AY, 'guard', None) + node(550, AY, 'context', None)
    a += node(680, AY, 'agent loop', '15 tools · ≤ 4 calls', 'calls')
    a += node(850, AY, 'checks', None, 'ok') + node(940, AY, 'cites', None, 'ok')
    a.append(txt(895, AY + 69, 'every sentence', 'ec-l3', 'middle'))
    a += node(1110, AY, 'reply', 'text or voice')

    # (1) one database: a single rail; the agent reads memory and searches the graph, context reads the profile
    b.append(f'<line class="ec-rail" x1="420" y1="{BY}" x2="{R - 70}" y2="{BY}"/>')
    b.append(f'<path class="ec-line" d="M680 210 V {BY - 12}" marker-end="url(#ec-tip)"/>')
    b.append(f'<path class="ec-line" d="M680 210 V 284 Q680 300 696 300 H 804 Q820 300 820 316 V {BY - 12}" marker-end="url(#ec-tip)"/>')
    b.append(f'<path class="ec-line ec-back" d="M550 {BY - 12} V 180" marker-end="url(#ec-tip)"/>')
    b.append(f'<path class="ec-loop" d="M836 {BY - 10} C 870 {BY - 52}, 950 {BY - 52}, 984 {BY - 10}" marker-end="url(#ec-tip)"/>')
    b.append(f'<path class="ec-loop ec-back" d="M1164 {BY - 10} C 1130 {BY - 52}, 1050 {BY - 52}, 1016 {BY - 10}" marker-end="url(#ec-tip)"/>')
    b += node(550, BY, 'profile', 'goals, week')
    b += node(680, BY, 'memory', 'one gate')
    b += node(820, BY, 'graph search', 'recursive SQL')
    b += node(1000, BY, 'knowledge graph', 'course → skill')
    b += node(1180, BY, 'course seed', 'checked files')

    # (2) the core loop: the student's answer (amber) enters a closed loop of plain code
    c.append(f'<path class="ec-thread" d="M358 {CY} H 1202 a58 58 0 0 1 58 58 a58 58 0 0 1 -58 58 H 358 a58 58 0 0 1 -58 -58 a58 58 0 0 1 58 -58"/>')
    for x in (470, 660, 850, 1040):
        c.append(f'<path class="ec-thread" d="M{x + 18} {CY} H {x + 40}" marker-end="url(#ec-tip)"/>')
    c.append(f'<path class="ec-thread" d="M720 {CY + 116} H 700" marker-end="url(#ec-tip)"/>')
    loop_nodes = (node(400, CY, 'answer', 'check or review', 'me') + node(590, CY, 'grade & score', 'skill and next review')
                  + node(780, CY, 'evidence', 'time and pace') + node(970, CY, 'weekly plan', 'checked first', 'ok')
                  + node(1160, CY, 'Today', 'one-tap undo'))
    mine = f'<path class="ec-thread ec-mine" d="M300 210 V {CY - 40} Q300 {CY} 340 {CY} H 386" marker-end="url(#ec-tip-a)"/>'

    # (3) the door: the agent loop's one call leaves the machine, through the door, to the model
    d.append(f'<path class="ec-wire" d="M680 {AY - 14} C 680 {DOOR + 10}, 700 {DOOR}, 740 {DOOR} H {R - 14}"/>')
    door = f'<rect class="ec-door" x="{R - 12}" y="{DOOR - 36}" width="24" height="72" rx="12"/>'
    px = 1560
    outl = f'<line class="ec-out" x1="{R + 14}" y1="{DOOR}" x2="{px - 58}" y2="{DOOR}" marker-end="url(#ec-tip)"/>'
    prov = [f'<circle class="ec-provider" cx="{px}" cy="{DOOR}" r="46"/>', ic('spark', px - 16, DOOR - 16, 32, 'ec-ic'),
            txt(px, DOOR + 88, 'GPT-5.6 Terra', 'ec-colh', 'middle'), txt(px, DOOR + 118, 'the only call out', 'ec-l3', 'middle'),
            txt(R + 40, 250, 'Model door', 'ec-colh ec-acc'),
            txt(R + 40, 282, 'strips personal details', 'ec-l3'),
            txt(R + 40, 310, 'caches, 8 calls at once', 'ec-l3')]
    key = [f'<circle class="ec-calls" cx="{R + 54}" cy="{CY - 8}" r="11"/>', txt(R + 80, CY, 'calls the model', 'ec-l3'),
           f'<circle class="ec-code" cx="{R + 54}" cy="{CY + 34}" r="7"/>', txt(R + 80, CY + 42, 'plain code', 'ec-l3'),
           f'<circle class="ec-after" cx="{R + 54}" cy="{CY + 76}" r="9"/>', txt(R + 80, CY + 84, 'the student', 'ec-l3'),
           txt(R + 40, 720, 'Dashed line: one machine.', 'ec-l3')]

    svg = (g(base, m='fade')
           + g(a, m='draw')
           + g(b, step=1, m='draw')
           + g(mine, step=2, m='draw') + g(c, step=2, m='draw', d='200') + g(loop_nodes, step=2, extra='data-cascade="rise"')
           + g(d, step=3, m='draw') + g(door, step=3, m='mark', d='500', extra=FB)
           + g(outl, step=3, m='draw', d='700') + g(prov, step=3, m='fade', d='900') + g(key, m='fade', d='300')
           + g(current(), step=4, m='fade'))
    return stage(svg, 'ec-arch')


def current():
    """The live current: dots run along every path of slide 19 once the build has landed (ink = code, amber = the
    student's answer and the one call to the model)."""
    paths = [  # (path, amber?, seconds, dots)
        ('M300 125 H 1110', 0, 3.2, 2),                                                   # the turn
        ('M680 111 C 680 70, 700 60, 740 60 H 1502', 1, 2.6, 1),                          # out through the door
        ('M680 210 V 368', 0, 1.6, 1),                                                    # agent -> memory
        ('M680 210 V 284 Q680 300 696 300 H 804 Q820 300 820 316 V 368', 0, 2.0, 1),      # agent -> graph search
        ('M550 368 V 180', 0, 1.6, 1),                                                    # profile -> context
        ('M836 370 C 870 328, 950 328, 984 370', 0, 1.4, 1),                              # search walks the graph
        ('M1164 370 C 1130 328, 1050 328, 1016 370', 0, 1.4, 1),                          # seed fills the graph
        ('M300 210 V 560 Q300 600 340 600 H 386', 1, 2.2, 1),                             # the student's answer
        ('M400 600 H 1202 a58 58 0 0 1 58 58 a58 58 0 0 1 -58 58 H 358 a58 58 0 0 1 -58 -58 a58 58 0 0 1 58 -58 Z',
         0, 6.0, 2),                                                                      # the core loop
    ]
    out = []
    for d, amber, dur, n in paths:
        dur *= 2.2                                    # slow and quiet: a hint of current, not traffic
        for k in range(n):
            out.append(f'<circle class="ec-pulse{"-a" if amber else ""}" r="3.2">'
                       f'<animateMotion dur="{dur:.1f}s" begin="{-k * dur / n:.2f}s" repeatCount="indefinite" path="{d}"/></circle>')
    return out


AFTER = {T18: [{'title': T_SYS, 'body': arch(), 'track': 'Engineering', 'cls': 'engc'}]}
