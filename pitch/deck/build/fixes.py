"""Team feedback round (Tech-2, tech lead): one-line spoken titles, plain explanations, new bodies.
build.py's slide() looks titles up here: TITLES renames, BODIES replaces a body, AFTER inserts a slide after one."""
import samples as SMP

icon = SMP.icon

# One line each (template: one-liner title). Spoken English, plain words.
TITLES = {
    'Each of these students wants something their branch doesn’t teach.': 'Each of these students wants what their branch doesn’t teach.',
    'Students patch plans together from AI chat, YouTube and seniors’ notes; none of it knows the institute.': 'AI chat, YouTube and textbooks don’t know the institute.',
    'Plux updates one plan at four speeds, from every answer to every semester.': 'Plux updates one plan at four speeds.',
    'The Today page shows one next step and how it fits into tonight’s free time.': 'Today shows one next step that fits tonight’s free time.',
    'A skill card stays chalk until the student proves the skill, then it turns to colour.': 'A skill card turns from chalk to colour once it’s proven.',
    'Plux starts from the student’s real transcript, and the student confirms it.': 'Plux reads the real transcript, and the student confirms it.',
    'Every recommendation traces back to the institute’s own courses.': 'Every recommendation traces back to the institute’s courses.',
    'We replaced our own first ideas after testing them on real students.': 'We tested our first ideas on real students’ answers and replaced all three.',
    'Every plan follows every institute rule, then splits the week’s remaining time between coursework and the student’s goal.': 'Plux plans within every rule, then splits the free time.',
    'Across Adobe’s 8 test cases, the plan changed 21 times and refused the 3 it should have.': 'Adobe’s 8 cases on 3 students: 21 plans changed, 3 refused.',
    'Plux runs on one laptop, costs half a cent a turn, and gives the same plan every time.': 'One laptop, half a rupee a turn, the same plan every time.',
    'Three things Plux still gets wrong, and what we do about each.': 'Three things Plux still gets wrong, and our fix for each.',
    'Interviews: 27 of 30 made a plan. 21 dropped it, 17 restarted.': '27 of 30 made a plan. 21 dropped it, 17 restarted.',
    'Goals move: 49 of 92 changed their main goal, 22 of them twice or more.': '49 of 92 students changed their main goal.',
    'Generated questions are almost all checked. Past papers are the gap.': 'Generated questions are almost all checked; past papers lag.',
    'Transcript reading holds up until the photo is badly blurred.': 'Transcript reading holds up until a photo is badly blurred.',
    'FSRS-7 beats FSRS-6 by 0.031 log loss, and our old ladder by 0.094.': 'FSRS-7 beats FSRS-6 by 0.031, and our old ladder by 0.094.',
    'The nightly refit only ships weights that beat the current ones on held-out reviews.': 'Nightly refits ship only if they beat the current weights.',
    'Calibrating difficulty: anchor the whole bank, not just tonight’s questions.': 'Calibrate difficulty against the whole bank, not one night.',
    'The proof rule: 80% sure of 70% success, two clean passes, then one unseen question.': 'Proven: 80% sure, two clean passes, one unseen question.',
    'In some practice rounds, Plux gives a wrong answer and the student has to catch the mistake.': 'Sometimes Plux answers wrong, and the student must catch it.',
    'Simulated: the proof rule catches more masters, but costs more questions and more wrong badges than the old rule.': 'Simulated: the proof rule catches more, but errs more too.',
    'A new question is a guess for about ten answers, then close to its true difficulty.': 'A new question’s difficulty settles after about ten answers.',
    'Answers too fast to be real don’t move ability or difficulty.': 'Answers too fast to be real are ignored.',
    'The semester view shows every course, its topics and what is proven, on one timeline.': 'One timeline shows every course, topic and proof.',
    'Change one input and the plan changes the right way, every time.': 'Change one input, and the plan changes the right way.',
    'Retrieval: large embeddings cut to 768 dimensions, plus word search.': 'Search uses 768-dimension embeddings plus word search.',
    'Safety rules that matter most are written in code, not left to the model.': 'The safety rules that matter most live in code.',
    'Plux has 15 tools. Each one asks code to act; none writes a plan.': '15 tools ask code to act; none of them writes a plan.',
    'Plux remembers across sessions, and the student can see, edit or erase any of it.': 'Plux remembers, and the student can see, edit or erase it.',
    'Plux speaks the student’s language in chat. Voice understands Hinglish commands.': 'Chat in the student’s language; voice understands Hinglish.',
    'An admin edit re-plans the affected students at once, and every edit is logged.': 'An admin edit re-plans affected students at once, logged.',
    'The time machine runs a student 60 days ahead on a copy, with no model calls.': 'The time machine runs a student 60 days ahead, on a copy.',
    'Goals are proven with mocks, interviews and projects, not only quizzes.': 'Goals are proven with mocks, interviews and projects too.',
    'The rooms page picks interviews, pitches and vivas for the student’s goal.': 'Rooms offer interviews, pitches and vivas for each goal.',
    'Students did better after longer gaps, so the guard refused weights that switch forgetting off.': 'The guard refused weights that switched forgetting off.',
    'Starting from what a student already knows beats every cold start.': 'Knowing what a student already knows beats a cold start.',
    'On a second dataset, the memory model again beats fixed review steps.': 'On a second dataset, the memory model wins again.',
}

BODIES = {}
AFTER = {}


def bar_rows(rows, mx, mn=0.0, dec=3, unit='', w=560):
    """Plain horizontal bars, labels in words, value at the end. rows: (label, explain, value, ours)."""
    out = ''
    for lab, ex, v, us in rows:
        pct = (v - mn) / (mx - mn) * 100
        out += (f'<div class="xb{" us" if us else ""}"><div class="xb-l"><b>{lab}</b><span>{ex}</span></div>'
                f'<div class="xb-t"><i style="width:{pct:.1f}%"></i></div><div class="xb-v">{v:.{dec}f}{unit}</div></div>')
    return f'<div class="xbars">{out}</div>'


# ── Proof, slide 1 of 2: what the rule is (Tech-2: "show what is 80%") ─────────
steps = [
    ('1', '80% sure', 'Plux keeps a running estimate of how likely the student is to know the skill. It must reach 80%.'),
    ('2', 'Two clean passes', 'Two different questions on the skill, both right, with no hints and no retries.'),
    ('3', 'One fresh question', 'A question the student has never seen, answered right with no help. Only then is the card Proven.'),
]
PROOF_RULE = (
    '<div class="row grow" style="gap:80px;align-items:center">'
    '<div class="steps">' + ''.join(f'<div class="step"><div class="step-n">{n}</div><div><div class="step-k">{k}</div><div class="step-d">{d}</div></div></div>' for n, k, d in steps) + '</div>'
    '<figure class="cs" style="flex:none"><div class="cs-name" style="color:#96c5f9">Proven</div><img src="assets/cards/states/proven.png" alt="" style="width:330px"></figure>'
    '</div>')

# ── Proof, slide 2 of 2: the evidence, every number explained ──────────────────
PROOF_EVIDENCE = (
    '<div class="row grow" style="gap:90px">'
    '<div class="col" style="flex:1;min-width:0"><div class="xq">Does a proof predict a later graded test?</div>'
    '<div class="xn">748 first-year programming students. Each rule scores how sure it is the student knows a topic; we check that against a separate test later. <b>0.5 is a coin flip, 1.0 is perfect.</b></div>'
    + bar_rows([('Plux proof rule', 'the three steps on the last slide', 0.636, True),
                ('Our first rule', 'a running score that had to pass 0.75', 0.571, False),
                ('70% right after 3 answers', 'the example bar in the problem statement', 0.558, False),
                ('Textbook rule', 'Bayesian Knowledge Tracing, the classic model', 0.554, False)], 0.66, 0.5) +
    '</div>'
    '<div class="col" style="flex:1;min-width:0"><div class="xq">Do badges hold up afterwards?</div>'
    '<div class="xn">Share of skills marked done where the student then got <b>fewer than half of the next 3 new questions right.</b> Lower is better.</div>'
    + bar_rows([('Databases · marked done at the end', '', 7.1, False), ('Databases · Plux proof', '', 3.3, True),
                ('Algebra · marked done at the end', '', 14.1, False), ('Algebra · Plux proof', '', 4.8, True),
                ('Programming · marked done at the end', '', 37.0, False), ('Programming · Plux proof', '', 23.4, True)], 40, 0, 1, '%') +
    '</div></div>')
BODIES['A skill counts as proven only after a fresh, unaided check.'] = PROOF_RULE
AFTER['A skill counts as proven only after a fresh, unaided check.'] = dict(
    title='Plux’s proof predicts a later test better than other rules.', body=PROOF_EVIDENCE, track='Mastery')

# ── Old → new, with what each thing is (Tech-2) ───────────────────────────────
on_rows = [
    ('When to review', 'Fixed ladder', 'review after set gaps, the same for everyone', '0.645', 'Memory model', 'predicts when this student will forget', '0.551',
     'Our ladder won in our own simulator, then came last on real data.'),
    ('Which question next', 'Old opener', 'a starting model borrowed from another dataset', '0.440', 'Ability model', 'learns the student’s level from the first answer', '0.429',
     'The opener’s hand-over to the ability model fired on 14 of 299,566 answers.'),
    ('How hard a new question is', 'Nightly reset', 're-guessed each new question from scratch every night', '0.475', 'Whole-bank anchor', 'keeps every question on one shared scale', '0.440',
     'The reset was erasing what each new question had learned.'),
]
orow = ''.join(f'''<div class="on-row"><div class="on-what">{w}</div>
  <div class="slate-strip"><div class="hand on-oldname">{a}<small>{ax}</small></div><div class="hand on-old">{av}</div></div>
  <div class="on-arr">{icon('arrow', 44, 2.5)}</div>
  <div class="paper-card on-new"><div class="pc-lab">{b}<small>{bx}</small></div><div class="on-newv">{bv}</div></div>
  <div class="on-why">{why}</div></div>''' for w, a, ax, av, b, bx, bv, why in on_rows)
BODIES['We replaced our own first ideas after testing them on real students.'] = (
    '<div class="col grow" style="gap:22px;justify-content:center">'
    '<div class="xn" style="max-width:1500px"><b>Prediction error</b> is how wrong a model’s guesses are about what a real student will do next (log loss). <b>Lower is better.</b> Each pair was tested on the same real answers.</div>'
    + orow + '</div>')

# ── Adobe's cases: personas in words, "semesters" not "terms", a standard before/after chart ──
P = [('search_trees', 'Mechanical student', 'aiming for software'), ('probability', 'Economics student', 'aiming for quant'), ('pitching', 'CS student', 'aiming to found a startup')]
cases = [('Weekly hours cut', 'the week', 'the week', 'the week'), ('No room for electives', 'semesters', 'semesters', 'semesters'),
         ('CGPA crosses the minor line', 'the minor', 'semesters', 'standing only'), ('A course moves semester', 'semesters', 'semesters', 'semesters'),
         ('A quiz goes badly', 'the week', 'the week', 'the week + a new card'), ('A quiz goes well', 'the week', 'the week', 'the week'),
         ('The goal changes', 'the plan', 'the plan', 'the plan'), ('An impossible edit', None, None, None)]
head = '<div class="cm-h"></div>' + ''.join(f'<div class="cm-h"><img src="assets/cards/chalk/{c}.webp" alt=""><b>{a}</b><span>{b}</span></div>' for c, a, b in P)
cells = ''
for name, *vals in cases:
    cells += f'<div class="cm-r">{name}</div>' + ''.join(
        f'<div class="cm-c ok">{icon("check", 22, 3)}<span>{v}</span></div>' if v else f'<div class="cm-c no">{icon("close", 22, 3)}<span>refused, names the rule</span></div>' for v in vals)
matrix = f'<div class="cmatrix">{head}{cells}</div>'
hours = [('Mechanical → software', '8 → 4 h', 479, 240), ('Economics → quant', '5 → 2 h', 300, 119), ('CS → startup', '8 → 4 h', 480, 240)]
hb = ''.join(f'''<div class="hb"><div class="hb-l"><b>{a}</b><span>hours {h}</span></div>
  <div class="hb-bars"><div class="hb-b before" style="width:{x / 500 * 100:.1f}%"><span>{x}</span></div><div class="hb-b after" style="width:{y / 500 * 100:.1f}%"><span>{y}</span></div></div></div>''' for a, h, x, y in hours)
BODIES['Across Adobe’s 8 test cases, the plan changed 21 times and refused the 3 it should have.'] = (
    '<div class="row grow" style="gap:80px;align-items:stretch">'
    f'<div style="flex:1.25;min-width:0">{matrix}<div class="xn" style="margin-top:14px">What moved in each run. 8 cases × 3 students = 24 runs: 21 re-planned, 3 correctly refused.</div></div>'
    f'<div class="col" style="flex:1;min-width:0;justify-content:center;gap:20px"><div class="xq">Case 1: the student cuts weekly hours</div>'
    f'<div class="legend"><i class="before"></i>planned minutes before <i class="after"></i>after</div>{hb}</div></div>')

# ── Today: the real screen, with three callouts (tech lead: "can't understand this") ──
def callout(n, x, y, txt):
    return f'<div class="co" style="left:{x}%;top:{y}%"><b>{n}</b></div>', f'<div class="co-t"><b>{n}</b><span>{txt}</span></div>'
cos = [callout('1', 27, 10, 'Where the student is on the path to their goal, and what comes next.'),
       callout('2', 58, 31, 'Tonight’s free time, read from the student’s week: 80 minutes from 7:40 pm.'),
       callout('3', 58, 66, 'The one next step. It fits, with 62 minutes to spare. One tap starts it.')]
BODIES['The Today page shows one next step and how it fits into tonight’s free time.'] = (
    '<div class="row grow" style="gap:56px;align-items:center">'
    '<div class="win anno" style="flex:none;width:1180px;position:relative">'
    '<div class="pane" style="aspect-ratio:1600/1080;overflow:hidden"><img src="assets/shots/board.png" alt="" style="width:100%;height:auto;margin-top:-6%;display:block"></div>'
    + ''.join(c[0] for c in cos) + '</div>'
    '<div class="col" style="gap:34px;flex:1;min-width:0">' + ''.join(c[1] for c in cos) + '</div></div>')

# ── Graph slide: same spacing both sides; the graph on the desk, numbers as bare rows ──
GRAPH_ROWS = [('node-tree', '4,577', 'skills across 7 goal graphs'), ('route', '88,578', 'typed links between them'), ('checked-doc', '17,147', 'questions, each tied to the skills it tests')]

# ── Closing: north star first, four plain numbers (tech lead: drop the extras) ──
CLOSE = ('<div class="col grow" style="justify-content:center;gap:60px">'
         '<div class="paper-card north"><img src="assets/brand/mascot.svg" alt="" class="north-m"><div><div class="pc-lab">Our north star</div>'
         '<div class="north-t">Every student knows their next step and can prove they’re getting there.</div>'
         '<div class="pc-foot">Measured as readiness gained per student per week.</div></div></div>'
         '<div class="close-stats">' + ''.join(f'<div><div class="cl-n">{n}</div><div class="cl-c">{c}</div></div>' for n, c in [
             ('17,147', 'practice questions, each tied to skills'), ('99%', 'of answer keys pass an independent check'),
             ('3.3%', 'of Plux proofs didn’t hold up on new questions'), ('169/169', 'plans keep every institute rule')]) +
         '</div></div>')

# ── Loop slide: Fork A's rings (labels on rings, cause → effect arrows, one callout per ring) ──
import fx_loop
BODIES['Plux updates one plan at four speeds, from every answer to every semester.'] = fx_loop.LOOP_BODY

# ── Arena in the main story (team: "why is Arena only in the appendix?") ──
ROOMS = [('timed_sets', 'Timed mocks', 'Real past papers, against the clock'),
         ('u_interview', 'Interviews and vivas', 'Scored point by point, quoting what the student said'),
         ('pitching', 'Pitch rooms', 'For founders: pitch, take questions, get marked'),
         ('q_market_making', 'Quant rounds', 'Mental-maths sprints and a market-making game')]
ARENA = ('<div class="row grow" style="gap:70px;align-items:center">'
         '<div class="win" style="flex:none;width:980px"><div class="pane"><img src="assets/shots/arena_ring.png" alt="" style="width:100%;display:block"></div></div>'
         '<div class="col" style="flex:1;min-width:0">'
         + ''.join(f'<div class="room"><img src="assets/cards/skills/{c}.webp" alt=""><div><b>{t}</b><span>{d}</span></div></div>' for c, t, d in ROOMS) +
         '<div class="room-foot">Every room feeds the same proof rule as practice.</div></div></div>')
AFTER['Plux’s proof predicts a later test better than other rules.'] = dict(
    title='Arena tests the goal itself: mocks, vivas and pitches.', body=ARENA, track='Product')

# ── Team: A46 (the team's proof-ladder figure) replaces the main skill-card slide ──
from components import fig as _fig
BODIES['A skill card stays chalk until the student proves the skill, then it turns to colour.'] = (
    '<div class="row grow" style="align-items:center;justify-content:center">' + _fig('cdLadderLoop', 'width:1560px') + '</div>')
TITLES['A skill card stays chalk until the student proves the skill, then it turns to colour.'] = 'A proof can get stronger. It can also lapse.'

# ── Team: A53 (goals proven beyond quizzes) goes with Arena ──
A53 = [('timed_sets', 'Timed mocks', 'Including a real mid-semester past paper'), ('q_market_making', 'Quant test and interview', 'Plus a mental-maths sprint and a market-making game'),
       ('h_gate_cs', 'GATE mock', 'A draft mock on the same proof rules'), ('u_interview', 'Talk rooms', 'Interview, viva and role play, scored point by point, quoting the student'),
       ('design_critique', 'Studio rooms', 'A spreadsheet, a design canvas with 5 planted flaws, a pitch room')]
AFTER['Plux’s proof predicts a later test better than other rules.']['body'] = (
    '<div class="row grow" style="gap:64px;align-items:center">'
    '<div class="win" style="flex:none;width:900px"><div class="pane"><img src="assets/shots/arena_ring.png" alt="" style="width:100%;display:block"></div></div>'
    '<div class="col" style="flex:1;min-width:0">'
    + ''.join(f'<div class="room"><img src="assets/cards/skills/{c}.webp" alt=""><div><b>{t}</b><span>{d}</span></div></div>' for c, t, d in A53) +
    '<div class="room-foot">Every room feeds the same proof rule as practice.</div></div></div>')

# ── Next era: Fork B's Dawn bodies ──
import fx_next
BODIES['Three things Plux still gets wrong, and what we do about each.'] = fx_next.NEXT_BODY
CLOSE = fx_next.CLOSE_BODY

# ── Slide 4 (teammate's fix): 64 of 92 survey respondents dropped a study plan ──
TITLES['Two in three students dropped a study plan.'] = '64 of 92 survey respondents dropped a study plan.'
_b = ''
for i in range(92):
    x, y = 8 + (i % 23) * 41, 8 + (i // 23) * 52
    _b += f'<rect class="ck" x="{x}" y="{y}" width="30" height="40" rx="4"/>'
    if i < 64: _b += f'<path class="ck-x" d="M{x-3} {y-2}L{x+33} {y+42}M{x+33} {y-1}L{x-2} {y+41}"/>'
BODIES['Two in three students dropped a study plan.'] = (
    '<div class="row grow" style="gap:90px;align-items:center"><div class="col" style="gap:26px">'
    f'<svg class="chalk" viewBox="0 0 950 216" width="950">{_b}</svg>'
    '<div class="row" style="gap:64px;margin-top:10px"><div><div class="hand n-hand amber-chalk">64</div><div class="hand cap-hand">of 92 dropped a plan</div></div>'
    '<div><div class="hand n-hand">21</div><div class="hand cap-hand">of 30 we interviewed, too</div></div></div></div>'
    '<div class="col" style="flex:1;gap:22px"><div class="hand quote-hand">“I’m hoping<br>for the best.”</div>'
    '<div class="cap-chalk">Third-year student, on placement prep</div></div></div>')
