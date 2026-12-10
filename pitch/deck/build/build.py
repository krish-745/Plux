"""Builds deck/deck.html: 16 main slides + appendix. Numbers come from deck/research/facts.md only.
Run: python3 build/build.py  (from deck/)."""
import json, html, os, re

OUT = os.environ.get('DECK_OUT') or os.path.join(os.path.dirname(__file__), '..', 'deck.html')
slides = []
RUBRIC = ['Data', 'Personalisation', 'Adaptation', 'Mastery', 'Experience', 'Engineering', 'Product']

def J(o): return html.escape(json.dumps(o), quote=True)
def chart(kind, spec, style=''): return f'<div class="chart" data-kind="{kind}" data-spec="{J(spec)}" style="{style}"></div>'
def card(name, chalk=False, h=300, extra=''):
    d = 'chalk' if chalk else 'skills'
    return f'<img class="{"chalk" if chalk else "creature"}" src="assets/cards/{d}/{name}.webp" style="height:{h}px;{extra}" alt="">'
import sys as _s0; _s0.path.insert(0, os.path.dirname(__file__))
import samples as SMP
import fixes as FX
import v3 as V3  # v3 lanes: build/v3/<lane>.py override bodies and titles by the final title
# the approved samples: bodies, product icons, the product's top nav
def tracker(on): return SMP.topnav(on)
ERA = 'then'   # then = chalk on slate · now = the Night desk · next = horizon
import sys as _sys; _sys.path.insert(0, os.path.dirname(__file__))
from components import glass, oldnew, swap, cardflip, cardpair, mascot, chip, statrow, shot, ck_svg, ck_node, ck_line, ck_label, fig  # noqa: E402
def window(label, note, style='', img=None, crop='top left', zoom=1.0, box=None, video=None):
    """Product window. img='assets/shots/x.png' (2x capture) replaces the slot once it exists.
    box=(x0, y0, x1, y1) in capture pixels keeps that region in view; a matching .mp4 plays as a loop."""
    return shot(img or '', label, note, crop, zoom, style, box=box, video=video)

def slide(body, title=None, kicker=None, src='', cls='', track=None, sub=None, appx=None, key=None):
    after = None
    if key and not title:   # untitled slides (cover, thesis) take v3 overrides by a stable key such as '@cover'
        if key in V3.BODIES: body = V3.BODIES[key]
        if key in V3.CLS: cls = cls + ' ' + V3.CLS[key]
    if title in SMP.BODIES and not appx:   # the approved sample layout replaces the old body
        body = re.sub(r'<canvas class="ascii-icon"[^>]*></canvas>', '', SMP.BODIES[title]); sub = None
    if title in FX.BODIES and not appx: body = FX.BODIES[title]; sub = None
    if title in FX.AFTER and not appx: after = FX.AFTER[title]
    title = FX.TITLES.get(title, title)
    if title in V3.SKIP: return
    if title in V3.BODIES: body = V3.BODIES[title]; sub = None
    if title in V3.CLS: cls = cls + ' ' + V3.CLS[title]
    if title in V3.TRACK: track = V3.TRACK[title]
    v3after = V3.AFTER.get(title, [])
    title = V3.TITLES.get(title, title)
    n = len(slides) + 1
    head = ''
    if kicker or title:
        k = f'<div class="kicker">{kicker}</div>' if kicker else ''
        t = f'<h1>{title}</h1>' if title else ''
        s = f'<p class="sub">{sub}</p>' if sub else ''
        head = f'<header class="head">{k}{t}{s}</header>'
    tr = tracker(track) if track else ''
    pg = f'A{appx}' if appx else str(n)
    src = ''  # data-lead hygiene rule: no source lines, file paths, versions or dates on slides
    foot = (f'<footer class="foot"><span class="src"></span>'
            f'<span class="pg"><span class="mark"><span class="lk"><img src="assets/brand/mascot-tight.svg" alt=""><img src="assets/brand/wordmark-tight.svg" alt="plux"></span></span><span>{pg}</span></span></footer>')
    era = 'now' if appx else ERA
    trail = '' if appx else '<span class="trail">' + ''.join(f'<i class="{"on" if e == era else ""}">{e.title()}</i>' for e in ('then', 'now', 'next')) + '</span>'
    track = track or ('Appendix' if appx else ('Problem' if ERA == 'then' else None))   # start and appendix get their own nav item
    nav = '' if 'opener' in cls else SMP.topnav(track)
    foot = f'<footer class="foot">{nav}<span class="mark"><span class="lk"><img src="assets/brand/mascot-tight.svg" alt=""><img src="assets/brand/wordmark-tight.svg" alt="plux"></span><small>{pg}</small></span></footer>'
    slides.append(f'<section class="slide era-{era} {cls}" data-n="{pg}" data-era="{era}" __PULL__>{head}<div class="body">{body}</div>{foot}</section>')
    if after: slide(after['body'], title=after['title'], track=after.get('track'))
    for a in v3after: slide(a['body'], title=a['title'], track=a.get('track'), cls=a.get('cls', ''), appx=(next(A) if a.get('appx') else None))

def tile(inner, cls='', style=''): return f'<div class="tile {cls}" style="{style}">{inner}</div>'
def stat(num, cap, cls='mid', unit=''):
    u = f'<span class="unit">{unit}</span>' if unit else ''
    return f'<div class="{cls}">{num}{u}</div><div class="cap">{cap}</div>'
def table(head, rows, us=None, right=()):
    th = ''.join(f'<th class="{"r" if i in right else ""}">{h}</th>' for i, h in enumerate(head))
    tr = ''
    for ri, r in enumerate(rows):
        tds = ''.join(f'<td class="{"r" if i in right else ""}">{c}</td>' for i, c in enumerate(r))
        tr += f'<tr class="{"us" if us is not None and ri in (us if isinstance(us, (list, tuple, set)) else [us]) else ""}">{tds}</tr>'
    return f'<table class="t"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'

def test_rows(rows):  # one headline test per data level: level · test · bar · pct · count
    h = ''
    for lvl, lab, v, pct, cnt in rows:
        h += (f'<div class="faint" style="font-size:24px;letter-spacing:.04em">{lvl}</div>'
              f'<div style="font-size:32px">{lab}</div>'
              f'<div style="height:30px;background:var(--line);border-radius:6px;overflow:hidden"><div style="height:100%;width:{v}%;background:var(--paper);opacity:.85"></div></div>'
              f'<div style="font-size:44px;font-weight:700;font-variant-numeric:tabular-nums">{pct}</div>'
              f'<div class="faint" style="font-size:24px;text-align:right;font-variant-numeric:tabular-nums">{cnt}</div>')
    return f'<div style="display:grid;grid-template-columns:auto auto 1fr auto auto;column-gap:36px;row-gap:44px;align-items:center;margin:auto 0">{h}</div>'
def _box(x, y, w, h, txt, cls='ck', tcls='ckt'):
    return (f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="14"/>'
            f'<text class="{tcls}" x="{x + w/2}" y="{y + h/2 + 9}" text-anchor="middle">{txt}</text>')
def _graph():
    o = ['<svg class="chalkboard" viewBox="0 0 1000 600" preserveAspectRatio="xMidYMid meet">']
    # each row: course (topic inside) -> skill -> goal, weighted
    chips = [('Data Structures', 'Hashing', 'Hash maps', 1.0, True), ('Databases', 'Joins', 'SQL joins', 0.7, False),
             ('Operating Systems', 'CPU scheduling', 'Process scheduling', 0.4, False), ('Theory of Computation', 'Regular languages', 'Regular expressions', 0.2, False)]
    o.append('<text class="ckl" x="30" y="44">course · topic</text><text class="ckl" x="410" y="44">skill</text>')
    gx, gy = 875, 300
    for i, (course, topic, txt, w, lit) in enumerate(chips):
        y = 60 + i * 135
        o.append(f'<rect class="ck" x="30" y="{y}" width="300" height="70" rx="14"/>'
                 f'<text class="ckt" x="180" y="{y + 32}" text-anchor="middle">{course}</text>'
                 f'<text class="ckl" x="180" y="{y + 58}" text-anchor="middle">{topic}</text>')
        o.append(f'<line class="ck-soft" x1="330" y1="{y + 35}" x2="410" y2="{y + 35}"/>')
        o.append(f'<line class="ck-need" x1="725" y1="{y + 35}" x2="{gx - 95}" y2="{gy}" style="stroke-width:{1 + w * 9:.1f}px"/>')
        o.append(f'<text class="ckw" x="698" y="{y + 44}" text-anchor="middle">{w:.1f}</text>')
        o.append(_box(410, y, 260, 70, txt, 'ck-lit' if lit else 'ck'))
    o.append(f'<circle class="ck-mark" cx="{gx}" cy="{gy}" r="95"/>'
             f'<text class="ckt big" x="{gx}" y="{gy - 4}" text-anchor="middle">Software</text>'
             f'<text class="ckt big" x="{gx}" y="{gy + 34}" text-anchor="middle">engineer</text>'
             f'<text class="ckl" x="{gx}" y="{gy + 130}" text-anchor="middle">goal · needs, weighted</text>')
    o.append('</svg>')
    return ''.join(o)
GRAPH_SVG = _graph()
def _ladder():  # L1 > L2 > L3 as one real branch of the CS graph, count per level on the left
    o = ['<svg class="chalkboard" viewBox="0 0 600 600" preserveAspectRatio="xMidYMid meet">'
         '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
         '<path d="M0 0L10 5L0 10z" fill="var(--chalk-soft)"/></marker>'
         '<marker id="arrg" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
         '<path d="M0 0L10 5L0 10z" fill="var(--good)"/></marker></defs>']
    rows = [(60, '29', 'L1 · areas'), (268, '473', 'L2 · topics'), (476, '4,577', 'L3 · skills')]
    for y, n, lab in rows:
        o.append(f'<text class="ckt" x="10" y="{y + 40}" style="font-size:54px;font-variation-settings:\'wght\' 700">{n}</text>'
                 f'<text class="ckl" x="12" y="{y + 76}">{lab}</text>')
    def node(cx, y, w, txt, lit=False):
        return _box(cx - w / 2, y, w, 64, txt, 'ck-lit' if lit else 'ck')
    def edge(x1, y1, x2, y2, lit=False):
        st = 'stroke:var(--good);stroke-width:3px' if lit else ''
        return f'<line class="ck-soft" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2 - 4}" style="{st}" marker-end="url(#{"arrg" if lit else "arr"})"/>'
    o.append(node(400, 60, 150, 'DSA', True))
    for cx, txt in [(262, 'Graphs'), (400, 'Hashing'), (538, 'Trees')]:
        o.append(edge(400, 124, cx, 268, txt == 'Hashing'))
        o.append(node(cx, 268, 116, txt, txt == 'Hashing'))
    o.append('<text class="ckl" x="538" y="362" text-anchor="middle">+10 more</text>')
    for cx, txt in [(315, 'Hash maps'), (490, 'Rolling hash')]:
        o.append(edge(400, 332, cx, 476, txt == 'Hash maps'))
        o.append(node(cx, 476, 165, txt, txt == 'Hash maps'))
    o.append('<text class="ckl" x="490" y="570" text-anchor="middle">+1 more</text>')
    o.append('</svg>')
    return ''.join(o)
LADDER_SVG = _ladder()


SURVEY = 'Survey of 92 students at the institute, Dec 2026 · 30 interviews'
ENG_REP = 'DBE-KT22, 1,261 real students · team experiment report (raw data licensed, not redistributable)'
from diagrams import engine_svg, loop_svg, transcript_svg, agent_svg, planner_svg, split_svg, lapse_svg, boundary_svg, MASCOT

def section(word, line):  # section opener: the mascot large on the left, one word on the right
    slide(f'''<div class="row grow" style="align-items:center;gap:120px;padding-left:60px">
  {mascot(560, 'center')}
  <div class="col" style="gap:24px"><div class="display" style="font-size:220px;line-height:.9;letter-spacing:-0.04em">{word}</div>
  <div class="soft" style="font-size:40px">{line}</div></div></div>''', cls='opener deep')

# ───────────────────────────────── THEN ─────────────────────────────────
slide(f'''<div class="col center grow" style="gap:48px">
  <div class="row" style="align-items:center;gap:56px"><img src="assets/brand/mascot.svg" style="height:300px" alt=""><img src="assets/brand/wordmark.svg" style="height:250px" alt="plux"></div>
  <div class="soft" style="font-size:30px">Team 5709 · Adobe · Inter IIT</div></div>''', cls='opener', key='@cover')


slide(f'''<div class="row grow" style="gap:var(--gap)">
  {''.join(tile(f'<div class="col center" style="flex:1;justify-content:center">{card(c, chalk=True, h=330)}</div><div class="label" style="margin:0">{pid} · synthetic profile</div><div class="display hand" style="font-size:54px;margin-top:6px;font-family:Virgil">{a} <span class="faint">→</span> <span style="color:#d8a25e">{b}</span></div>', 'bare', 'flex:1;align-items:center;text-align:center') for c, pid, a, b in [
    ('search_trees', 'N01', 'Mechanical', 'software'), ('probability', 'C011', 'Economics', 'quant'), ('pitching', 'S037', 'CS', 'founder')])}
</div>''', title='Each of these students wants something their branch doesn’t teach.',
      src='Synthetic profiles from the eval set (169 profiles, all labelled synthetic)')

slide(f'''<div class="row grow" style="gap:80px;align-items:center">
  <div style="flex:1.5">{tile(fig('figJourney', 'width:860px'), '', 'padding:24px')}</div>
  <div class="col" style="flex:1;gap:40px">
    <div class="quote">I’m hoping for the best.</div><div class="who">Third-year student, on placement prep</div>
    <div class="note faint" style="margin-top:20px">Of the 30 we interviewed, 27 had made a plan. 21 dropped it.</div></div>
</div>''', title='Two in three students dropped a study plan.', src=SURVEY + ' · coded interview records')

slide(f'''<div class="row grow" style="gap:90px">
  <div style="flex:1.6">{tile(fig('figWaffles', 'width:760px'), 'bare', '')}</div>
  <div class="col" style="flex:1;justify-content:center;gap:28px">
    <div class="label faint" style="font-size:22px">What none of them knows</div>
    {''.join(f'<div class="display" style="font-size:40px"><span class="strike">{x}</span></div>' for x in ['Your credit cap', 'Your electives', 'Your past papers', 'Whether you learned it'])}
  </div></div>''', title='Students patch plans together from AI chat, YouTube and seniors’ notes; none of it knows the institute.',
      src=SURVEY + ' · students using each tool, of 92')

# the marksheet thesis slide ('@thesis', build/v3/opn.py) is out of the talk: the rivals slide leads into the four speeds

# ───────────────────────────────── NOW ─────────────────────────────────
ERA = 'now'
slide(f'''<div class="row grow" style="gap:var(--gap)">
  {tile(engine_svg(), 'board', 'flex:0 0 640px;padding:20px')}
  <div class="loops" style="flex:1"><div class="tile lp"><div class="k" style="color:var(--amber)">Every answer<small>seconds</small></div><div class="d">Ignores answers too fast to be real, updates ability and mastery, then picks the next question at about a 70% chance of success.</div><div class="n" style="color:var(--amber)">70%<small>target chance</small></div></div><div class="tile lp"><div class="k" style="color:var(--good)">Every proof<small>days</small></div><div class="d">Proven needs 80% confidence, two unaided passes and one fresh question. The memory model schedules reviews; two misses send a skill back to practice.</div><div class="n" style="color:var(--good)">3.3%<small>badges that didn’t hold up</small></div></div><div class="tile lp"><div class="k" style="color:var(--paper)">Every week<small>the calendar</small></div><div class="d">Splits free time between coursework and the student’s goal, and re-plans when hours, goals or courses change.</div><div class="n" style="color:var(--paper)">29 → 21<small>sessions when hours fell 8 → 4</small></div></div><div class="tile lp"><div class="k" style="color:var(--soft)">Every semester<small>the courses</small></div><div class="d">A solver picks courses that pass every institute rule, and a separate verifier checks each plan.</div><div class="n" style="color:var(--soft)">169/169<small>plans pass every rule</small></div></div></div></div>''', title='Plux updates one plan at four speeds, from every answer to every semester.',
      sub='Every night it also re-checks question difficulty, and refits the memory model only if the refit passes three checks')

slide(f'''<div class="row grow prod">{window('Today page', 'Real product, 2×.', 'flex:1', img='assets/shots/board.png', box=(500, 190, 2870, 1150))}</div>''',
      title='The Today page shows one next step and how it fits into tonight’s free time.', track='Experience')

slide(f'''<div class="row grow prod">{window('Skill cards', 'Real product, 2×.', 'flex:1', img='assets/shots/cards.png', box=(180, 380, 2300, 1380))}</div>''',
      title='A skill card stays chalk until the student proves the skill, then it turns to colour.', track='Mastery')

PIPE9 = '<div class="row" style="gap:18px;align-items:center;padding:8px 0;border-top:1px solid var(--chalk-faint)"><span style="flex:none;width:36px;height:36px;border-radius:50%;border:2px solid var(--chalk);display:grid;place-items:center;font-weight:700;font-size:19px;color:var(--chalk)">1</span><div style="min-width:0"><div style="font-size:24px;font-weight:680;color:var(--chalk)">Upload</div><div style="font-size:19px;color:var(--chalk-soft);line-height:1.25">PDF or photo, up to 15 MB</div></div></div><div class="row" style="gap:18px;align-items:center;padding:8px 0;border-top:1px solid var(--chalk-faint)"><span style="flex:none;width:36px;height:36px;border-radius:50%;border:2px solid var(--chalk);display:grid;place-items:center;font-weight:700;font-size:19px;color:var(--chalk)">2</span><div style="min-width:0"><div style="font-size:24px;font-weight:680;color:var(--chalk)">Read <img src="assets/brand/mascot.svg" style="height:30px;vertical-align:-4px;margin-left:6px" alt=""></div><div style="font-size:19px;color:var(--chalk-soft);line-height:1.25">The model copies only what is printed</div></div></div><div class="row" style="gap:18px;align-items:center;padding:8px 0;border-top:1px solid var(--chalk-faint)"><span style="flex:none;width:36px;height:36px;border-radius:50%;border:2px solid var(--chalk);display:grid;place-items:center;font-weight:700;font-size:19px;color:var(--chalk)">3</span><div style="min-width:0"><div style="font-size:24px;font-weight:680;color:var(--chalk)">Match</div><div style="font-size:19px;color:var(--chalk-soft);line-height:1.25">Code checks every row against the catalogue and flags unsure ones</div></div></div><div class="row" style="gap:18px;align-items:center;padding:8px 0;border-top:1px solid var(--chalk-faint)"><span style="flex:none;width:36px;height:36px;border-radius:50%;border:2px solid var(--chalk);display:grid;place-items:center;font-weight:700;font-size:19px;color:var(--chalk)">4</span><div style="min-width:0"><div style="font-size:24px;font-weight:680;color:var(--chalk)">Confirm</div><div style="font-size:19px;color:var(--chalk-soft);line-height:1.25">The student fixes or accepts each row</div></div></div><div class="row" style="gap:18px;align-items:center;padding:8px 0;border-top:1px solid var(--chalk-faint)"><span style="flex:none;width:36px;height:36px;border-radius:50%;border:2px solid var(--good);display:grid;place-items:center;font-weight:700;font-size:19px;color:var(--good)">5</span><div style="min-width:0"><div style="font-size:24px;font-weight:680;color:var(--chalk)">Save</div><div style="font-size:19px;color:var(--chalk-soft);line-height:1.25">Only confirmed rows are kept. The file is never stored</div></div></div>'
slide(f'''<div class="row grow" style="gap:var(--gap)">
  {window('Transcript check', 'Real product, 2×.', 'flex:1.55', img='assets/shots/transcript_confirm.png', box=(880, 226, 2460, 1370))}
  <div class="col" style="flex:1;gap:var(--gap);min-width:0">
    {tile(PIPE9, 'board', 'flex:1;padding:14px 26px;justify-content:center')}
    <div class="row" style="gap:var(--gap)">{tile(stat('0', 'transcript files kept', 'mid amber-t'), style='flex:1;padding:24px 28px')}{tile(stat('100%', 'of fields read right on clean, made-up transcripts', 'mid'), style='flex:1;padding:24px 28px')}</div>
  </div></div>''', title='Plux starts from the student’s real transcript, and the student confirms it.', track='Personalisation')

slide(f'''<div class="row grow" style="gap:var(--gap)">
  {tile(f"""<div class="label">How a goal reaches a skill · an example</div>{GRAPH_SVG}""", 'board', 'flex:1.5')}
  {tile(f"""<div class="label">The whole graph, level by level · one branch shown</div>{LADDER_SVG}""", 'board', 'flex:1')}</div>''', title='From a goal to a single skill, every link is weighted and traceable.', track='Data',
      src='seed_data/kg, 7 graphs · goal links take 4 weights; CS alone has 187 / 666 / 337 / 527')

slide(f'''<div class="col grow">{tile(test_rows([('Correctness', 'Answer key passes an independent check', 99.0, '99.0%', '16,973 of 17,147'), ('Coverage', 'Goal skills with practice questions', 98.1, '98.1%', '1,727 of 1,760'), ('Grounding', 'Notes cite a real page', 99.95, '&gt;99.9%', '7,051 of 7,052'), ('Reading', 'Words read right from scanned notes', 97.5, '97.5%', '25 pages'), ('Retrieval', 'Right skill found in top 5', 90.5, '90.5%', '42 queries')]) + '<div class="note" style="margin-top:auto;padding-top:22px;border-top:1px solid var(--line)">Five of 21 tests shown. All 21 are in the appendix.</div>', style='flex:1')}</div>''', title='We check every answer key and every note before a student sees them.', track='Data')

slide(f'''<div class="row grow" style="gap:var(--gap)">
  {tile(f"""<div class="label">Predicts a later graded test · 748 students · 0.5 = chance</div><div style="flex:1;margin-top:18px">{chart('hbar', {'rows': [{'label': 'Plux proof rule', 'value': 0.636, 'us': True}, {'label': 'Our old score rule', 'value': 0.571}, {'label': '70% right after 3 answers', 'value': 0.558}, {'label': 'Textbook rule', 'value': 0.554}], 'min': 0.5, 'max': 0.66, 'dec': 3, 'labelW': 340, 'barH': 84, 'gap': 44}, 'height:100%')}</div>""", style='flex:1')}
  {tile(f"""<div class="label">Badges that didn’t hold up on the next three new questions</div><div style="flex:1;margin-top:18px">{chart('hbar', {'rows': [{'label': 'Databases · finished work', 'value': 7.1}, {'label': 'Databases · Plux proof', 'value': 3.3, 'us': True}, {'label': 'Algebra · finished work', 'value': 14.1}, {'label': 'Algebra · Plux proof', 'value': 4.8, 'us': True}, {'label': 'Programming · finished work', 'value': 37.0}, {'label': 'Programming · Plux proof', 'value': 23.4, 'us': True}], 'max': 40, 'dec': 1, 'unit': '%', 'labelW': 330, 'barH': 50, 'gap': 16}, 'height:100%')}</div>""", style='flex:1.3')}
  </div>''', title='A skill counts as proven only after a fresh, unaided check.', track='Mastery',
      sub='80% sure, two clean passes on different question types, then one fresh question with no hints')

slide(f'''<div class="col grow"><div class="label faint" style="font-size:22px;margin-bottom:18px">Prediction error on real student answers · lower is better</div><div class="row grow" style="gap:var(--gap)">{tile('<div class="label">Review schedule</div><div style="margin-top:auto"><div class="faint" style="font-size:24px">Fixed ladder</div><div class="faint" style="font-size:72px;font-weight:700;line-height:1.05;text-decoration:line-through;text-decoration-thickness:4px">0.645</div><div class="amber-t" style="font-size:44px;line-height:1;margin:14px 0 18px">↓</div><div class="amber-t" style="font-size:24px">Memory model</div><div class="big amber-t">0.551</div></div><div class="note" style="margin-top:28px;padding-top:22px;border-top:1px solid var(--line)">Our ladder won in our own simulator, then came last on real data.</div>', style='flex:1')}{tile('<div class="label">Next-question picker</div><div style="margin-top:auto"><div class="faint" style="font-size:24px">Old opener</div><div class="faint" style="font-size:72px;font-weight:700;line-height:1.05;text-decoration:line-through;text-decoration-thickness:4px">0.440</div><div class="amber-t" style="font-size:44px;line-height:1;margin:14px 0 18px">↓</div><div class="amber-t" style="font-size:24px">Ability model</div><div class="big amber-t">0.429</div></div><div class="note" style="margin-top:28px;padding-top:22px;border-top:1px solid var(--line)">Its hand-over fired on 14 of 299,566 answers. We removed it.</div>', style='flex:1')}{tile('<div class="label">New-question difficulty</div><div style="margin-top:auto"><div class="faint" style="font-size:24px">Nightly reset</div><div class="faint" style="font-size:72px;font-weight:700;line-height:1.05;text-decoration:line-through;text-decoration-thickness:4px">0.475</div><div class="amber-t" style="font-size:44px;line-height:1;margin:14px 0 18px">↓</div><div class="amber-t" style="font-size:24px">Whole-bank anchor</div><div class="big amber-t">0.440</div></div><div class="note" style="margin-top:28px;padding-top:22px;border-top:1px solid var(--line)">The reset was erasing what each new question had learned.</div>', style='flex:1')}</div></div>''', title='We replaced our own first ideas after testing them on real students.', track='Mastery')

rules = ['Credit cap 28', 'Contact hours 32', 'Prerequisites first', 'Offered this semester', 'One course per slot', 'Programme core', 'Open-elective slots', 'No mutual exclusions', 'Your own requests']
slide(f'''<div class="row grow" style="gap:var(--gap);align-items:stretch">
  {tile(fig('crPlanner', 'width:1150px'), '', 'flex:none;padding:20px 22px')}
  <div class="col" style="flex:1;gap:10px;justify-content:center;padding-left:20px">{card('scheduling', h=130)}<div class="hero amber-t" style="font-size:170px">169<span class="faint" style="font-size:.5em">/169</span></div>
    <div class="note" style="font-size:28px">plans pass every institute rule.<br>Longest solve: 1.6 s.</div>
    <div class="note faint">Ask for something impossible and it names the rule, then offers the nearest valid plan.</div></div>
  </div>''', title='Every plan follows every institute rule, then splits the week’s remaining time between coursework and the student’s goal.', track='Personalisation',
      src='prototype_1_3/SEMESTER_PLANNER_DIFF.md · OR-Tools CP-SAT, seed 0 · 169 synthetic students')

cases = [('Weekly hours cut', '8 → 4 h', '5 → 2 h', '8 → 4 h'), ('No elective headroom', 'Sem 4, 5, 7 shift', 'Sem 7 swap', 'Sem 4, 5, 7 shift'),
         ('CGPA crosses minor line', 'Minor joins Sem 4', 'Sem 6–8 change', 'Standing only'), ('Course moves semester', 'Sem 7 re-plans', 'Moves to Sem 8', 'Sem 6 re-plans'),
         ('Quiz goes badly', 'Week changes', 'Week changes', 'Week + new card'), ('Quiz goes well', 'Week changes', 'Week changes', 'Week changes'),
         ('Goal changes', 'SDE → AI', 'Quant → finance', 'Founder → SDE'), ('Impossible edit', None, None, None)]
grid = '<div class="mgrid"><div></div>' + ''.join(f'<div class="mh">{card(c, False, 74)}<span>{p}</span></div>' for c, p in [('search_trees', 'N01 · Mech → SDE'), ('probability', 'C011 · Econ → quant'), ('pitching', 'S037 · CS → founder')])
for name, *vals in cases:
    grid += f'<div class="mr">{name}</div>' + ''.join(f'<div class="mc on">{v}</div>' if v else '<div class="mc no">Refused · names the rule</div>' for v in vals)
grid += '</div>'
slide(f'''<div class="row grow" style="gap:var(--gap)">
  {tile(fig('alCasesStrip', 'width:820px'), '', 'flex:1.05;padding:26px')}
  {tile(fig('alHoursDumbbell', 'width:780px'), '', 'flex:1;padding:26px;justify-content:center')}
</div>''', title='Across Adobe’s 8 test cases, the plan changed 21 times and refused the 3 it should have.', track='Adaptation',
      src='Adobe’s 8 evaluation cases × 3 synthetic students · API before → after, demo contract §4')

slide(f'''<div class="row grow" style="gap:var(--gap)">
  {window('Plux chat', 'Real product, 2×.', 'flex:1', img='assets/shots/chat_change.png', box=(0, 0, 2200, 1400))}
  <div class="col" style="flex:none;width:600px;gap:var(--gap)">
    {tile(fig('stArch', 'width:100%'), '', 'flex:1;padding:18px;justify-content:center')}
    {tile(stat('97/100', 'false prerequisite claims caught by the claim check. 1 of 200 good sentences blocked.', 'mid amber-t'), style='padding:24px 28px')}
  </div></div>''', title='The agent proposes, code checks, and the student decides.', track='Engineering')

bento = f'''<div class="bento" style="grid-template-columns:1.25fr 1fr 1fr;grid-template-rows:1fr 1fr">
  {tile('<div class="label">Cost per real agent turn</div>' + stat('$0.0052', '88 real turns cost $0.46 in total.', 'big amber-t'), '', 'grid-row:span 2;justify-content:space-between')}
  {tile(stat('3.7', 'seconds for an average real turn. p95 7.1 s.', unit='s'))}
  {tile(stat('Same', 'plan, byte for byte, on every re-run.'))}
  {tile(stat('20/20', 'side questions answered or declined, then back to the plan. 0 invented.'))}
  {tile(stat('0', 'GPUs. One docker compose up. Postgres is the only store.'))}
</div>'''
slide(bento, title='Plux runs on one laptop, costs half a cent a turn, and gives the same plan every time.', track='Engineering',
      src='evals/tool_rounds (88 real turns) · evals/out/side_questions.json · cost_latency.json')

# ───────────────────────────────── NEXT ─────────────────────────────────
ERA = 'next'
slide(f'''<div class="row grow" style="gap:var(--gap)">
  {''.join(tile(f'<div class="label">{k}</div><div class="display" style="font-size:44px;line-height:1.1">{t}</div><div class="mid" style="margin-top:34px;font-size:72px">{n}</div><div class="note faint" style="margin-top:8px">{nc}</div><div class="cap" style="padding-top:26px;border-top:1px solid var(--line)"><span class="amber-t">Fix · </span>{fx}</div>', style='flex:1') for k, t, n, nc, fx in [
    ('Cold start', 'Day one is a guess.', '0.539', 'picker log loss before any answer, vs 0.540 for chance', 'a short placement check before the first plan'),
    ('Forgetting', 'Some students barely forget.', '0.551', 'FSRS-7 vs 0.544 for a flat guess on the public set', 'the nightly guard refused weights that switch forgetting off'),
    ('Transcripts', 'Blurry photos break reading.', '27.5%', 'fields read right on a heavily blurred photo', 'ask for a re-take instead of guessing')])}
</div>''', title='Three things Plux still gets wrong, and what we do about each.', src='IRT and FSRS-7 experiment reports · evals/t205 OCR results')

snap = f'''<div class="bento" style="grid-template-columns:repeat(4,1fr);grid-template-rows:1fr 1.25fr 1fr">
  {tile(stat('17,147', 'questions', 'mid'))}{tile(stat('99%', 'answer keys checked', 'mid'))}{tile(stat('3.3%', 'badges that didn’t hold up', 'mid amber-t'))}{tile(stat('169/169', 'plans pass every rule', 'mid'))}
  <div class="tile amber" style="grid-column:span 4;flex-direction:row;align-items:center;gap:50px;padding:30px 60px">{mascot(200, '', 'flex:none')}<div><div class="display" style="font-size:54px;line-height:1.1;max-width:1350px">Every student knows their next step and can prove they’re getting there.</div><div class="cap" style="margin-top:18px;font-size:24px">North-star measure · readiness gained per student per week</div></div></div>
  {tile(stat('21 + 3', 'Adobe cases re-planned + rightly refused', 'mid'))}{tile(stat('$0.0052', 'per agent turn', 'mid'))}
  {tile(f'<div class="row" style="gap:16px;flex:1;align-items:center;justify-content:center;flex-wrap:nowrap">{card("search_trees", False, 170)}{card("probability", False, 170)}{card("pitching", False, 170)}</div>', style='grid-column:span 2;padding:14px 20px')}
</div>'''
slide(FX.CLOSE, src='Every figure on this page appears earlier in the deck, with its source')
slide('<div></div>', title='Plux plans the week, proves each skill and explains every change.')   # body: build/v3/bnt.py
slide('<div></div>', key='@thanks')   # body: build/v3/opn.py

# ─────────────────────────────── APPENDIX ───────────────────────────────
slide('''<div class="col grow" style="justify-content:center"><div class="opener"><div class="idx">Appendix</div><div class="big-word">The details<br><span class="faint">behind every slide.</span></div></div></div>''', cls='deep', key='@appendix', track='Appendix')
A = iter(range(1, 1000))

def ap(title, body, src=''): slide(body, title=title, src=src, cls='appx', appx=next(A))

import components as _C
def statrow(items, hero=0, h=440, size=None):
    """Glass stat strip (FORK A's components.statrow); hero index lit amber."""
    fs = f'" style="font-size:{size}px' if size else ''
    return _C.statrow([(n, c, ('amber-t' if i == hero else '') + fs) for i, (n, c) in enumerate(items)], h=h)

ap('Interviews: 27 of 30 made a plan. 21 dropped it, 17 restarted.', f'''<div class="row grow" style="gap:60px">
  <div style="flex:1.3">{chart('hbar', {'rows': [{'label': 'Plan disrupted', 'value': 21}, {'label': 'Timed practice', 'value': 17}, {'label': 'Competing goals', 'value': 13}, {'label': 'Active recall', 'value': 13}, {'label': 'Avoided practice', 'value': 9}, {'label': 'Started late', 'value': 8}, {'label': 'Foundation gap', 'value': 7}], 'max': 30, 'labelW': 280, 'barH': 52, 'gap': 20}, 'height:100%')}</div>
  <div class="col" style="flex:1;gap:22px">{table(['Coded finding', 'of 30'], [['Made a plan', '27'], ['Dropped or cut it', '21'], ['Restarted', '17'], ['Dropped at least one tool', '22'], ['Paid for study material', '16 (median ₹475)'], ['≤ 7 days of exam prep', '16'], ['Offered a friend intro or more time', '18']], right=(1,))}</div></div>''',
   'ops/insights/interviews-coded-30.json · 20 engineering, 6 science, 4 other · theme counts, students can show several')

ap('Survey: who answered.', f'''<div class="row grow" style="gap:var(--gap)">
  {tile('<div class="label">Year</div>' + chart('cols', {'cols': [{'label': '1st', 'value': 15}, {'label': '2nd', 'value': 33}, {'label': '3rd', 'value': 36}, {'label': '4th', 'value': 6}], 'max': 40, 'colW': 120, 'gap': 30}, 'flex:1'), style='flex:1')}
  {tile('<div class="label">Programme</div>' + chart('hbar', {'rows': [{'label': 'CS', 'value': 31}, {'label': 'Chemical', 'value': 17}, {'label': 'AI & DS', 'value': 10}, {'label': 'Electronics', 'value': 9}], 'max': 35, 'labelW': 170, 'barH': 48}, 'flex:1'), style='flex:1')}
  {tile('<div class="label">Main goal</div>' + chart('hbar', {'rows': [{'label': 'Software / IT', 'value': 29}, {'label': 'AI / ML / data', 'value': 19}, {'label': 'Next five', 'value': 10}], 'max': 35, 'labelW': 200, 'barH': 48}, 'flex:1'), style='flex:1')}</div>''',
   'n = 92 consenting of 97 · one institute · early Dec 2026 · survey summary')

ap('Goals move: 49 of 92 changed their main goal, 22 of them twice or more.', f'''<div class="row grow" style="gap:var(--gap)">{tile(fig('figGoals', 'height:740px'), '', 'flex:none;padding:20px')}<div class="col" style="flex:1;gap:var(--gap)">{tile(stat('61', 'still rate their goal confidence 4 or 5 of 5', 'big'), style='flex:1')}{tile(stat('57', 'would follow an interest despite weak grades', 'big'), style='flex:1')}</div></div>''')

ap('Electives are picked for easy grading, not for goals.', f'''<div class="row grow" style="gap:60px"><div style="flex:1.4">{chart('hbar', {'rows': [{'label': 'Easy grading', 'value': 33}, {'label': 'Interest', 'value': 10}, {'label': 'Goal', 'value': 9}], 'max': 40, 'labelW': 220, 'barH': 80, 'gap': 40}, 'height:100%')}</div>
  <div class="col" style="flex:1;gap:var(--gap)">{tile(stat('26', 'unsure of the minor rules'))}{tile(stat('15', 'not eligible for the minor they wanted'))}</div></div>''', SURVEY + ' · Q18, Q19')

ap('Most students study less than ten hours a week.', statrow([('75', 'of 92 study under 10 h a week'), ('25', 'study 2 h or less'), ('58', 'had no mock or timed set in three months'), ('72', 'have never taken an online course')]))

ap('In their words.', '<div class="bento" style="grid-template-columns:1fr 1fr 1fr;grid-template-rows:1fr 1fr">' + ''.join(tile(f'<div class="quote" style="font-size:38px">{q}</div>', style=s) for q, s in [
    ('So why would I practise DSA now?', ''), ('I just thought I’d get a software job.', ''), ('I realised that it was not for me.', ''),
    ('I’m hoping for the best.', 'grid-column:span 2'), ('I have not enrolled in some paid course yet.', '')]) + '</div>', 'Interview transcripts, anonymous')

ap('The 169 synthetic profiles span thirteen goals.', f'''<div class="row grow" style="gap:60px"><div style="flex:1.5">{chart('hbar', {'rows': [{'label': 'Software', 'value': 48}, {'label': 'AI', 'value': 21}, {'label': 'Higher studies', 'value': 19}, {'label': 'Civil services', 'value': 16}, {'label': 'Quant', 'value': 13}, {'label': 'Finance', 'value': 12}, {'label': 'Designer', 'value': 12}, {'label': 'Startup', 'value': 12}, {'label': 'Product', 'value': 8}, {'label': 'Other', 'value': 8}], 'max': 50, 'labelW': 230, 'barH': 40, 'gap': 14}, 'height:100%')}</div>
  <div class="col" style="flex:1;gap:var(--gap)">{tile(stat('23', 'change goal mid-degree (the survey says 49 of 92, so the set under-represents it)'))}{tile(stat('11', 'carry backlogs'))}{tile(stat('65', 'sit outside the 4 modelled programmes'))}</div></div>''',
   'data/student_profiles.json · every profile is labelled synthetic: true')

ap('One north star, three measures under it.', '''<div class="col grow" style="gap:40px;align-items:center;justify-content:center">
  <div class="tile amber" style="padding:30px 50px;max-width:1200px;text-align:center"><div class="label">North star</div><div class="display" style="font-size:40px">Readiness gained per student per week</div></div>
  <div class="row" style="gap:var(--gap);width:100%">''' + ''.join(tile(f'<div class="label">{k}</div><div class="display" style="font-size:34px">{t}</div><div class="cap">{c}</div>', style='flex:1') for k, t, c in [
    ('Proof', 'Proofs that hold', 'Share of proven skills still right on the next fresh check'), ('Plan', 'Plans kept', 'Weeks where the student finished the one next step'), ('Fit', 'Plans that fit', 'Plans valid against every rule and the student’s hours')]) + '</div></div>',
   'Product definition §13 · measured in the product, not yet in a field trial')

ap('The graph has three levels and six kinds of link.', f'''<div class="row grow" style="gap:var(--gap)">
  {tile(table(['Link', 'From → to', 'Meaning'], [['part_of', 'skill → topic → course', 'structure'], ['requires', 'skill → skill', 'prerequisite'], ['tests', 'question → skill', 'weight 0–1, sums ≤ 1'], ['covers', 'note → skill', 'weight 0–1'], ['needs', 'goal → skill', '0.2 / 0.4 / 0.7 / 1.0'], ['derived_from', 'item → source', 'traceability']]), style='flex:1.4')}
  {tile(stat('473', 'topics in 29 areas; mastery lives on skills, never on courses'), style='flex:.8')}</div>''', 'kg/SCHEMA.md · data quality report p2')

ap('Seven graphs, one per world a student might aim for.', tile(table(['Graph', 'Skills', 'Questions', 'Notes', 'Resources', 'Courses', 'Links'], [
    ['Common', '412', '3,316', '1,785', '59', '87', '8,216'], ['Computer Science', '1,820', '10,165', '2,069', '15,007', '318', '59,484'], ['Mechanical', '1,019', '1,580', '2,706', '295', '47', '8,832'],
    ['Economics', '1,091', '1,290', '596', '161', '52', '5,170'], ['Founder', '72', '542', '0', '455', '37', '2,005'], ['Design', '83', '620', '5', '681', '25', '2,789'],
    ['Civil services', '80', '221', '37', '526', '26', '1,970'], ['Total', '4,577', '17,734', '7,198', '17,184', '592*', '88,578']], us=7, right=(1, 2, 3, 4, 5, 6)), style='flex:1'),
   'seed_data/kg/<graph>/ · *courses are shared across graphs, so not unique · CS links 59,484 after de-duplication (59,596 raw)')

ap('Three gates every question passes before a student sees it.', f'''<div class="row grow" style="gap:var(--gap)">
  {''.join(tile(f'<div class="label">{g}</div><div class="display" style="font-size:38px">{t}</div><div class="mid" style="margin-top:auto">{p}</div><div class="cap" style="margin-top:10px">{c}</div>', style='flex:1') for g, t, p, c in [
    ('G1 · Shape', 'Is it a well-formed question?', '15,544', 'pass · 1,603 fail'), ('G3 · Two solvers', 'Do two blind solvers agree with the key?', '2,449', 'agree · 12 went to a person'), ('G4 · Recompute', 'Does code reproduce the answer?', '10,334', 'recomputed · 647 without a receipt')])}</div>''', 'kg/releases/bank_v62.json gates')

ap('Generated questions are almost all checked. Past papers are the gap.', f'''<div style="flex:1">{chart('hbar', {'rows': [{'label': 'Generated', 'value': 99.8, 'us': True}, {'label': 'Derived', 'value': 90.6}, {'label': 'Past papers', 'value': 9.4}, {'label': 'Tutorials', 'value': 4.1}, {'label': 'Assignments', 'value': 0.4}], 'max': 100, 'dec': 1, 'unit': '%', 'labelW': 240, 'barH': 70, 'gap': 30}, 'height:100%')}</div>''',
   'bank_v62 · generated 10,960 / 10,981 · derived 1,482 / 1,635 · past papers 306 / 3,268 · tutorials 21 / 507 · assignments 3 / 756')

ap('Data quality, test by test.', f'''<div class="row grow" style="gap:var(--gap)">{tile(table(['Level', 'Test', 'Pass', 'Count'], [('Courses', 'Credits recorded', '100%', '132 / 132'), ('', 'Study notes', '81.8%', '108 / 132'), ('', 'Learning objectives', '0%', '0 / 132'), ('Topics', 'Topic tree recorded', '86.4%', '114 / 132'), ('Skills', 'Prerequisite links', '100%', '200 / 200'), ('', 'Skill tags', '100%', '20 / 20'), ('', 'Right skill in top 5', '90.5%', '42 queries'), ('Profiles', 'Edge cases covered', '100%', '72 / 72'), ('', 'Edge cases, 2+ profiles', '60.0%', '42 / 70'), ('Notes', 'Notes citing a real page', '>99.9%', '7,051 / 7,052'), ('', 'Right note in top 5', '85.7%', '42 queries'), ('', 'Scanned words read right', '97.5%', '25 pages')], right=(2, 3)), style='flex:1')}{tile(table(['Level', 'Test', 'Pass', 'Count'], [('Questions', 'Blind-solver keys', '99.5%', '2,449 / 2,461'), ('', 'Keys confirmed by a person', '97.2%', '5,992 / 6,166'), ('', 'Independent key check', '99.0%', '16,973 / 17,147'), ('', 'Past-paper keys verified', '96.9%', '1,218 / 1,257'), ('', 'No exact duplicate', '99.6%', '17,081 / 17,147'), ('', 'Reworded copies caught', '70.0%', '7 / 10'), ('', 'Questions with a hint', '99.1%', '16,994 / 17,147'), ('', 'Stored answer present', '86.6%', '14,851 / 17,147'), ('', 'Goal units with practice', '98.1%', '1,727 / 1,760')], us=2, right=(2, 3)), style='flex:1')}</div>''')

ap('Sources: 321 collections, every licence recorded.', f'''<div class="row grow" style="gap:60px"><div style="flex:1.4">{chart('hbar', {'rows': [{'label': 'Proprietary (institute)', 'value': 178}, {'label': 'Unknown', 'value': 27}, {'label': 'MIT', 'value': 18}, {'label': 'CC-BY-4.0', 'value': 17}, {'label': 'Apache-2.0', 'value': 15}, {'label': 'CC-BY-NC-SA', 'value': 12}, {'label': 'CC-BY-SA', 'value': 9}, {'label': 'Others', 'value': 45}], 'max': 190, 'labelW': 300, 'barH': 44, 'gap': 14}, 'height:100%')}</div>
  <div class="col" style="flex:1;gap:var(--gap)">{tile(stat('60+', 'open corpora linked as learning resources (cp-algorithms, d2l, MDN…)'))}{tile(stat('27', 'sources with an unknown licence: flagged, not hidden'))}</div></div>''', 'seed/sources/collections.csv')

ap('Transcript reading holds up until the photo is badly blurred.', f'''<div class="row grow" style="gap:60px">
  <div style="flex:1.2">{tile(fig('alOcr', 'height:740px'), '', 'padding:18px')}</div>
  <div class="col" style="flex:1;gap:var(--gap)">
    {tile('<div class="label">How the read works</div>' + ''.join(f'<div class="note" style="padding:10px 0;border-bottom:1px solid var(--line)">{x}</div>' for x in ['PDF, JPEG, PNG, WebP or HEIC, up to 15 MB', 'A clean PDF is read as text on the machine', 'Otherwise the model reads the page images and copies only what is printed', 'Code matches every row to the course catalogue; unsure rows show yellow', 'The student confirms; only confirmed rows are saved', 'The file is held in memory and never stored. Traces carry no grades or personal details']), style='flex:1')}
  </div></div>''')

ap('FSRS-7 beats FSRS-6 by 0.031 log loss, and our old ladder by 0.094.', f'''<div class="row grow" style="gap:var(--gap)">{tile(fig('figFsrsEval', 'width:760px'), '', 'flex:none;padding:20px;justify-content:center')}''' + tile(table(['Model', 'Weights', 'Same-day', '5-fold LL', 'Year split', 'AUC', 'ECE'], [
    ['Our review ladder', 'fixed', 'no', '0.6450', '0.6444', '0.473', '0.165'], ['FSRS-6', 'standard', 'no', '0.5996', '0.5937', '0.505', '0.092'], ['FSRS-6', 'standard', 'yes', '0.5811', '0.5729', '0.536', '0.080'],
    ['FSRS-6', 'tuned', 'yes', '0.5598', '0.5542', '0.561', '0.053'], ['FSRS-7', 'standard', 'no', '0.5687', '0.5596', '0.554', '0.070'], ['FSRS-7 (shipped)', 'standard', 'yes', '0.5508', '0.5391', '0.586', '0.053'],
    ['FSRS-7', 'tuned', 'yes', '0.5249', '0.5203', '0.627', '0.007'], ['Flat guess', '·', '·', '0.5442', '0.5404', '0.478', '0.000']], us=5, right=(3, 4, 5, 6)), style='flex:1') + '</div>',
   ENG_REP + ' · 12,345 review predictions · FSRS-7 − FSRS-6: −0.031 [−0.036, −0.026], student bootstrap')

ap('One lapse, and the reviews start short again.', tile(fig('figFsrsSaw', 'width:1600px'), '', 'flex:1;padding:24px;justify-content:center'),
   'Simulated single card under shipped FSRS-7 weights, review at 90% recall · sampled days, real curves are sawtooth')

ap('The nightly refit only ships weights that beat the current ones on held-out reviews.', f'''<div class="row grow" style="gap:var(--gap)">{tile(fig('figFsrsNightly', 'height:740px'), '', 'flex:none;padding:20px')}<div class="col" style="flex:1;gap:var(--gap)">{tile(stat('1,000', 'reviews needed before a refit runs', 'big'), style='flex:1')}{tile(stat('0.05', 'minimum forgetting in a month; flatter weights are refused', 'big amber-t'), style='flex:1')}</div></div>''')

ap('The IRT picker against eight alternatives.', f'''<div class="row grow" style="gap:var(--gap)">{tile(fig('figIrtEval', 'width:760px'), '', 'flex:none;padding:20px;justify-content:center')}''' + tile(table(['Model', 'Log loss', 'AUC', 'ECE', 'Year split'], [
    ['Fast-K from ability', '0.4285', '0.803', '0.006', '0.4201'], ['IRT + learner prior (ours)', '0.4291', '0.804', '0.017', '0.4211'], ['LKT refitted', '0.4306', '0.800', '0.006', '0.4232'],
    ['Cold-start models', '0.438–0.439', '0.79', '·', '0.431–0.434'], ['Old opener (LKT)', '0.4402', '0.796', '0.032', '0.4312'], ['Difficulty only', '0.4443', '0.783', '0.020', '0.4386'],
    ['BKT', '0.5279', '0.605', '0.013', '0.5172'], ['Flat pass rate', '0.5395', '0.493', '0.000', '0.5283']], us=1, right=(1, 2, 3, 4)), style='flex:1') + '</div>',
   ENG_REP + ' · 299,566 predictions · tuned IRT: 0.4278 · IRT − old opener: −0.0111 [−0.0125, −0.0097], better in every fold')

ap('Two bugs we found by measuring, not by reading code.', statrow([('14', 'of 299,566 answers ever triggered the old opener’s hand-over to IRT. We deleted it and ran IRT alone.'), ('0.4224 vs 0.4280', 'Two-skill questions leaked answers into training. With the leak, the old model looked better. Fixed, IRT wins.')], size=96))

ap('Calibrating difficulty: anchor the whole bank, not just tonight’s questions.', f'''<div class="row grow" style="gap:60px"><div style="flex:1.3">{chart('hbar', {'rows': [{'label': 'Teacher’s level only', 'value': 0.545}, {'label': 'Old nightly anchor', 'value': 0.4747}, {'label': 'Fixed and retuned', 'value': 0.4398, 'us': True}, {'label': 'True difficulty', 'value': 0.4292, 'color': 'g3'}], 'min': 0.40, 'max': 0.56, 'dec': 3, 'labelW': 300, 'barH': 70, 'gap': 30}, 'height:100%')}</div>
  <div class="col" style="flex:1">{table(['Answers per question', 'Log loss'], [['0–9', '0.5449'], ['10–29', '0.4627'], ['30–99', '0.4553'], ['100–299', '0.4508'], ['300+', '0.4256']], right=(1,))}</div></div>''',
   ENG_REP + ' · log loss on new questions, lower is better')

ap('The proof rule: 80% sure of 70% success, two clean passes, then one unseen question.', f'''<div class="row grow" style="gap:var(--gap)">{tile(fig('crMastery', 'width:1210px'), '', 'flex:none;padding:20px;justify-content:center')}
  {tile('<div class="label">Where the confirm question comes from</div>' + ''.join(f'<div class="note" style="padding:16px 0;border-bottom:1px solid var(--line)"><b class="amber-t">{a}</b> {b}</div>' for a, b in [('First:', 'a question held back for confirming'), ('Then:', 'a fresh practice question the student has never seen'), ('Else:', 'wait for new questions. No repeats.')]) + '<div class="cap" style="margin-top:auto">Hints and repeats never count toward a proof.</div>', style='flex:1')}</div>''')

ap('In some practice rounds, Plux gives a wrong answer and the student has to catch the mistake.', f'''<div class="row grow" style="gap:var(--gap)">{window('Practice', 'Real product, 2×.', 'flex:none;aspect-ratio:16/10;height:100%', img='assets/shots/proof.png', box=(0, 0, 2880, 1800))}{tile('<div class="label">Catch the mistake</div><div class="display" style="font-size:40px;line-height:1.2;margin-top:auto">Plux answers 0.</div><div class="note" style="margin-top:14px">The student can say it’s wrong, say it looks right, or ask Plux to talk it through.</div>', style='flex:1')}</div>''')

ap('Simulated: the proof rule catches more masters, but costs more questions and more wrong badges than the old rule.', tile(table(['Rule (300 simulated learners × 3 runs, 30 days)', 'Masters caught', 'Wrong badges', 'Questions to prove'], [
    ['Old score rule', '90.6%', '1.9%', '7'], ['Plux proof rule, 80% sure', '93.2%', '6.0%', '10'], ['Plux proof rule, 90% sure', '93.8%', '3.9%', '13']], us=1, right=(1, 2, 3)), style='flex:1'))

ap('A new question is a guess for about ten answers, then close to its true difficulty.', f'''<div style="flex:1">{chart('line', {'x': [1, 2, 3, 4, 5], 'xticks': [], 'series': [{'name': 'new question', 'us': True, 'values': [0.5449, 0.4627, 0.4553, 0.4508, 0.4256]}], 'y': {'min': 0.40, 'max': 0.56, 'ticks': [0.40, 0.45, 0.50, 0.55], 'dec': 2}, 'endVal': True, 'endW': 260}, 'height:100%')}</div>
  <div class="row" style="justify-content:space-between;padding:0 260px 0 70px" class="soft">{''.join(f'<span class="soft" style="font-size:22px">{t}</span>' for t in ['0–9 answers', '10–29', '30–99', '100–299', '300+'])}</div>''')

ap('Answers too fast to be real don’t move ability or difficulty.', statrow([('2.6%', 'of 5.85 million first tries flagged as too fast'), ('17.0%', 'right among flagged answers, vs 70.2% for the rest')]))

ap('What we can’t claim yet: prediction, not learning.', tile(table(['Limit', 'What it means'], [
    ['Day one is close to a flat guess', 'Picker log loss 0.5392 before any answer, vs 0.5395'],
    ['One course sets the picker and the memory model', 'Databases course, 1,261 students'],
    ['No learning-gain test yet', 'We predict answers; we have not shown students learn faster'],
    ['The final-exam check was unusable', 'Quiz to exam correlation was 0.08'],
    ['The programming course’s own test disagrees', '“Finished the work” 14.9% vs our rule 16.5% badges not holding up']]), style='flex:1'))

ap('Every decision a measurement changed.', tile(table(['What we believed → what we ship', 'What we measured'], [
    [swap('Our review ladder is good enough', 'FSRS-7 with same-day reviews'), 'Best in our simulator; worst on real data (0.645)'],
    [swap('A hand-over rule helps the picker', 'IRT alone'), 'Fired on 14 of 299,566 answers'],
    [swap('Nightly calibration works', 'Anchor the whole bank (0.440)'), 'It erased the day’s learning (0.475)'],
    [swap('Our first belief model is fine', 'The shipped one: 0.081'), 'Belief error 0.189 over 8 weeks'],
    [swap('A graph database for the graph', 'Recursive SQL'), '23.8 ms vs 0.7 ms in plain SQL, both 30 / 30'],
    [swap('Full-size embeddings', '768 dims, a quarter of the storage'), 'Same note recall at 768 dims as 3,072']]), style='flex:1'))

# slide [[S:We tested our first ideas]], panel by panel: every number on it, where it comes from, and the slide with the detail
ap('Slide [[S:We tested our first ideas]], panel by panel: each number, its data and its detail slide.', tile(table(
    ['Question on slide [[S:We tested our first ideas]]', 'First idea → now', 'Error, first → now', 'Change', 'Detail'], [
    ['When should a student revise?', 'Same gaps for everyone: a fixed ladder of 1, 3, 7, 14, 30, 60, 120 days → gaps that fit each student’s memory (FSRS-7, every answer)',
     '0.6450 → 0.5508', '14.6% less (shown as 15%). The ladder came last of 8 schedulers', '12,345 later-day reviews · [[A:Review schedulers we tried]]'],
    ['Which question comes next?', 'Swap models midway: an LKT opener that hands over to the ability model when unsure → the ability model from the first answer',
     '0.4402 → 0.4291', '2.5% less, so “just as accurate” undersells it. As shipped, the swap fired on 14 of 299,566 answers; looser swaps (1.9% to 16.5% handed over) still lost',
     '299,566 answer-skill predictions, 5-fold by student · [[A:Thirteen predictors]], [[A:Switching models midway]]'],
    ['How hard is a new question?', 'Use only that day’s questions: the old code re-anchored only tonight’s updates → anchor the whole question bank',
     '0.4747 → 0.4398', '7.4% less (shown as 7%). The old anchor wiped what each question had learned that day', 'New questions, replayed live · [[A:Anchoring the whole question bank]]']])
    + '<div class="note" style="margin-top:22px"><b>“How far off”</b> is log loss: each predicted chance is scored against what the student actually did. 0 is perfect, lower is better. '
      '<b>Real students’ answers</b> means one public databases course (DBE-KT22), 1,261 students, their logs replayed. They are not our users.</div>'
    + '<div class="note" style="margin-top:14px"><b>What it doesn’t show.</b> On reviews, a flat guess at the average (0.5442) still edges FSRS-7, because these students barely forget ([[A:Review schedulers we tried]]). '
      'With no anchor at all, difficulty scores 0.4342, a little better; we anchor so the scale can’t drift as the bank grows ([[A:Anchoring the whole question bank]]). That slide’s chart shows 0.4378 for the offline test; 0.4398 is the finished code’s re-run.</div>',
    'glass', 'flex:1;padding:28px 34px'))

ap('How slide [[S:We tested our first ideas]]’s numbers are calculated: log loss, the data, the splits and the intervals.', tile(
    '<div class="label">Log loss = −(1/N) Σ [ y·ln p + (1 − y)·ln(1 − p) ] · p = predicted chance of a right answer, y = 1 if right · 0 is perfect, lower is better</div>' + table(
    ['Panel', 'What is predicted, and on what', 'How it is held out', 'How sure'], [
    ['Revise · 0.6450 → 0.5508', 'Chance the student remembers, at each review on a later day. 1,261 students, 158,389 answers, 10,498 cards seen on 2+ days: 12,345 review predictions',
     '5-fold by student; also a year split (2019–20 train, 2021–22 test): 0.6444 → 0.5391', 'FSRS-6 beats the ladder by 0.045 [0.040, 0.051]; FSRS-7 beats FSRS-6 by 0.031 [0.026, 0.036]. AUC 0.473 → 0.586'],
    ['Next question · 0.4402 → 0.4291', 'Chance each first try is right, predicted before the answer, per student and skill in time order. 158,038 first tries on 212 questions: 299,566 answer × skill predictions',
     '5-fold by student; year split 0.4312 → 0.4211. Difficulty fitted on training students only', 'Gap −0.0111 [−0.0125, −0.0097], better in every fold. On the 14 swaps the gap is [−0.05, +0.15]: too few to judge'],
    ['New question · 0.4747 → 0.4398', 'In each fold, a random 20% of questions act as new: they start at the teacher’s level and are recalibrated each night from that day’s answers',
     'Scored live, with only the difficulty known at the time', 'No interval computed. Never calibrated 0.545; true difficulty 0.4292']])
    + '<div class="note" style="margin-top:18px">The percentages: (0.6450 − 0.5508) ÷ 0.6450 = 14.6%, shown as 15%. (0.4747 − 0.4398) ÷ 0.4747 = 7.4%, shown as 7%. '
      'Intervals are 95%, from resampling whole students (2,000 resamples). One public databases course (DBE-KT22) throughout; a leak on two-skill questions was found and fixed before these numbers, and a test pins it.</div>',
    'glass', 'flex:1;padding:26px 34px'))

ap('The planner’s rulebook, objective and fallback.', f'''<div class="row grow" style="gap:var(--gap)">
  {tile(table(['Constraint group', 'From'], [['OFFERED', 'catalogue'], ['PREREQ_before', 'catalogue'], ['CREDIT_CAP, TOTAL ≤ 28', 'ordinance 8.4(b)'], ['CONTACT_HOURS ≤ 32', 'ordinance 8.4(b)'], ['OPEN_ELECTIVE_SLOTS', 'programme'], ['ONE_PER_SLOT, MUTEX', 'timetable'], ['PROGRAMME_CORE, SLOT', 'programme'], ['USER_PLACE', 'the student']]), style='flex:1.1')}
  <div class="col" style="flex:1;gap:var(--gap)">{tile('<div class="label">Objective</div><div class="note">Maximise goal coverage Σ w·d, then earlier semesters, then course code, so ties break the same way every run.</div>')}{tile('<div class="label">When it’s impossible</div><div class="note">Relax the student’s requests through a minimal unsatisfiable set. Never an institute rule.</div>')}{tile(stat('35', 'students went from relaxed to fully valid with the new planner'))}</div></div>''',
   'prototype_1_3/PROTOTYPE_FULL.md §5 · macro.py (OR-Tools CP-SAT, 1 worker, seed 0)')

ap('The semester view shows every course, its topics and what is proven, on one timeline.', f'''<div class="row grow prod">{window('Semester view', 'Real product, 2×.', 'flex:1', img='assets/shots/planner.png', box=(560, 200, 2780, 1440))}</div>''')

ap('Adobe’s 8 cases, before and after.', tile(table(['Case', 'N01 · Mech → SDE', 'C011 · Econ → quant', 'S037 · CS → founder'], [
    ['1 · Weekly hours cut', '8→4 h · 479→240 min · 42→24 sessions', '5→2 h · 300→119 min · 27→18', '8→4 h · 480→240 min · 29→21'], ['2 · No elective headroom', 'Electives leave Sem 4, 5, 7', 'Sem 7: two out, one in', 'Electives leave Sem 4, 5, 7'],
    ['3 · CGPA crosses 7.5', '7.4→7.6 · minor course joins Sem 4', '7.91→7.3 · Sem 6–8 change', '6.94→7.6 · standing only'], ['4 · Catalogue move', 'MEX39 → Sem 8; Sem 7 re-plans', 'CBX03 Sem 7 → 8', 'CSX29 → Sem 7; Sem 6 re-plans'],
    ['5 · Quiz wrong', '1 wrong · week changes', '1 wrong · week changes', '8 wrong · week + Networks card'], ['6 · Quiz right', '15/15 · week changes', '14/14 · week changes', '26/26 · week changes'],
    ['7 · Goal change', 'SDE → AI · Sem 4, 7 swap', 'Quant → finance · week 27→25', 'Founder → SDE · Sem 6–8 swap'], ['8 · Infeasible edit', 'Refused 422 / 409', 'Refused (HSX48)', 'Refused (CSX19)']]), style='flex:1;padding:28px 34px'),
   'Demo contract §4, API before → after · course codes are illustrative')

ap('Change one input and the plan changes the right way, every time.', f'''<div class="col grow"><div style="flex:1">{chart('hbar', {'rows': [{'label': 'Fewer hours', 'value': 97, 'us': True}, {'label': 'Prerequisite proven', 'value': 97, 'us': True}, {'label': 'Course removed', 'value': 96, 'us': True}, {'label': 'Goal switched', 'value': 132, 'us': True}, {'label': 'Exam moved nearer', 'value': 0, 'color': 'g3'}], 'max': 140, 'labelW': 300, 'barH': 64, 'gap': 26}, 'height:100%')}</div>
  <div class="note faint" style="margin-top:18px">The exam-timetable API builds a separate revision plan. The exam-date lever was exercised in 0 of 132 end-to-end cases.</div></div>''',
   'evals/out/metamorphic.json · 132 dev students · every applicable case passed · the exam-date lever is built in the API but not wired end to end (0 of 132)')

ap('One agent turn, step by step.', '<div class="row grow" style="gap:14px;align-items:stretch">' + '<div class="arrow" style="align-self:center;font-size:30px">→</div>'.join(tile(f'<div class="label">{k}</div><div class="display" style="font-size:30px">{t}</div><div class="cap" style="font-size:20px">{c}</div>', style='flex:1;padding:26px 24px') for k, t, c in [
    ('1', 'Guard', 'Abuse, distress and “are you human?” get fixed replies, no model'), ('2', 'Context', 'Only what this turn needs: profile, plan slice, retrieved notes'), ('3', 'Tools', 'The model calls up to 15 tools; code does the work'),
    ('4', 'Validator', 'Every number and course code checked against the plan'), ('5', 'Reply', 'Plain words, with the change, its reason and an undo')]) + '</div>', 'api/plux · README §4 “One agent turn”')

ap('What the model may do, and what only code may do.', tile(fig('alWhoDecides', 'width:1280px'), '', 'flex:1;padding:22px;justify-content:center'))

ap('Retrieval: large embeddings cut to 768 dimensions, plus word search.', f'''<div class="row grow" style="gap:var(--gap)">{tile(fig('dqDumbbell', 'width:720px'), '', 'flex:none;padding:20px;justify-content:center')}''' + tile(table(['Setting', 'Skill R@5', 'Skill MRR', 'Note R@5', 'Note MRR'], [
    ['Word search only', '83.3', '0.738', '64.3', '0.448'], ['Large @ 3,072', '92.9', '0.812', '85.7', '0.624'], ['Large @ 768 (chosen)', '90.5', '0.807', '85.7', '0.590'], ['Large @ 256', '92.9', '0.800', '88.1', '0.602'], ['Small @ 768', '88.1', '0.788', '81.0', '0.637']], us=2, right=(1, 2, 3, 4)), style='flex:1') + '</div>',
   'ops/insights/I-405 embedding bake-off, 42 gold rows · hybrid word + dense, RRF k = 30 · embeddings slower than 2.5 s fall back to words')

ap('We tested a graph database and kept plain SQL.', statrow([('0.7 ms', 'recursive SQL in Postgres · 30 of 30 right'), ('23.8 ms', 'graph database (Cypher) · 30 of 30 right')]))

ap('When the model is slow or down, the product keeps going.', statrow([('2', 'retries at most, inside a 12 s chat window'), ('30 s', 'circuit breaker after 5 failures a minute'), ('34/88', 'real turns needed no model call at all'), ('0', 'model needed: wording built from the plan takes over')], hero=None))

ap('Real agent turns: 3.7 s on average, 15.2 s at worst.', statrow([('3.7 s', 'mean'), ('7.1 s', 'p95'), ('15.2 s', 'max, a full plan change')]))

ap('What it costs, measured and estimated.', statrow([('$0.0052', 'per real agent turn, measured'), ('$0.00017', 'per side-question call, measured'), ('≤ $2.60', 'a day per deployment at the 500-call cap. Estimate.')], size=104))

ap('Safety rules that matter most are written in code, not left to the model.', tile(table(['What', 'How Plux handles it'], [
    ['Self-harm or distress', 'A fixed human-help reply, every time. No model in the loop'],
    ['Side questions', '20 / 20 answered or declined, then back to the plan. 0 invented'],
    ['Invented course names', 'Blocked against the course catalogue'],
    ['Abuse and prompt injection', 'Filtered before the model sees the message']], us=0), style='flex:1'))

ap('The whole system runs from one compose file.', '<div class="bento" style="grid-template-columns:repeat(3,1fr);grid-template-rows:1fr 1fr">' + ''.join(tile(f'<div class="label">{k}</div><div class="display" style="font-size:40px">{t}</div><div class="cap">{c}</div>') for k, t, c in [
    ('web', 'Next.js', 'student app and admin'), ('api', 'FastAPI', 'planner, grading, agent, model door'), ('engine', 'Core loop', 'IRT · proof rule · FSRS-7'),
    ('db', 'Postgres 16', 'pgvector; the only store'), ('tts', 'Voice on CPU', 'speech-to-text runs in the browser'), ('out', 'One call out', 'the model provider, nothing else')]) + '</div>', 'docker-compose.yml · no GPU')

ap('Every known limit, with its number.', tile(table(['Limit', 'Number'], [
    ['Exam-date sprint lever not wired end to end', '0 of 132'], ['Abuse and injection filters are a first line of defence', 'being widened'], ['Per-student cost measured per turn, not per semester', '$0.0052 / turn'],
    ['Past papers thinly checked', '306 of 3,268'], ['Past papers without an exam year', '1,141'], ['Day-one picker ≈ chance', '0.539 vs 0.540'], ['FSRS-7 vs a flat guess on the public set', '0.551 vs 0.544'],
    ['A real turn can pass the 12 s round cut-off', 'max 15.2 s'], ['All engine choices rest on one public dataset', 'DBE-KT22'], ['Sources with proprietary or unknown licences', '178 + 27 of 321']], right=(1,)), style='flex:1'),
   'Known limits, README §13 and the research pass')

ap('Rollout: our own institute first.', '<div class="row grow" style="gap:var(--gap)">' + ''.join(tile(f'<div class="label">{k}</div><div class="display" style="font-size:44px">{t}</div><div class="cap">{c}</div>', style='flex:1') for k, t, c in [
    ('Now', 'One institute', '4 programmes modelled in depth, 7 goal graphs'), ('Next', 'Every programme here', 'The rulebook and catalogue are already in; the work is papers and notes'), ('Then', 'Any institute with a rulebook', 'The hard part is data integration, not the engine')]) + '</div>', 'Plan, not a result')

ap('The split changes with the student’s week.', f'''<div class="col grow" style="gap:30px;justify-content:center">
  <div class="row" style="gap:28px;font-size:22px"><span class="row" style="gap:10px;align-items:center"><i class="dot"></i><span class="soft">Coursework</span></span><span class="row" style="gap:10px;align-items:center"><i class="dot" style="background:#5f5d5a"></i><span class="soft">Goal</span></span><span class="faint">Rule examples · one course day · share of flexible study time</span></div>
  {''.join(f'<div class="row" style="align-items:center;gap:30px"><div class="soft" style="width:330px;text-align:right;font-size:28px">{lab}</div><div class="row" style="flex:1;height:84px;gap:3px"><div style="flex:{c};background:var(--amber);border-radius:8px 0 0 8px;display:flex;align-items:center;padding-left:22px;color:var(--amber-ink);font-size:28px;font-weight:700">Coursework {c}%</div><div style="flex:{100 - c};background:#5f5d5a;border-radius:0 8px 8px 0;display:flex;align-items:center;padding-left:22px;font-size:28px;font-weight:700">Goal {100 - c}%</div></div></div>' for lab, c in [('Normal course day', 60), ('Protect CPI', 75), ('Goal Sprint', 45), ('Exam window', 80)])}
</div>''')

ap('Here’s where the minutes go.', f'''<div class="row grow" style="gap:var(--gap)">
  {tile('<div class="label">Illustrative calculation · synthetic inputs</div>' + split_svg(), 'board', 'flex:1.7;padding:30px 36px')}
  <div class="col" style="flex:1;gap:var(--gap)">
    {tile(stat('198', 'target minutes of coursework, of 240 flexible minutes', 'big amber-t'), style='flex:1')}
    {tile(stat('42', 'target minutes for the student’s own goal', 'big'), style='flex:1')}
    <div class="note faint" style="font-size:22px">Required work and due reviews are placed first. A course session that also serves the goal is counted once.</div>
  </div></div>''')

if False:  # moved to the main deck (team feedback)
  ap('A proof can get stronger. It can also lapse.', tile(fig('cdLadderLoop', 'width:1200px'), '', 'flex:1;padding:24px;justify-content:center'))
  
ap('Plux has 15 tools. Each one asks code to act; none writes a plan.', tile(table(['Tool', 'What it does'], [
    ['update_profile', 'Saves profile facts the student stated'], ['propose_change', 'Proposes a plan change for the student to approve'], ['start_check', 'Starts a placement, proof, review or test-out check'],
    ['search_notes', 'Searches class notes and cites them'], ['remember · recall · forget', 'Saves, reads and deletes one memory'], ['show_cards', 'Card states, or a goal tally for “how am I doing”'],
    ['open_lesson', 'Opens a card’s lesson'], ['ask_choice', 'Asks a multiple-choice question about the student’s wishes'], ['start_modality', 'Starts a practice mode: mocks, talk rooms, Studio'],
    ['explain_path', 'Why a card is planned and what it leads to'], ['rehearse_switch', 'Costs a goal switch before anything changes'], ['end_roleplay', 'Ends a role play when the student asks'],
    ['attach_figure', 'Attaches one reviewed, cited figure (off in the shipped build)']]), style='flex:1;padding:28px 34px'))

ap('Plux remembers across sessions, and the student can see, edit or erase any of it.', f'''<div class="row grow" style="gap:var(--gap)">
  {tile(stat('0.51 → 0.975', 'recall of reworded and Hinglish questions about past chats (held-out: 1.00)', 'big amber-t'), style='flex:1.3')}
  <div class="col" style="flex:1;gap:var(--gap)">
    {tile(stat('0 of 9', 'planted traces left anywhere after Forget: rows, logs, vectors or the gateway'), style='flex:1')}
    {tile(stat('851', 'tokens per call with a summary plus recent turns, vs 2,120 for the full chat. 25 of 25 changed facts kept.'), style='flex:1')}
  </div>
  {tile('<div class="label">The student controls memory</div>' + ''.join(f'<div class="note" style="padding:12px 0;border-bottom:1px solid var(--line)">{x}</div>' for x in ['See every memory, with its source and date', 'Edit or pause it', 'Forget one, or forget all', 'Download everything', 'A duplicate becomes a “Replace?” question']), style='flex:1')}</div>''')

ap('Plux speaks the student’s language in chat. Voice understands Hinglish commands.', f'''<div class="row grow" style="gap:var(--gap)">
  {tile('<div class="label">Chat</div><div class="display" style="font-size:44px">English, Hinglish or Hindi</div><div class="cap">A setting. Onboarding reads free answers in any of the three.</div>', style='flex:1')}
  {tile('<div class="label">Voice commands</div><div class="display" style="font-size:44px">“haan kar do”<br>“wapas karo”<br>“ruko”</div><div class="cap">Speech itself is English only. Speech-to-text runs in the browser.</div>', style='flex:1')}
  {tile('<div class="label">Safe to act on</div>' + ''.join(f'<div class="note" style="padding:12px 0;border-bottom:1px solid var(--line)">{x}</div>' for x in ['A spoken decision is read back, then confirmed', 'A confirm spoken during the read-back is refused', 'Goal changes are never decided by voice', 'Phantom words on silence are dropped']), 'amber', 'flex:1')}</div>''')

ap('Personal details never reach the model provider.', f'''<div class="row grow" style="gap:var(--gap)">
  {tile('<div class="label">Before every model call</div>' + ''.join(f'<div class="note" style="padding:12px 0;border-bottom:1px solid var(--line)">{x}</div>' for x in ['One gateway strips emails, phone numbers and roll numbers', '“My name is…” and pasted keys are removed too', 'This happens before the cache, the log and the provider']), style='flex:1')}
  {tile('<div class="label">What is kept</div>' + ''.join(f'<div class="note" style="padding:12px 0;border-bottom:1px solid var(--line)">{x}</div>' for x in ['Traces carry no prompt or reply text', 'Provider data collection is set to deny', 'Telemetry is off', 'The only outbound call is the model provider', 'Transcript files are never stored']), style='flex:1')}
  {tile('<div class="label">Off the record</div><div class="display" style="font-size:44px">One toggle per chat</div><div class="cap">No turns, memories or proposals are stored. Model calls are logged as type, tokens and cost only. Practice checks still count.</div>', 'amber', 'flex:1')}</div>''')

ap('An admin edit re-plans the affected students at once, and every edit is logged.', f'''<div class="row grow" style="gap:var(--gap)">{window('Admin', 'Real product, 2×.', 'flex:2.2', img='assets/shots/admin_replan.png', box=(790, 300, 2720, 1500))}<div class="col" style="flex:1;gap:var(--gap)">{tile(stat('343 ms', 'median week re-plan (p95 436 ms, 1,142 re-plans)', 'mid amber-t'), style='flex:1')}{tile(stat('1.39 s', 'median goal switch', 'mid'), style='flex:1')}{tile(stat('1 row', 'in the edit log for every change. A bad value is refused and put back.', 'mid'), style='flex:1')}</div></div>''')

ap('The time machine runs a student 60 days ahead on a copy, with no model calls.', f'''<div class="row grow" style="gap:var(--gap)">
  {window('Time machine', 'Real product, 2×.', '', img='assets/shots/time_machine.png')}
  <div class="col" style="flex:1;gap:var(--gap);min-width:0">
    {tile(stat('60', 'days forward at most, on throwaway copies', 'mid amber-t'), style='flex:1')}
    {tile(stat('5', 'behaviour personas, up to 5 scenarios per run', 'mid'), style='flex:1')}
    {tile('<div class="label">Every run checks for</div><div class="note">A false Proven · practice that never moves · plan changes with no reason (must be 0)</div><div class="cap" style="margin-top:auto">Every number it shows is tagged Simulated.</div>', style='flex:1.3')}
  </div></div>''')

if False:  # moved to the main deck (team feedback)
  ap('Goals are proven with mocks, interviews and projects, not only quizzes.', '<div class="bento" style="grid-template-columns:repeat(3,1fr);grid-template-rows:1fr 1fr">' + ''.join(tile(f'<div class="row" style="gap:22px;align-items:center;flex:1">{card(c, False, 150)}<div><div class="display" style="font-size:34px;line-height:1.15">{t}</div><div class="cap" style="margin-top:10px">{d}</div></div></div>') for c, t, d in [
      ('timed_sets', 'Timed mocks', 'Including a real mid-semester past paper'), ('q_market_making', 'Quant test and interview', 'Plus a mental-maths sprint and a market-making game'), ('h_gate_cs', 'GATE mock', 'A draft mock on the same proof rules'),
      ('u_interview', 'Talk rooms', 'Interview, viva and role play, scored criterion by criterion, quoting the student'), ('design_critique', 'Studio rooms', 'A spreadsheet, a design canvas with 5 planted flaws, a pitch room'), ('mock_rounds', 'One proof rule', 'Every room feeds the same mastery engine')]) + '</div>')
  
ap('The rooms page picks interviews, pitches and vivas for the student’s goal.', f'''<div class="row grow prod">{window('Rooms', 'Real product, 2×.', 'flex:1', img='assets/shots/rooms.png', box=(180, 200, 2520, 1480))}</div>''')

ap('How we worked: measure, write it down, then decide.', statrow([('5,998', 'commits'), ('294', 'tickets'), ('81', 'handoffs between teammates'), ('32', 'measured insights behind decisions')]))

ap('Students did better after longer gaps, so the guard refused weights that switch forgetting off.', f'''<div class="row grow" style="gap:var(--gap);align-items:center">
  {tile(stat('0.741 → 0.800', 'right on review, 1 day away vs 31+ days away', 'big'), style='flex:1;height:440px;justify-content:space-between')}
  {tile(stat('0.513', 'log loss of the tuned weights on held-out students, vs 0.544 for a flat guess', 'big'), style='flex:1;height:440px;justify-content:space-between')}
  {tile(stat('0.023', 'forgetting in a month with those weights, below the 0.05 floor. Refused.', 'big amber-t'), style='flex:1;height:440px;justify-content:space-between')}</div>''')

ap('Starting from what a student already knows beats every cold start.', f'''<div class="col grow"><div style="flex:1">{chart('hbar', {'rows': [{'label': 'Uses student history (ours)', 'value': 0.4291, 'us': True}, {'label': 'Starts each skill cold', 'value': 0.438}, {'label': 'Old opening model', 'value': 0.4402}, {'label': 'Difficulty only', 'value': 0.4443}, {'label': 'Textbook rule', 'value': 0.5279}, {'label': 'Flat guess', 'value': 0.540, 'color': 'g3'}], 'min': 0.40, 'max': 0.56, 'dec': 3, 'labelW': 420, 'barH': 56, 'gap': 20}, 'height:100%')}</div>
  <div class="note faint" style="margin-top:14px">Log loss on 299,566 answers from 1,261 students, lower is better. Models that use student history score 0.4285 to 0.4306; cold-start models 0.438 to 0.439.</div></div>''')

ap('On a second dataset, the memory model again beats fixed review steps.', statrow([('−0.0030', 'Brier score difference, 95% interval −0.0059 to −0.0002'), ('631', 'repeat answers'), ('69', 'held-out learners')]))

ap('How a student answers, not just whether, halves bad badges.', statrow([('10.3%', 'badges that didn’t hold up, right/wrong only (algebra tutor)'), ('4.8%', 'with every answer signal the tutor records')], hero=1))


# appendix slides the team moved into the main run: (title, the slide it follows, era, section). They keep their lane's drawing.
MAIN = [('We checked ten rivals and found none that plans from the college’s rules.', 'AI chat, YouTube and textbooks', 'then', 'Problem'),
        ('One lapse, and the reviews start short again.', 'We tested our first ideas on real students’ answers', 'now', 'Mastery'),
        ('Keep Saturday free, and the week still adds up.', 'Plux plans within every rule, then splits the free time.', 'now', 'Personalisation')]
for _t, _after, _era, _track in MAIN:
    _x = slides.pop(next(i for i, x in enumerate(slides) if f'<h1>{_t}</h1>' in x))
    _x = _x.replace(' appx', '', 1).replace('data-era="now"', f'data-era="{_era}"', 1).replace(SMP.topnav('Appendix'), SMP.topnav(_track), 1)
    slides.insert(next(i for i, x in enumerate(slides) if _after in x and 'data-n="A' not in x) + 1, _x)
_mk = iter(range(1, 1000))
def _remain(sl):   # the main run is numbered in order, after the moves
    if 'appx' in re.search(r'class="([^"]*)"', sl)[1].split(): return sl
    k = next(_mk); return re.sub(r'<small>A?\d+</small>', f'<small>{k}</small>', re.sub(r'data-n="A?\d+"', f'data-n="{k}"', sl, count=1), count=1)
slides[:] = [_remain(x) for x in slides]
# one ground that drifts: each main slide gets its own palette, interpolated across the deck (build/tone.py)
import tone, pet
main = [i for i, h in enumerate(slides) if 'data-n="A' not in h]
for k, i in enumerate(main):
    slides[i] = slides[i].replace('__PULL__', tone.attrs(k + 1) + f' data-mood="{pet.mood(slides[i], k + 1)}"')
slides = [h.replace(' __PULL__', '') for h in slides]
CHALKY = '''<svg width="0" height="0" style="position:absolute"><filter id="chalky" x="-5%" y="-5%" width="110%" height="110%">
  <feTurbulence id="chalk-grain" type="fractalNoise" baseFrequency="1.1" numOctaves="2" seed="3" result="n"/>
  <feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.6 1.25" result="holes"/>
  <feComposite in="SourceGraphic" in2="holes" operator="in" result="grain"/>
  <feTurbulence id="chalk-wob" type="turbulence" baseFrequency=".04" numOctaves="2" seed="7" result="w"/>
  <feDisplacementMap in="grain" in2="w" scale="2.4"/></filter></svg>
<script>/* chalk boil: a new grain every 125 ms on screen (stop motion), still in print */
if (!matchMedia('print').matches && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
  let k = 0; const a = document.getElementById('chalk-grain'), b = document.getElementById('chalk-wob');
  setInterval(() => { if (window.__plxSeam) return;
    const s = document.querySelector('section.is-cur') || document.elementFromPoint(innerWidth / 2, innerHeight / 2)?.closest('section.slide');
    if (s && window.__plxStill?.(s)) return;   // the appendix stays still
    k = (k + 1) % 4; a.setAttribute('seed', 3 + k); b.setAttribute('seed', 7 + k * 2); }, 125);
}</script>'''

# Algorithms: every core-loop algorithm shipped and tried, with its maths (build/algo_slides.py)
import algo_slides
algo_slides.build(ap, tile, table, statrow)
# How the weekly plan is built, end to end (build/week_slides.py); MOVES below puts them with the planner
import week_slides
week_slides.build(ap, tile, table)

# ── audit 11 Dec: method and definition slides for the Personalisation, Mastery and Adaptation slides; MOVES places them
def _steps(label, rows, notes):
    return tile(f'<div class="label">{label}</div>' + table(['', 'What it means, exactly'], rows)
                + ''.join(f'<div class="note" style="margin-top:{18 if i == 0 else 12}px">{n}</div>' for i, n in enumerate(notes)),
                'glass', 'flex:1;padding:26px 34px')

ap('The card’s states and the proof words on slides [[S:A proof can get stronger]], [[S:A skill counts as proven]] and [[S:A skill is proven by a fresh]], defined.', _steps(
    'Each skill has one card. These are the rules in the code, word for word in meaning', [
    ['Not started · In progress', 'No answers yet · answers recorded but not proven (also where a lapsed skill goes back to)'],
    ['Clean pass', 'A practice question right on the first try: one attempt, no hint, answer not revealed, no notes opened first, and the first time the student sees it'],
    ['Another kind of question', 'A different question family (questions made from one template). The two clean passes must come from two families'],
    ['Fresh question, alone', 'One the student has never seen, answered right with the same no-help conditions. Asked only once the two passes are in'],
    ['Proven', 'Belief of 0.80 or more that the student beats a 70% chance on a typical question, plus two clean passes from two families, then the fresh question right'],
    ['Advanced (“gets stronger”)', 'Once proven: belief of 0.90 or more at the skill’s hard band (top third of question difficulty), two different hard questions right unaided, one of them in a timed, mock or mixed set'],
    ['Shaky', 'The card’s word for “at risk”: a proven skill that failed a review when it was due'],
    ['Re-check', 'One fresh question aimed at a 90% chance. Pass: Proven again. Fail: lapsed, back to In progress; belief restarts, Advanced lost, card kept']],
    ['<b>“Proven is the rare state”</b> (slide [[S:A skill is proven by a fresh]]): on the databases course the rule proved 34.1% of skill streams; “finished the work”, 87.9%. Formula: [[A:Proven means two clean passes]].']))

ap('How slide [[S:One lapse]]’s card is drawn: one simulated card, reviewed when recall falls to 90%.', _steps(
    'One simulated card under the shipped memory model (FSRS-7, standard weights). Not real students', [
    ['When a review comes', 'When the model says recall is due to fall to 90% (desired retention 0.90)'],
    ['Top line: right every time', 'Reviews at day 4.8 and day 30.9, both right. The next one falls after day 120: two reviews in 120 days'],
    ['Bottom line: one miss', 'Wrong at day 30.9 (“missed it”), then reviews at days 31.0, 31.8, 34.0, 39.0, 49.3, 69.4 and 107.3: gaps start short and grow'],
    ['“The proof isn’t lost on the first miss”', 'Two strikes: a missed review makes the card Shaky and asks one fresh re-check; only a second miss lapses it'],
    ['Dotted: never reviewed', 'Recall about 73% by day 120 on the drawn curve (the model’s own table: 77.3% at day 60)']],
    ['How the lines are drawn: recall = (1 + a·t)<sup>−0.0705</sup>, with a set so each gap ends at 90%. That is the shape of the shipped model; the review days are the model’s own. '
     'Memory model, weights and its real-data test: [[A:A fast and a slow memory]], [[A:Review schedulers we tried]].']))

ap('How slide [[S:Plux plans within every rule]]’s numbers are calculated: the rule check, the timing and the split.', _steps(
    'Slide [[S:Plux plans within every rule]] says: the institute’s rules always hold, 169 of 169 plans pass, each solved in 1.6 s or less; a normal week is 60 / 40', [
    ['The rules', 'Credits at most 28 a semester and contact hours at most 32 a week (rulebook); prerequisites first and offered this term (catalogue); one course per slot, core courses, electives in their slots (programme); no clashes (timetable)'],
    ['“Your asks bend first”', 'If no plan fits, the planner drops the fewest of the student’s own picks. It never bends an institute rule'],
    ['The 169 plans', 'One plan for each of the 169 seeded students, all synthetic ([[A:Our 169 test students]]). Real students’ plans are not in this number'],
    ['“Pass”', 'A separate check re-tests every plan: credits, contact hours, prerequisites, offerings, slots, CGPA, permissions, minors and backlogs. 169 of 169 had no violation'],
    ['“1.6 s or less”', 'Wall-clock time for one student’s whole semester plan (OR-Tools CP-SAT, one worker, the same answer every run). Median 0.0 s, slowest 1.6 s, on one laptop. Not a load test'],
    ['60 / 40, 80 / 20, 25 / 75', 'Coursework / goal at the start of a normal course day, an exam window and a mid-semester break. Every signal then moves time to coursework ([[A:How a week is split]], [[A:Tonight’s 240 minutes]])']],
    ['<b>What it doesn’t show.</b> The check comes from the same package as the planner. The earlier planner’s check, with its older rules, rejects 41 of these 169 plans; '
     'we haven’t broken down why. 35 of the students had no fully valid plan under the earlier planner.']))

ap('How a kept-free day works: slide [[S:Keep Saturday free]]’s week, and the rule behind it.', _steps(
    'Slide [[S:Keep Saturday free]] is an illustrative week. The rule is real code', [
    ['How a day is kept free', 'The student marks it (“I have a hackathon on Saturday”) or approves Plux’s proposal. Only days in the next 8 weeks; past days are refused'],
    ['What happens to its minutes', 'The day keeps 0 minutes (or what the student says). Its minutes go to the two nearest days of that week still ahead, split evenly, the later day first on a tie'],
    ['“The week still adds up”', 'The week’s total study time is unchanged'],
    ['In slide [[S:Keep Saturday free]]’s example', '60 minutes a day. Saturday’s 60 go to Friday and Sunday, 30 each, so both reach 90 minutes'],
    ['“90 min cap”', 'This example’s daily limit, not a fixed rule. Real day targets come from weekly minutes and the day’s weight ([[A:Each day gets a target]])'],
    ['“A review stays where memory needs it”', 'Due reviews are placed before other work each day ([[A:Minutes fill in a fixed order]]). In this example no review fell on Saturday']],
    []))

ap('How the transcript is read, matched and checked (slide [[S:Plux reads the real transcript]]).', _steps(
    'Slide [[S:Plux reads the real transcript]]: “read and matched code, credits and grade”, “Not sure? Plux asks”, “nothing is saved until the student confirms”', [
    ['Read', 'The model reads the page images through the one gateway. The call is off the record: the log keeps counts and cost, never the grades'],
    ['Matched', 'Each row is checked against the planner’s own course list: by code when the code is ours, else by the exact title, else one close title (90% similar); credits tell apart two courses with one title'],
    ['“Not sure? Plux asks”', 'A close-title match, a credit mismatch, a grade we can’t map, or no match at all: the row is flagged for the student. The printed code always stays on the row'],
    ['Confirm', 'Nothing is saved until the student confirms. The file is read in memory and never stored'],
    ['How well it reads', '20 made-up transcripts in 4 layouts: 10 clean PDFs and 10 phone-style photos, 100% of code, term, credits and grade fields right. Hard photos: [[A:Transcript reading holds up]]']],
    ['<b>What it doesn’t show.</b> Every scored transcript is made up; no real student’s transcript is in these numbers. One model was tested. If the model can’t read images, a clean PDF is read as text (43% of fields) and anything else falls back to typing.']))

# appendix chapters: students, north star, data, mastery, planner, engineering, algorithms. Lanes insert slides near
# their old neighbours; this move puts the planner's time split back with the planner. Matched by h1 text.
_W = week_slides.TITLES   # the weekly plan, one run: overview → split rule → split example → topics → packing → days
MOVES = [('The card’s states and the proof words on slides [[S:A proof can get stronger]], [[S:A skill counts as proven]] and [[S:A skill is proven by a fresh]], defined.', 'Proven means two clean passes, then a fresh check alone.'),
         ('How slide [[S:One lapse]]’s card is drawn: one simulated card, reviewed when recall falls to 90%.', 'Two strikes before a lapse, three gates before new weights.'),
         ('How slide [[S:Plux plans within every rule]]’s numbers are calculated: the rule check, the timing and the split.', 'Every rule narrows the plan. Only the student’s picks can bend.'),
         ('How the transcript is read, matched and checked (slide [[S:Plux reads the real transcript]]).', 'Transcript reading holds up until a photo is badly blurred.'),
         (_W[0], 'Adobe’s 8 cases, case by case, and why 6 were refused.'),
         ('How a week is split between coursework and the goal.', _W[0]),
         ('Tonight’s 240 minutes: 198 for coursework, 42 for the goal.', 'How a week is split between coursework and the goal.'),
         (_W[1], 'Tonight’s 240 minutes: 198 for coursework, 42 for the goal.'),
         (_W[2], _W[1]),
         (_W[3], _W[2]),
         ('How a kept-free day works: slide [[S:Keep Saturday free]]’s week, and the rule behind it.', 'Each day gets a target, and blocks go into free windows in order.')]
def _h1(sl):
    m = re.search(r'<h1>(.*?)</h1>', sl, re.S); return m.group(1) if m else None
for _t, _after in MOVES:
    _i = next((i for i, x in enumerate(slides) if _h1(x) == _t), None)
    if _i is None: continue
    _x = slides.pop(_i)
    _j = next((i for i, x in enumerate(slides) if _h1(x) == _after), None)
    slides.insert(_j + 1 if _j is not None else _i, _x)
# appendix pages are numbered in order after lanes skip or insert slides, so A-numbers never have gaps
_ak = iter(range(1, 1000))
def _renum(sl):
    m = re.search(r'data-n="A\d+"', sl)
    if not m: return sl
    k = next(_ak)
    sl = re.sub(r'data-n="A\d+"', f'data-n="A{k}"', sl, 1)
    return re.sub(r'<small>A\d+</small>', f'<small>A{k}</small>', sl, 1)
slides[:] = [_renum(x) for x in slides]
# [[A:title start]] in an appendix slide becomes that slide's A-number, so cross-references follow when slides move
def _aref(m):
    hit = [re.search(r'data-n="(A\d+)"', x)[1] for x in slides if 'data-n="A' in x and (_h1(x) or '').startswith(m[1])]
    assert len(hit) == 1, f'[[A:{m[1]}]] matches {len(hit)} appendix slides'
    return hit[0]
# [[S:title start]] becomes that main slide's number (its title, or failing that a phrase only it shows), so references follow when slides move
def _main_txt(x): return re.sub(r'<[^>]+>', ' ', x)
def _sref(m):
    mains = [x for x in slides if 'data-n="A' not in x and re.search(r'data-n="\d+"', x)]
    hit = [x for x in mains if (_h1(x) or '').startswith(m[1])] or [x for x in mains if m[1] in _main_txt(x)]
    assert len(hit) == 1, f'[[S:{m[1]}]] matches {len(hit)} main slides'
    return re.search(r'data-n="(\d+)"', hit[0])[1]
slides[:] = [re.sub(r'\[\[S:([^\]]+)\]\]', _sref, x) for x in slides]
slides[:] = [re.sub(r'\[\[A:([^\]]+)\]\]', _aref, x) for x in slides]
# a lane's slides share their arrowhead ids; presenting hides every other slide, and a hidden marker draws nothing, so each slide gets its own
def _own(sl):
    n = re.search(r'data-n="(A?\d+)"', sl)[1]
    for i in re.findall(r'<marker id="([^"]+)"', sl): sl = sl.replace(f'id="{i}"', f'id="{i}-{n}"').replace(f'url(#{i})', f'url(#{i}-{n})')
    return sl
slides[:] = [_own(x) for x in slides]
# the sponsor's logo, top right on every slide; outside .head and .body, so it stays put when slides change
slides[:] = [x.replace('<footer class="foot">', '<img class="adobe" src="assets/brand/adobe.png" alt="Adobe"><footer class="foot">', 1) for x in slides]
assert all('class="adobe"' in x for x in slides)
# shortcut keys (motion.js): each opens the first slide of an appendix chapter, found by its title, so the keys follow when slides move
for k, t in {'s': '27 of 30 made a plan. 21 dropped it, and 17 started again.', 'd': 'One skill, and the six kinds of link around it.',
             'm': 'Sometimes Plux answers wrong, and the student must catch it.', 'p': 'Every rule narrows the plan. Only the student’s picks can bend.',
             'e': 'Plux runs as one app, one API and one database, with a single call out.', 'a': 'Eight jobs in the core loop: what ships, and what we tried.'}.items():
    at = [i for i, x in enumerate(slides) if f'>{t}</h1>' in x and 'data-n="A' in x]
    assert len(at) == 1, f'shortcut key {k.upper()}: no single appendix slide is titled "{t}". Update the title here.'
    slides[at[0]] = slides[at[0]].replace(' data-era=', f' data-key="{k}" data-era=', 1)
slides[0] = slides[0].replace('<img class="adobe"', '<img class="adobe" data-m="rise" data-d="1900"', 1)   # on the cover it rises in with the event logo (opn.py)
doc = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Plux · Team 5709</title>
<meta name="viewport" content="width=1920"><link rel="stylesheet" href="assets/deck.css"><link rel="stylesheet" href="assets/eras.css"><link rel="stylesheet" href="assets/fx_loop.css"><link rel="stylesheet" href="assets/fx_next.css"><link rel="stylesheet" href="assets/v3/tokens.css">{V3.CSS}</head>
<body>{CHALKY}{''.join(slides)}<script src="assets/charts.js"></script><script src="assets/sky.js"></script><script src="assets/v3/motion.js"></script><script src="assets/v3/plux-engine.js"></script><script src="assets/v3/pet.js"></script>{V3.ONLY}</body></html>'''
open(OUT, 'w').write(doc)
print(f'{len(slides)} slides → {os.path.abspath(OUT)}')
