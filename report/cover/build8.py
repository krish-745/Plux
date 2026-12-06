"""Round 8: five light inside-page design systems, in HTML, each shown as (1) a primitives sheet that names every token
and component, (2) the Section 4 opener and (3) a running page, on the report's real text, real app screens and
the real figure data (figs-alpha.tex). Everything is semantic HTML: real headings, paragraphs, lists, tables,
MathML and SVG with <title>/<desc>, in reading order, so an agent (or pdftotext) reads it cleanly.
    python3 report/cover/build8.py      # writes report/cover/r8/
"""
import json, pathlib, sys, io, contextlib
here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(here))
with contextlib.redirect_stdout(io.StringIO()):
    import build3 as b3, build4 as b4
out = here / "r8"; out.mkdir(exist_ok=True)
DEMO = "../../../report-src/img/demo/"
IMG, FONT = b4.IMG, b4.FONT

# ------------------------------------------------------------------ the content (sections/4-adaptation.tex, verbatim facts)
LEDE = 'A plan earns trust when it moves for the <em class="hl">right reasons</em> and holds still for the wrong ones.'
LEDE2 = "Every change in Plux is a new plan version, tied to the event that caused it, with what moved and why, and it can be undone."
STATS = [("21/24", "Adobe's cases re-plan from the student's own data"), ("3", "refused, with the rule named"),
         ("480/480", "minutes kept around a hackathon"), ("97/97", "fewer hours gave a lighter week")]
T41 = "Adobe's eight cases, on three students"
P41 = ("The brief names the changes a buddy must handle: fewer hours, electives and credit headroom, CGPA across a line, "
       "a catalogue change, a quiz gone wrong or right, a new goal, and an edit that cannot be met. We ran all eight on each "
       "of our three students, one reset per case, and recorded the plan before and after through the API and the screens.")
L41 = [("CGPA crosses the minor line.", "N01 goes from 7.4 to 7.6, crossing 7.5, and a minor course joins semester 4."),
       ("A catalogue move.", "Bioprocess Engineering moves from semester 7 to 8 for C011, and semester 7 re-plans around the gap."),
       ("A wrong quiz.", "S037 gets eight wrong; the week changes, and a Networks card appears with three course topics."),
       ("A new goal.", "S037 switches from founder to software; semesters 6 to 8 swap courses and the week grows from 29 to 38 sessions.")]
P41B = ("The other three are the infeasible edit, and Plux refuses it on all three students. Dropping a compulsory course "
        "returns 422 with the course named; setting credit headroom to −5 returns 409 with the allowed range. The plan does not change.")
P41C = ("Case 1 is the one students live through most. When hours drop, the week shrinks in proportion instead of piling up. "
        "Topics that no longer fit are listed as “no free time”, with their minutes, rather than vanishing.")
T42 = "One sentence moves the week"
P42 = ("Most changes come from life. S037 types “I have a hackathon this Saturday, can you move my plan around it?” The agent "
       "proposes a change as a card; nothing moves until the student approves. After Approve, Saturday is kept free, its 1 h 8 "
       "of study moves to Friday and Sunday, and the week still holds 8 h of 8 h.")
P42B = ("The model's part is small: it reads the sentence and proposes a <code>busy_day</code> change. Code computes the new week, "
        "the card shows it, and only the student's Approve applies it. If the model is down, the student can still mark the day busy by hand.")
T43 = "Interest versus grades"
P43 = ("Interests and goals choose what to aim at; only tested answers change mastery. When the two drift apart, Plux says so. "
       "For a goal with target level <i>g</i>, it flags a mismatch once")
EQ = ('<math display="block"><mi>n</mi><mo>≥</mo><mn>4</mn><mspace width="1.2em"/><mtext>and</mtext><mspace width="1.2em"/>'
      '<mi>Pr</mi><mo>(</mo><mi>m</mi><mo>≥</mo><mi>g</mi><mo>∣</mo><mtext>evidence</mtext><mo>)</mo><mo>&lt;</mo><mn>0.20</mn></math>')
P43B = ("where <i>n</i> counts tested answers on the goal's skills and <i>m</i> is the skill's mastery. It then offers two paths and "
        "their cost; the student chooses, and Plux never switches a goal on its own.")
T44 = "Overrides and the impossible"
P44 = ("A rejected course is excluded from every later plan. When a request cannot be met, Plux relaxes the student's own rules "
       "before programme preferences and never relaxes an institute rule. If it is still infeasible, Plux names the blocking "
       "rule and offers the nearest plan that passes the verifier.")
T45 = "Tested one change at a time"
P45 = ("Metamorphic tests change one input on 132 students and check the direction of the change. For the same student with a "
       "strong and a weak quiz, the week differed as expected for all 97 eligible students.")
OPEN = "The exam-date case (an exam within ten days should trigger a sprint week) predates the hook that implements it, so the stored run marks it unimplemented."
METERS = [("Fewer hours, lighter load", 97, 97), ("Better score, plan moves on", 97, 97),
          ("Course removed, planned around", 96, 96), ("Goal switch, plan changes", 132, 132), ("Strong vs weak quiz", 97, 97)]
CASES = [("Hours cut", "the week"), ("No electives", "terms"), ("CGPA crosses 7.5", "the minor"), ("Course moved", "terms"),
         ("Quiz wrong", "the week"), ("Quiz right", "the week"), ("Goal changes", "the plan"), ("Impossible edit", "refused")]
DUMB = [("N01", 479, 240, "8 → 4 h"), ("C011", 300, 119, "5 → 2 h"), ("S037", 480, 240, "8 → 4 h")]
SHOTS = {
    "before": ("case-proofs-art-C011-c1-before.jpg", "Plan, This week, for C011 before the cut: 5 hours a week, 300 minutes planned across seven days."),
    "after": ("case-proofs-art-C011-c1-after.jpg", "Plan, This week, for C011 after the cut: 1 h 59 of 2 h planned; every course still has a session; 2 things this week leaves out."),
    "approved": ("walkthrough-s037-04d-approved.jpg", "Chat proposal approved: Saturday 24 Oct kept free for the hackathon; Friday 1 h 42 and Sunday 1 h 39; 8 h of 8 h planned."),
    "typed": ("walkthrough-s037-04b-typed-top.jpg", "S037 types the hackathon request into the Plux sidebar on the This week view."),
}
REFS = ["Adobe problem statement, section 4 (the eight change cases).", "docs/demo/CONTRACT.md, case 1: API before and after on the demo state."]

# ------------------------------------------------------------------ the five systems: tokens
SANS_H = "'Helvetica Neue',Helvetica,Arial,sans-serif"
GARA = "'EB Garamond',Garamond,serif"
ALLO = "Allo,system-ui,sans-serif"
SYS = [
 dict(key="ledger", name="Swiss ledger", idea="Helvetica on a 12-column grid. The left margin is a working column: section numbers, key figures and notes live there, so the text column stays calm.",
      body=SANS_H, head=SANS_H, num=SANS_H, size="10pt", lead="1.15",
      c=dict(paper="#fbfaf7", ink="#141414", ink2="#5e5b55", rule="#d9d4ca", acc="#c2611a", accD="#eda461", dark="#1c1d16", s1="#c2611a", s2="#3d6db5", wash="#ece7de", stop="#b3261e"),
      r=0, dot="sq", sw=.25, shot="ledger"),
 dict(key="essay", name="Garamond essay", idea="EB Garamond in one generous column with a wide right margin for sidenotes, small figures and numbers, Tufte-style. Screens break out across text and margin.",
      body=GARA, head=GARA, num=GARA, size="11pt", lead="1.18",
      c=dict(paper="#fdfbf6", ink="#22201c", ink2="#6b655b", rule="#e2dacb", acc="#a94e16", accD="#eda461", dark="#1c1d16", s1="#a94e16", s2="#5b6f8f", wash="#efe8dc", stop="#9e2a1e"),
      r=.8, dot="ring", sw=.3, shot="essay"),
 dict(key="table", name="Card table", idea="The app's own grammar on paper: every subsection is a tile, numbers are chips, data sits on white cards with the family colour. Allo throughout.",
      body=ALLO, head=ALLO, num=ALLO, size="10pt", lead="1.15",
      c=dict(paper="#f6f2ea", ink="#1b1a17", ink2="#625e56", rule="#e4ddd0", acc="#c2611a", accD="#eda461", dark="#1c1d16", s1="#e08a3c", s2="#7fa7e0", wash="#efe9df", stop="#c0392b", tile="#ffffff"),
      r=2, dot="pill", sw=.3, shot="table"),
 dict(key="evidence", name="Evidence board", idea="Every claim opens with its number. Screens carry numbered pins and a magnified detail; before is blue, after is orange, everywhere.",
      body=ALLO, head=ALLO, num=ALLO, size="10pt", lead="1.15",
      c=dict(paper="#fbfaf7", ink="#16171a", ink2="#5a5d63", rule="#dcdde0", acc="#c2611a", accD="#eda461", dark="#1c1d16", s1="#c2611a", s2="#3d6db5", wash="#eceef1", stop="#b3261e"),
      r=1, dot="circle", sw=.3, shot="evidence"),
 dict(key="bands", name="Bands", idea="The page is built from full-width bands: a text band, a dark screen band that matches the app, a warm data band. Big outline numerals mark each subsection.",
      body=SANS_H, head=ALLO, num=ALLO, size="10pt", lead="1.15",
      c=dict(paper="#fbfaf7", ink="#141414", ink2="#5e5b55", rule="#d9d4ca", acc="#c2611a", accD="#eda461", dark="#1c1d16", s1="#c2611a", s2="#4a7cc4", wash="#f3ece2", stop="#b3261e"),
      r=1.2, dot="circle", sw=.3, shot="bands"),
]

# ------------------------------------------------------------------ diagrams: SVG in mm, real <text>, 10 pt minimum (3.6 mm)
FS = 3.6
def svg(T, w, h, title, desc, body, cls="dg"):
    return (f'<svg class="{cls}" role="img" viewBox="0 0 {w} {h}" style="width:{w}mm;max-width:100%;height:auto" '
            f'font-family=\'{T["body"]}\' font-size="{FS}" fill="{T["c"]["ink"]}"><title>{title}</title><desc>{desc}</desc>{body}</svg>')
def mark(T, x, y, col, s=1.5):
    if T["dot"] == "sq":   return f'<rect x="{x-s}" y="{y-s}" width="{2*s}" height="{2*s}" fill="{col}"/>'
    if T["dot"] == "ring": return f'<circle cx="{x}" cy="{y}" r="{s}" fill="none" stroke="{col}" stroke-width=".55"/><circle cx="{x}" cy="{y}" r="{s*.45}" fill="{col}"/>'
    if T["dot"] == "pill": return f'<rect x="{x-2.6}" y="{y-1.5}" width="5.2" height="3" rx="1.5" fill="{col}"/>'
    return f'<circle cx="{x}" cy="{y}" r="{s}" fill="{col}"/>'
def d_cases(T, narrow=False):
    c = T["c"]; b = ""; xs = (34, 44, 54) if narrow else (36, 46, 56); w = 60 if narrow else 84
    for i, n in enumerate(("N01", "C011", "S037")):
        b += f'<text x="{xs[i]}" y="5" text-anchor="middle" font-weight="700">{n}</text>'
    if not narrow: b += f'<text x="63" y="5" font-weight="700">What moves</text>'
    for k, (case, moves) in enumerate(CASES):
        y = 12 + k * 6.6
        b += f'<line x1="0" x2="{w}" y1="{y + 3.2}" y2="{y + 3.2}" stroke="{c["rule"]}" stroke-width="{T["sw"]}"/>'
        b += f'<text x="0" y="{y + 1.25}" fill="{c["stop"] if k == 7 else c["ink"]}">{case}</text>'
        for x in xs:
            b += (mark(T, x, y, c["s1"]) if k < 7 else
                  f'<path d="M{x-1.4} {y-1.4}L{x+1.4} {y+1.4}M{x-1.4} {y+1.4}L{x+1.4} {y-1.4}" stroke="{c["stop"]}" stroke-width=".7"/>')
        if not narrow: b += f'<text x="63" y="{y + 1.25}" fill="{c["stop"] if k == 7 else c["ink2"]}">{moves}</text>'
    return svg(T, w, 66, "Adobe's eight cases on three students", "Seven cases re-plan for N01, C011 and S037 (21 of 24); the impossible edit is refused for all three with the rule named.", b)
def d_dumb(T):
    c = T["c"]; X = lambda v: 24 + v * .11; b = ""
    for v in range(0, 501, 100):
        b += f'<line x1="{X(v)}" x2="{X(v)}" y1="3" y2="38" stroke="{c["rule"]}" stroke-width="{T["sw"]}"/><text x="{X(v)}" y="43" text-anchor="middle" fill="{c["ink2"]}">{v}</text>'
    for k, (n, a, z, h) in enumerate(DUMB):
        y = 9 + k * 12
        b += (f'<line x1="{X(z)}" x2="{X(a)}" y1="{y}" y2="{y}" stroke="{c["s1"]}" stroke-width="1"/>'
              f'<circle cx="{X(a)}" cy="{y}" r="1.4" fill="{c["paper"]}" stroke="{c["s2"]}" stroke-width=".6"/><circle cx="{X(z)}" cy="{y}" r="1.5" fill="{c["s1"]}"/>'
              f'<text x="0" y="{y}" font-weight="700">{n}</text><text x="0" y="{y + 4.2}" fill="{c["ink2"]}">{h}</text>'
              f'<text x="{X(z)}" y="{y - 2.6}" text-anchor="middle" font-weight="700">{z}</text><text x="{X(a)}" y="{y - 2.6}" text-anchor="middle" fill="{c["ink2"]}">{a}</text>')
    return svg(T, 84, 45, "Cut the hours and the week keeps the same share of them", "Minutes in the week before and after case 1: N01 479 to 240, C011 300 to 119, S037 480 to 240.", b)
def d_weekend(T, w=84):
    c = T["c"]; base = 34; b = ""; bw = w * .26; X = [w * .02, w * .37, w * .72]
    r = 0.8 if T["r"] else 0
    for x, day, m, lab in ((X[0], "Fri", 102, "1 h 42"), (X[1], "Sat", 0, ""), (X[2], "Sun", 99, "1 h 39")):
        if m: b += f'<rect x="{x}" y="{base - m * .24}" width="{bw}" height="{m * .24}" rx="{r}" fill="{c["s1"]}"/><text x="{x + bw / 2}" y="{base - m * .24 - 1.6}" text-anchor="middle" font-weight="700">{lab}</text>'
        b += f'<text x="{x + bw / 2}" y="{base + 5}" text-anchor="middle">{day}</text>'
    sx = X[1] + bw / 2
    b += (f'<rect x="{X[1]}" y="{base - 68 * .24}" width="{bw}" height="{68 * .24}" rx="{r}" fill="none" stroke="{c["ink2"]}" stroke-width=".35" stroke-dasharray="1.2 .9"/>'
          f'<text x="{sx}" y="{base - 68 * .24 - 1.6}" text-anchor="middle" fill="{c["ink2"]}">was 1 h 8</text>'
          f'<path d="M{X[1] - .8} {base - 6}H{X[0] + bw + 1}M{X[1] + bw + .8} {base - 6}H{X[2] - 1}" stroke="{c["s2"]}" stroke-width=".6" marker-end="url(#ar{T["key"]})"/>'
          f'<line x1="0" x2="{w}" y1="{base}" y2="{base}" stroke="{c["ink"]}" stroke-width="{T["sw"]}"/>'
          f'<rect x="{sx - 11}" y="{base + 7.4}" width="22" height="5.4" rx="{2.7 if T["r"] else 0}" fill="{c["wash"]}"/><text x="{sx}" y="{base + 11.2}" text-anchor="middle">Hackathon</text>'
          f'<defs><marker id="ar{T["key"]}" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="4" markerHeight="4" orient="auto"><path d="M0 0L6 3L0 6z" fill="{c["s2"]}"/></marker></defs>')
    return svg(T, w, 47, "The weekend after Approve", "Saturday is kept free for the hackathon; its 1 h 8 of study moves to Friday (now 1 h 42) and Sunday (now 1 h 39). The week stays at 480 minutes.", b)
def d_meters(T):
    c = T["c"]; b = ""
    for k, (l, n, N) in enumerate(METERS):
        y = k * 10.4
        b += (f'<text x="0" y="{y + 3.6}">{l}</text><text x="84" y="{y + 3.6}" text-anchor="end" font-weight="700">{n} of {N}</text>'
              f'<rect x="0" y="{y + 5.4}" width="84" height="2.6" rx="{1.3 if T["r"] else 0}" fill="{c["wash"]}"/>'
              f'<rect x="0" y="{y + 5.4}" width="{84 * n / N}" height="2.6" rx="{1.3 if T["r"] else 0}" fill="{c["s1"]}"/>')
    return svg(T, 84, 52, "Tested one change at a time", "Metamorphic tests: " + "; ".join(f"{l}, {n} of {N}" for l, n, N in METERS) + ".", b)
FLOW = [("Student", ("types", "a sentence"), 0), ("Model", ("proposes", "busy_day"), 1), ("Code", ("computes", "the new week"), 0), ("Card", ("shows", "what moves"), 0), ("Approve", ("applies it as", "a new version"), 2)]
def d_flow(T, w=176):
    c = T["c"]; n = len(FLOW); gap = 6; bw = (w - gap * (n - 1)) / n; b = ""
    for i, (a, s, kind) in enumerate(FLOW):
        x = i * (bw + gap)
        fill, tc = ((c["wash"], c["ink"]), (c["s2"], "#fff"), (c["s1"], "#fff"))[kind]
        b += (f'<rect x="{x}" y="2" width="{bw}" height="19" rx="{T["r"] * 1.2}" fill="{fill}"/>'
              f'<text x="{x + 3}" y="8" font-weight="700" fill="{tc}">{a}</text><text x="{x + 3}" y="12.8" fill="{tc}" opacity=".85">{s[0]}</text><text x="{x + 3}" y="17.4" fill="{tc}" opacity=".85">{s[1]}</text>')
        if i < n - 1:
            b += f'<path d="M{x + bw + .8} 11.5H{x + bw + gap - 1}" stroke="{c["ink2"]}" stroke-width=".4" marker-end="url(#fa{T["key"]})"/>'
    b += (f'<text x="0" y="27.5" fill="{c["ink2"]}">The model only proposes; code computes; the student approves; every change can be undone.</text>'
          f'<defs><marker id="fa{T["key"]}" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="4" markerHeight="4" orient="auto"><path d="M0 0L6 3L0 6z" fill="{c["ink2"]}"/></marker></defs>')
    return svg(T, w, 30, "Who moves the week", "Student types a sentence; the model proposes a busy_day change; code computes the new week; a card shows what moves; Approve applies it as a new plan version.", b)

# ------------------------------------------------------------------ shared primitives (each system styles them by CSS)
def shot(key, pins=(), cls="", loupe=None):
    f, alt = SHOTS[key]
    p = "".join(f'<span class="pin" style="left:{x}%;top:{y}%" aria-hidden="true">{n}</span>' for x, y, n in pins)
    lp = ""
    if loupe:  # (x%, y%, zoom) of the detail to magnify
        x, y, z = loupe
        lp = f'<span class="loupe" aria-hidden="true"><img src="{DEMO}{f}" alt="" style="width:{z * 100}%;left:{-x * z + 50}%;top:{-y * z * .625 + 50}%"></span>'
    return f'<div class="shot {cls}"><img src="{DEMO}{f}" alt="{alt}">{p}{lp}</div>'
def fig(inner, cap, cls=""):
    return f'<figure class="{cls}">{inner}<figcaption>{cap}</figcaption></figure>'
H2 = lambda n, t: f'<h2><span class="n">{n}</span> {t}</h2>'
P = lambda t, cls="": f'<p class="{cls}">{t}</p>' if cls else f"<p>{t}</p>"
LIST = "<ul>" + "".join(f"<li><b>{a}</b> {b}</li>" for a, b in L41) + "</ul>"
STATROW = lambda stats=STATS: '<dl class="stats">' + "".join(f"<div><dt>{n}</dt><dd>{l}</dd></div>" for n, l in stats) + "</dl>"
EQB = f'<div class="eq">{EQ}</div>'
CALLOUT = f'<aside class="open"><b>Open</b> {OPEN}</aside>'
TABLE = ('<table class="tb"><caption>Metamorphic tests, one input changed</caption><thead><tr><th>Change</th><th>Expected direction</th><th class="r">Held</th></tr></thead><tbody>'
         '<tr><td>Fewer weekly hours</td><td>load goes down</td><td class="r">97/97</td></tr><tr><td>Better prerequisite score</td><td>plan moves forward</td><td class="r">97/97</td></tr>'
         '<tr><td>Course removed</td><td>planned around</td><td class="r">96/96</td></tr><tr><td>Goal switch</td><td>plan changes</td><td class="r">132/132</td></tr></tbody></table>')
CITE = '<ol class="refs">' + "".join(f"<li>{r}</li>" for r in REFS) + "</ol>"

def head(T, h=46, title="Adaptation", n="4"):
    return (f'<header class="dhead" style="height:{h}mm">'
            + b3.panel("build", "mock_rounds", w=62, h=62, x=146, y=-5, rot=7, cx=.1, cy=.14, cw=.78)
            + f'<p class="kick">Section {n}</p><h1>{title}</h1><p class="lede">{LEDE}</p></header>')
def runhead(T, label="4 · Adaptation"):
    return f'<header class="rbar"><span>{label}</span><span>End-term report · Team 5709</span></header>'
def foot(T, folio, label="4 · Adaptation"):
    return f'<footer class="dfoot"><span class="brand"><img src="{IMG["mark"]}" alt="Plux">End-term report</span><span>{label}<b>{folio}</b></span></footer>'

BASE = """
@font-face{font-family:Allo;src:url(data:font/woff2;base64,%FONT%) format('woff2-variations');font-weight:100 900}
*{box-sizing:border-box;margin:0;padding:0}
.pg{position:relative;width:210mm;height:297mm;overflow:hidden;background:var(--paper);color:var(--ink);font-family:var(--body);font-size:var(--size);line-height:var(--lead);
  -webkit-print-color-adjust:exact;print-color-adjust:exact;display:flex;flex-direction:column;hyphens:auto;font-kerning:normal;font-variant-numeric:lining-nums}
.pg .a{position:absolute}.pg img{display:block;max-width:100%}
.pg .body{flex:1;min-height:0;position:relative}
.pg p+p{margin-top:.45em}.pg em.hl{font-style:normal;color:var(--accD)}
.pg code{font-family:ui-monospace,Menlo,monospace;font-size:.92em}
.pg .dhead{position:relative;flex:none;overflow:hidden;background:var(--dark);color:#f4f1ec;padding:12mm 17mm 0}
.pg .dhead::after{content:"";position:absolute;inset:0;background:radial-gradient(60% 90% at 88% 0%,rgb(216 162 94 / .16),transparent 70%);pointer-events:none}
.pg .dhead .kick{font-family:var(--head);font-size:10pt;font-weight:640;color:var(--accD);letter-spacing:.02em}
.pg .dhead h1{font-family:var(--head);font-weight:640;font-size:24pt;letter-spacing:-.03em;line-height:1;margin-top:1.4mm}
.pg .dhead .lede{font-family:var(--head);width:122mm;font-size:16pt;line-height:1.15;font-weight:560;letter-spacing:-.015em;margin-top:4mm}
.pg .rbar{flex:none;height:11mm;background:var(--dark);color:rgb(244 241 236 / .62);display:flex;align-items:center;justify-content:space-between;padding:0 17mm;font-size:10pt;font-family:var(--head)}
.pg .rbar span:first-child{color:#f4f1ec}
.pg .dfoot{flex:none;height:12mm;background:var(--dark);color:rgb(244 241 236 / .62);display:flex;align-items:center;justify-content:space-between;padding:0 17mm;font-size:10pt;font-family:var(--head)}
.pg .dfoot .brand{display:flex;align-items:center;gap:2.4mm}.pg .dfoot img{height:3.6mm}.pg .dfoot b{color:#f4f1ec;margin-left:6mm;font-weight:640}
.pg .shot{position:relative}.pg .shot>img{width:100%}
.pg .pin{position:absolute;transform:translate(-50%,-50%);width:5.4mm;height:5.4mm;display:grid;place-items:center;font:700 10pt/1 var(--head);color:#fff;background:var(--acc)}
.pg .loupe{position:absolute;overflow:hidden}.pg .loupe img{position:absolute;max-width:none}
.pg math{font-size:11pt}
.pg table{border-collapse:collapse;width:100%}.pg td,.pg th{text-align:left;padding:1.3mm 0;vertical-align:top}.pg .r{text-align:right}
.pg caption{text-align:left}
.pg ul{list-style:none}.pg ol.refs{padding-left:5mm}
/* the primitives sheet */
.pg.spec{padding:12mm 14mm 10mm;display:block;height:auto;min-height:297mm}
.spec .tag{font:600 7.5pt/1.2 ui-monospace,Menlo,monospace;color:var(--ink2);letter-spacing:.02em;text-transform:none;margin-bottom:1.4mm;display:block}
.spec .sw{display:grid;grid-template-columns:repeat(6,1fr);gap:2mm}.spec .sw div{height:11mm;border-radius:calc(var(--r) * 1mm);padding:1.2mm 1.6mm;font:600 7.5pt/1.15 ui-monospace,Menlo,monospace;display:flex;flex-direction:column;justify-content:flex-end}
.spec .cell{break-inside:avoid;margin-bottom:5mm}
.spec h1.sys{font-family:var(--head);font-size:20pt;letter-spacing:-.02em;line-height:1;font-weight:640}
.spec .idea{color:var(--ink2);margin:2mm 0 5mm;max-width:150mm}
.spec .grid2{display:grid;grid-template-columns:1fr 1fr;gap:0 8mm}
.spec .ts div{display:flex;gap:4mm;align-items:baseline;border-top:.2mm solid var(--rule);padding:1.4mm 0}
.spec .ts .tag{width:34mm;flex:none;margin:0}
"""
# per-system CSS: tokens + how each primitive looks + the page architecture
CSS = {}
CSS["ledger"] = """
.ledger h2{font-size:12.5pt;font-weight:700;letter-spacing:-.01em;line-height:1.1;margin:0 0 2mm}
.ledger h2 .n{display:none}
.ledger .sub{display:grid;grid-template-columns:30mm 1fr;gap:0 6mm;border-top:.6mm solid var(--ink);padding-top:2.6mm;margin-top:5mm}
.ledger .sub>.m{font-size:10pt;color:var(--ink2)}.ledger .sub>.m .big{font-size:26pt;font-weight:700;letter-spacing:-.04em;line-height:.9;color:var(--acc);display:block;margin-bottom:2mm}
.ledger .sub>.m .note{display:block;border-top:.2mm solid var(--rule);padding-top:1.4mm;margin-top:2mm}
.ledger .cols{column-count:2;column-gap:6mm}
.ledger .stats{display:grid;grid-template-columns:30mm repeat(4,1fr);gap:0 5mm;padding:5mm 17mm 0}
.ledger .stats::before{content:"At a glance";font-weight:700;padding-top:1.6mm;border-top:.6mm solid var(--ink)}
.ledger .stats div{border-top:.2mm solid var(--ink);padding-top:1.6mm}
.ledger .stats dt{font-size:22pt;font-weight:700;letter-spacing:-.04em;line-height:1;color:var(--acc)}.ledger .stats dd{color:var(--ink2);margin-top:1mm}
.ledger .body{padding:0 17mm}
.ledger ul li{padding-left:4mm;text-indent:-4mm}.ledger ul li::before{content:"– ";color:var(--acc)}
.ledger figure{margin-top:3mm;break-inside:avoid}.ledger figcaption{font-size:10pt;color:var(--ink2);margin-top:1.4mm;padding-top:1.2mm;border-top:.2mm solid var(--rule)}
.ledger .shot>img{box-shadow:0 .6mm 2.4mm rgb(0 0 0 / .22)}
.ledger .pin{border-radius:0;background:var(--ink)}
.ledger .pair{display:grid;grid-template-columns:1fr 1fr;gap:5mm}
.ledger .open{border-left:.8mm solid var(--acc);padding:1mm 0 1mm 3mm;margin-top:3mm}.ledger .open b{color:var(--acc)}
.ledger .eq{padding:2mm 0;border-top:.2mm solid var(--rule);border-bottom:.2mm solid var(--rule);margin:2mm 0}
.ledger .tb{break-inside:avoid}.ledger .tb th{border-bottom:.4mm solid var(--ink);font-weight:700}.ledger .tb td{border-bottom:.2mm solid var(--rule)}.ledger .tb caption{font-weight:700;padding-bottom:1.4mm}
"""
CSS["essay"] = """
.essay{font-feature-settings:"onum" 0,"lnum" 1,"kern" 1}
.essay .body{padding:0 17mm 0 17mm}
.essay .row{display:grid;grid-template-columns:112mm 1fr;gap:0 7mm;margin-top:4.5mm}
.essay .row>.side{font-size:10pt;line-height:1.2;color:var(--ink2)}
.essay .side figure{margin:0 0 3mm}.essay .side .big{font-size:24pt;line-height:1;color:var(--acc);font-style:italic;display:block}
.essay h2{font-size:15pt;font-weight:500;font-style:italic;line-height:1.1;margin-bottom:1.6mm;letter-spacing:-.005em}
.essay h2 .n{font-style:normal;font-variant:small-caps;color:var(--acc);font-weight:600;margin-right:1.2mm;font-size:12pt}
.essay p{text-align:justify}
.essay .lede2{font-size:12.5pt;line-height:1.3;font-style:italic;color:var(--ink2)}
.essay .stats{display:flex;flex-direction:column;gap:3mm}
.essay .stats dt{font-size:22pt;line-height:1;color:var(--acc);font-weight:500}.essay .stats dd{font-size:10pt;color:var(--ink2);font-style:italic}
.essay ul li{margin:.8mm 0 0 4mm;text-indent:-4mm}.essay ul li::before{content:"❧ ";color:var(--acc)}
.essay figure.wide{margin-top:4mm}.essay figcaption{font-size:10pt;font-style:italic;color:var(--ink2);margin-top:1.4mm}
.essay .shot>img{border-radius:1.6mm;box-shadow:0 1.6mm 5mm -1mm rgb(60 40 20 / .35)}
.essay .pair{display:grid;grid-template-columns:1fr 1fr;gap:5mm}
.essay .pin{border-radius:50%;background:var(--acc);font-family:var(--body);font-style:italic}
.essay .open{font-style:italic;margin-top:3mm;padding-left:4mm;border-left:.3mm solid var(--acc)}.essay .open b{font-style:normal;font-variant:small-caps;color:var(--acc)}
.essay .eq{text-align:center;margin:2.4mm 0}
.essay .tb{font-size:10.5pt}.essay .tb th{font-weight:500;font-style:italic;border-bottom:.25mm solid var(--ink)}.essay .tb td{border-bottom:.15mm solid var(--rule)}.essay .tb caption{font-variant:small-caps;letter-spacing:.04em;color:var(--acc)}
"""
CSS["table"] = """
.table .body{padding:5mm 12mm 0}
.table .tiles{column-count:2;column-gap:4mm}
.table .tile{background:var(--tile);border-radius:2mm;padding:4mm 4.4mm;margin-bottom:4mm;break-inside:avoid;box-shadow:0 .3mm 1.2mm rgb(40 30 10 / .08)}
.table .tile.warm{background:linear-gradient(180deg,#fff3e6,#fff)}
.table h2{font-size:12.5pt;font-weight:660;letter-spacing:-.015em;line-height:1.1;margin-bottom:2mm;display:flex;gap:2mm;align-items:center}
.table h2 .n{font-size:10pt;background:var(--acc);color:#fff;border-radius:99px;padding:.6mm 2.2mm;font-weight:700}
.table .stats{display:grid;grid-template-columns:repeat(4,1fr);gap:3mm;padding:0 12mm;margin-top:5mm}
.table .stats div{background:var(--tile);border-radius:2mm;padding:3mm 3.4mm;box-shadow:0 .3mm 1.2mm rgb(40 30 10 / .08);border-top:1.2mm solid var(--s1)}
.table .stats div:nth-child(2){border-top-color:var(--stop)}.table .stats div:nth-child(3){border-top-color:#d9b44a}.table .stats div:nth-child(4){border-top-color:var(--s2)}
.table .stats dt{font-size:20pt;font-weight:700;letter-spacing:-.04em;line-height:1}.table .stats dd{color:var(--ink2);margin-top:1mm}
.table ul li{background:var(--wash);border-radius:1.4mm;padding:1.6mm 2.4mm;margin-top:1.6mm}
.table figure{margin-top:3mm}.table figcaption{font-size:10pt;color:var(--ink2);margin-top:1.6mm;display:flex;gap:1.6mm}
.table figcaption::before{content:"";flex:none;width:1.2mm;border-radius:1mm;background:var(--s1)}
.table .shot>img{border-radius:2.4mm;box-shadow:0 2mm 6mm -1.4mm rgb(194 97 26 / .45)}
.table .pin{border-radius:99px;background:var(--s1)}
.table .open{background:#fdf1e4;border-radius:2mm;padding:3mm 3.6mm}.table .open b{background:var(--acc);color:#fff;border-radius:99px;padding:.3mm 2mm;margin-right:1mm}
.table .eq{background:var(--wash);border-radius:1.6mm;padding:2.4mm;text-align:center;margin:2mm 0}
.table .tb td,.table .tb th{padding:1.4mm 1.6mm}.table .tb tbody tr:nth-child(odd){background:var(--wash)}.table .tb th{color:var(--ink2);font-weight:600}.table .tb caption{font-weight:660;margin-bottom:1.4mm}
"""
CSS["evidence"] = """
.evidence .body{padding:0 15mm}
.evidence .claim{display:grid;grid-template-columns:36mm 1fr;gap:0 6mm;margin-top:5mm;padding-top:3mm;border-top:.25mm solid var(--rule)}
.evidence .claim>.num{font-size:30pt;font-weight:720;letter-spacing:-.05em;line-height:.9;color:var(--acc)}
.evidence .claim>.num small{display:block;font-size:10pt;letter-spacing:0;font-weight:500;color:var(--ink2);margin-top:1.6mm;line-height:1.2}
.evidence h2{font-size:12.5pt;font-weight:680;letter-spacing:-.01em;line-height:1.1;margin-bottom:1.6mm}
.evidence h2 .n{color:var(--s2);font-weight:700;margin-right:1mm}
.evidence .stats{display:grid;grid-template-columns:repeat(4,1fr);margin:5mm 15mm 0;border:.25mm solid var(--rule);border-radius:1mm}
.evidence .stats div{padding:3mm 3.4mm}.evidence .stats div+div{border-left:.25mm solid var(--rule)}
.evidence .stats dt{font-size:20pt;font-weight:720;letter-spacing:-.045em;line-height:1;color:var(--ink)}.evidence .stats dd{color:var(--ink2);margin-top:1mm}
.evidence .stats div:first-child dt{color:var(--acc)}
.evidence ul li{position:relative;padding-left:4mm;margin-top:1mm}.evidence ul li::before{content:"";position:absolute;left:0;top:1.3mm;width:1.8mm;height:1.8mm;border-radius:50%;background:var(--s1)}
.evidence figure{margin-top:3mm}.evidence figcaption{font-size:10pt;color:var(--ink2);margin-top:1.4mm}
.evidence figcaption .src{display:block;font:500 8pt/1.3 ui-monospace,Menlo,monospace;color:var(--ink2);opacity:.8}
.evidence .shot>img{border-radius:1mm;box-shadow:0 .8mm 3mm rgb(0 0 0 / .2)}
.evidence .pin{border-radius:50%;background:var(--acc);box-shadow:0 0 0 .7mm #fff}
.evidence .loupe{width:42%;aspect-ratio:1.6;right:2.4mm;bottom:2.4mm;border-radius:1mm;box-shadow:0 0 0 .7mm #fff,0 1.6mm 5mm rgb(0 0 0 / .35)}
.evidence .key{display:flex;gap:4mm;font-size:10pt;color:var(--ink2);margin-top:1mm}.evidence .key i{display:inline-block;width:2.4mm;height:2.4mm;border-radius:50%;margin-right:1.2mm;vertical-align:-.2mm}
.evidence .pair{display:grid;grid-template-columns:1fr 1fr;gap:4mm}
.evidence .open{background:var(--wash);border-radius:1mm;padding:2.6mm 3.4mm;margin-top:3mm}.evidence .open b{color:var(--s2)}
.evidence .eq{border-left:.8mm solid var(--s2);padding:2mm 0 2mm 4mm;margin:2mm 0}
.evidence .tb th{font-weight:680;border-bottom:.3mm solid var(--ink)}.evidence .tb td{border-bottom:.2mm solid var(--rule)}.evidence .tb td.r{font-weight:700;color:var(--acc)}.evidence .tb caption{font-weight:680;padding-bottom:1.4mm}
"""
CSS["bands"] = """
.bands h2{font-family:var(--head);font-size:15pt;font-weight:640;letter-spacing:-.025em;line-height:1.05;margin-bottom:2mm;display:flex;align-items:baseline;gap:2.4mm}
.bands h2 .n{font-size:22pt;font-weight:800;color:transparent;-webkit-text-stroke:.3mm var(--acc);letter-spacing:-.03em}
.bands .band{padding:5mm 17mm}
.bands .band.dark{background:var(--dark);color:#f4f1ec;padding:6mm 17mm}
.bands .band.dark figcaption{color:rgb(244 241 236 / .7)}
.bands .band.warm{background:var(--wash)}
.bands .c3{display:grid;grid-template-columns:repeat(3,1fr);gap:0 6mm}.bands .c2{display:grid;grid-template-columns:1fr 1fr;gap:0 7mm}
.bands .stats{display:grid;grid-template-columns:repeat(4,1fr);gap:0 6mm;padding:5mm 17mm;background:var(--wash)}
.bands .stats dt{font-family:var(--head);font-size:24pt;font-weight:700;letter-spacing:-.045em;line-height:1;color:var(--acc)}.bands .stats dd{color:var(--ink2);margin-top:1mm}
.bands ul li{padding-left:3.4mm;position:relative;margin-top:1mm}.bands ul li::before{content:"";position:absolute;left:0;top:1.6mm;width:1.6mm;height:1.6mm;background:var(--acc)}
.bands figure{margin:0}.bands figcaption{font-size:10pt;color:var(--ink2);margin-top:1.6mm}
.bands .shot>img{border-radius:1.2mm}
.bands .pin{border-radius:1mm;background:var(--acc)}
.bands .open{border-top:.6mm solid var(--acc);padding-top:2mm;margin-top:3mm}.bands .open b{color:var(--acc)}
.bands .eq{margin:2mm 0;padding:2.4mm 3mm;background:#fff;border-radius:1.2mm}
.bands .tb th{font-family:var(--head);font-weight:640;border-bottom:.3mm solid var(--ink)}.bands .tb td{border-bottom:.2mm solid var(--rule)}.bands .tb caption{font-family:var(--head);font-weight:640;padding-bottom:1.4mm}
"""

def tokens_css(T):
    c = T["c"]
    return (f'--paper:{c["paper"]};--ink:{c["ink"]};--ink2:{c["ink2"]};--rule:{c["rule"]};--acc:{c["acc"]};--accD:{c["accD"]};--dark:{c["dark"]};'
            f'--s1:{c["s1"]};--s2:{c["s2"]};--wash:{c["wash"]};--stop:{c["stop"]};--tile:{c.get("tile", "#fff")};'
            f'--body:{T["body"]};--head:{T["head"]};--size:{T["size"]};--lead:{T["lead"]};--r:{T["r"]}')

# ------------------------------------------------------------------ the pages, one architecture per system
def ledger(T):
    op = (head(T) + STATROW() + '<div class="body">'
          + f'<section class="sub"><div class="m"><span class="big">4.1</span>21 of 24 re-plan; 3 refused.<span class="note">One reset per case, recorded through the API and the screens.</span></div>'
          + f'<div>{H2("4.1", T41)}<div class="cols">{P(P41)}{LIST}{P(P41B)}{fig(d_cases(T), "21 of 24 case changes re-plan; 3 are refused with the rule named.")}</div></div></section>'
          + f'<section class="sub"><div class="m"><span class="big">−60%</span>C011: 300 → 119 min.</div>'
          + f'<div>{H2("", "The week follows the hours")}{P(P41C)}'
          + fig('<div class="pair">' + shot("before", [(26, 22, 1)]) + shot("after", [(26, 22, 1), (88, 47, 2)]) + "</div>",
                "C011 cuts the week from 5 hours to 2. <b>1</b> the week's total; <b>2</b> every course keeps a session.") + "</div></section></div>" + foot(T, 9))
    rn = (runhead(T) + '<div class="body" style="padding-top:1mm">'
          + f'<section class="sub"><div class="m"><span class="big">1</span>sentence, one Approve.<span class="note">Nothing moves until the student approves.</span></div>'
          + f'<div>{H2("4.2", T42)}<div class="cols">{P(P42)}{P(P42B)}</div>'
          + '<div style="display:grid;grid-template-columns:1fr 60mm;gap:5mm;align-items:end">'
          + fig(shot("approved", [(14, 39, 1), (68, 49, 2)]), "<b>1</b> the proposal, approved; <b>2</b> Saturday kept free.")
          + fig(d_weekend(T, 60), "Its 1 h 8 moves to Friday and Sunday; the week keeps 480 min.") + "</div></div></section>"
          + f'<section class="sub"><div class="m"><span class="big">0.20</span>the mismatch line.</div><div>{H2("4.3", T43)}{P(P43)}{EQB}{P(P43B)}</div></section>'
          + f'<section class="sub"><div class="m"><span class="big">132</span>students, one change each.</div><div>{H2("4.5", T45)}<div class="cols">{P(P45)}{TABLE}</div>{CALLOUT}</div></section>'
          + "</div>" + foot(T, 10))
    return op, rn

def essay(T):
    op = (head(T) + '<div class="body">'
          + f'<div class="row"><div><p class="lede2">{LEDE2}</p></div><div class="side">{STATROW(STATS[:2])}</div></div>'
          + f'<div class="row"><div>{H2("4.1", T41)}{P(P41)}{LIST}{P(P41B)}</div><div class="side">{fig(d_cases(T, True), "Seven cases re-plan on all three students; the impossible edit is refused.")}</div></div>'
          + f'<div class="row"><div><div class="pair">{shot("before")}{shot("after")}</div></div><div class="side"><figcaption>C011 cuts the week from five hours to two (left, right); the week shrinks with it, and nothing is silently dropped.</figcaption></div></div>'
          + f'<div class="row"><div>{H2("", "The week follows the hours")}{P(P41C)}</div><div class="side"><span class="big">300 → 119</span>minutes in C011’s week after the cut.</div></div>'
          + "</div>" + foot(T, 9))
    rn = (runhead(T) + '<div class="body">'
          + f'<div class="row"><div>{H2("4.2", T42)}{P(P42)}{P(P42B)}</div><div class="side">{STATROW(STATS[2:3])}</div></div>'
          + f'<div class="row"><div>{shot("approved", [(14, 39, 1), (68, 49, 2)])}</div><div class="side">{fig(d_weekend(T, 57), "<i>1</i> the proposal, approved; <i>2</i> Saturday kept free. Its study moves to Friday and Sunday.")}</div></div>'
          + f'<div class="row"><div>{H2("4.3", T43)}{P(P43)}{EQB}{P(P43B)}</div><div class="side"><span class="big">n ≥ 4</span>tested answers before Plux says interest and evidence disagree.</div></div>'
          + f'<div class="row"><div>{H2("4.5", T45)}{P(P45)}{TABLE}</div><div class="side">{CALLOUT}</div></div>'
          + "</div>" + foot(T, 10))
    return op, rn

def table(T):
    op = (head(T) + STATROW() + '<div class="body"><div class="tiles">'
          + f'<section class="tile">{H2("4.1", T41)}{P(P41)}{LIST}</section>'
          + f'<section class="tile">{fig(d_cases(T), "21 of 24 re-plan; 3 refused, rule named.")}</section>'
          + f'<section class="tile">{P(P41B)}</section>'
          + f'<section class="tile warm">{H2("", "The week follows the hours")}{P(P41C)}{fig(shot("after", [(26, 22, 1)]), "After: 1 h 59 of 2 h, every course kept.")}</section>'
          + f'<section class="tile">{fig(d_dumb(T), "Cut the hours and the week keeps the same share.")}</section>'
          + "</div></div>" + foot(T, 9))
    rn = (runhead(T) + '<div class="body"><div class="tiles">'
          + f'<section class="tile warm">{H2("4.2", T42)}{P(P42)}</section>'
          + f'<section class="tile">{fig(shot("approved", [(14, 39, 1), (68, 49, 2)]), "1 proposal approved, 2 Saturday kept free.")}</section>'
          + f'<section class="tile">{fig(d_weekend(T), "The weekend after Approve.")}{P(P42B)}</section>'
          + f'<section class="tile">{H2("4.3", T43)}{P(P43)}{EQB}{P(P43B)}</section>'
          + f'<section class="tile">{H2("4.5", T45)}{fig(d_meters(T), "Each change, checked for its direction.")}</section>'
          + f'<section class="tile">{CALLOUT}</section>'
          + "</div></div>" + foot(T, 10))
    return op, rn

def evidence(T):
    key = f'<div class="key"><span><i style="background:{T["c"]["s2"]}"></i>before</span><span><i style="background:{T["c"]["s1"]}"></i>after</span></div>'
    op = (head(T) + STATROW() + '<div class="body">'
          + f'<section class="claim"><div class="num">21/24<small>cases re-plan from the student’s own data</small></div><div>{H2("4.1", T41)}{P(P41)}'
          + f'<div style="display:grid;grid-template-columns:1fr 60mm;gap:6mm;margin-top:2mm"><div>{LIST}{P(P41B)}</div>{fig(d_cases(T, True), "The impossible edit is refused on all three.<span class=src>API on the demo state</span>")}</div></div></section>'
          + f'<section class="claim"><div class="num">−60%<small>C011’s week after cutting 5 h to 2 h</small></div><div>{H2("", "The week follows the hours")}{P(P41C)}'
          + f'<div class="pair" style="margin-top:2mm">{fig(shot("after", [(42, 20, 1)], loupe=(42, 20, 3.2)), "After: 1 h 59 of 2 h; the loupe shows the total.")}{fig(d_dumb(T) + key, "Each week keeps the share of its hours.<span class=src>docs/demo/CONTRACT.md, case 1</span>")}</div></div></section>'
          + "</div>" + foot(T, 9))
    rn = (runhead(T) + '<div class="body">'
          + f'<section class="claim"><div class="num">480<small>of 480 minutes kept around a hackathon</small></div><div>{H2("4.2", T42)}'
          + f'<div style="display:grid;grid-template-columns:1fr 84mm;gap:6mm"><div>{P(P42)}</div>{fig(shot("approved", [(14, 39, 1), (68, 49, 2)], loupe=(14, 39, 3)), "<b>1</b> proposal, approved (magnified); <b>2</b> Saturday kept free.<span class=src>walkthrough S037, step 04d</span>")}</div>'
          + f'{P(P42B)}</div></section>'
          + f'<section class="claim"><div class="num">0.20<small>the line where interest and evidence part</small></div><div>{H2("4.3", T43)}{P(P43)}{EQB}{P(P43B)}</div></section>'
          + f'<section class="claim"><div class="num">132<small>students, one input changed at a time</small></div><div>{H2("4.5", T45)}'
          + f'<div style="display:grid;grid-template-columns:1fr 84mm;gap:6mm"><div>{P(P45)}{CALLOUT}</div>{fig(d_meters(T), "Every check held its direction.")}</div></div></section>'
          + "</div>" + foot(T, 10))
    return op, rn

def bands(T):
    op = (head(T) + STATROW() + '<div class="body">'
          + f'<section class="band">{H2("4.1", T41)}<div class="c2"><div>{P(P41)}</div><div>{P(P41B)}</div></div></section>'
          + f'<section class="band warm"><div class="c2">{fig(d_cases(T), "21 of 24 re-plan; 3 refused, rule named.")}<div>{LIST}</div></div></section>'
          + f'<section class="band dark"><div class="c2">{fig(shot("before"), "Before: C011 has 5 h a week, 300 min planned.")}{fig(shot("after"), "After: 2 h a week, 119 min. The week follows the hours, and every course is kept.")}</div></section>'
          + "</div>" + foot(T, 9))
    rn = (runhead(T) + '<div class="body">'
          + f'<section class="band">{H2("4.2", T42)}<div class="c2"><div>{P(P42)}</div><div>{P(P42B)}</div></div></section>'
          + f'<section class="band dark"><div style="display:grid;grid-template-columns:116mm 1fr;gap:6mm;align-items:end">{shot("approved", [(14, 39, 1), (68, 49, 2)])}'
          + f'<figure><figcaption>1 the proposal, approved; 2 Saturday kept free, its 1 h 8 moved to Friday and Sunday. The week keeps all 480 minutes.</figcaption></figure></div></section>'
          + f'<section class="band warm"><div class="c2"><div>{H2("4.3", T43)}{P(P43)}{EQB}</div><div>{H2("4.5", T45)}{d_meters(T)}</div></div></section>'
          + f'<section class="band">{d_flow(T)}{CALLOUT}</section>'
          + "</div>" + foot(T, 10))
    return op, rn
BUILD = dict(ledger=ledger, essay=essay, table=table, evidence=evidence, bands=bands)

# ------------------------------------------------------------------ the primitives sheet
def spec(T):
    c = T["c"]
    sw = "".join(f'<div style="background:{v};color:{"#fff" if k in ("ink", "dark", "acc", "s1", "s2", "stop", "ink2") else c["ink"]}">{k}<br>{v}</div>' for k, v in c.items())
    ts = [("display / section", f'<span style="font-family:{T["head"]};font-size:24pt;font-weight:640;letter-spacing:-.03em;line-height:1">Adaptation</span>', "24 pt · 640 · −3%"),
          ("lede (on dark head)", f'<span style="font-family:{T["head"]};font-size:16pt;font-weight:560;letter-spacing:-.015em;line-height:1.15">moves for the <span style="color:{c["acc"]}">right reasons</span></span>', "16 pt · 560 · accent phrase"),
          ("h2 / numbered", H2("4.1", "One sentence moves the week"), "see the system's h2"),
          ("stat", f'<dl class="stats" style="all:unset"><dt style="font-family:{T["num"]};font-size:22pt;font-weight:700;color:{c["acc"]};letter-spacing:-.04em;line-height:1">480/480</dt></dl>', "22–30 pt · accent"),
          ("body", f'<span>{P42[:120]}…</span>', f'{T["size"]} / {T["lead"]}'),
          ("caption", '<span style="font-size:10pt;color:var(--ink2)">One sentence keeps Saturday free.</span>', "10 pt · ink2 · one sentence")]
    tsh = "".join(f'<div><span class="tag">{a}<br>{z}</span>{b}</div>' for a, b, z in ts)
    gridsvg = (f'<svg viewBox="0 0 70 99" style="width:46mm" role="img"><title>Page grid</title><rect width="70" height="99" fill="#fff" stroke="{c["rule"]}" stroke-width=".3"/>'
               f'<rect width="70" height="17" fill="{c["dark"]}"/><rect y="95" width="70" height="4" fill="{c["dark"]}"/>'
               + {"ledger": '<rect x="5.7" y="20" width="10" height="72" fill="#c2611a" opacity=".25"/><rect x="18" y="20" width="22" height="72" fill="#999" opacity=".2"/><rect x="42" y="20" width="22" height="72" fill="#999" opacity=".2"/>',
                  "essay": '<rect x="5.7" y="20" width="37" height="72" fill="#999" opacity=".2"/><rect x="45" y="20" width="19" height="72" fill="#a94e16" opacity=".25"/>',
                  "table": '<rect x="4" y="20" width="30" height="30" rx="1" fill="#999" opacity=".2"/><rect x="36" y="20" width="30" height="20" rx="1" fill="#999" opacity=".2"/><rect x="4" y="52" width="30" height="40" rx="1" fill="#e08a3c" opacity=".25"/><rect x="36" y="42" width="30" height="50" rx="1" fill="#999" opacity=".2"/>',
                  "evidence": '<rect x="5" y="20" width="12" height="72" fill="#c2611a" opacity=".25"/><rect x="19" y="20" width="46" height="72" fill="#999" opacity=".2"/>',
                  "bands": '<rect y="20" width="70" height="18" fill="#999" opacity=".2"/><rect y="40" width="70" height="26" fill="#1c1d16"/><rect y="68" width="70" height="24" fill="#f3ece2"/>'}[T["key"]]
               + "</svg>")
    prim = [("stat row · dl.stats", STATROW()), ("callout · aside.open", CALLOUT), ("equation · MathML", EQB),
            ("list · ul", "<ul>" + "".join(f"<li><b>{a}</b> {b}</li>" for a, b in L41[:2]) + "</ul>"), ("table · table.tb", TABLE),
            ("screen · .shot + .pin", fig(shot("approved", [(14, 39, 1), (68, 49, 2)], loupe=(14, 39, 3) if T["key"] == "evidence" else None), "Screen with numbered pins.")),
            ("diagram · svg.dg", fig(d_dumb(T), "Dumbbell: hollow before, solid after.")), ("diagram · svg.dg", fig(d_meters(T), "Meters: share of checks that held.")),
            ("flow · svg.dg", d_flow(T, 84 * 2 + 8)), ("references · ol.refs", CITE)]
    ph = "".join(f'<div class="cell"{" style=grid-column:1/-1" if ("flow" in a or "stat" in a) else ""}><span class="tag">{a}</span>{b}</div>' for a, b in prim)
    return (f'<section class="pg spec {T["key"]}" style="{tokens_css(T)}" aria-label="Design system {T["name"]}: primitives">'
            f'<span class="tag">system · {T["key"]} · body {T["body"].split(",")[0]} {T["size"]}/{T["lead"]} · radius {T["r"]} mm · marks {T["dot"]}</span>'
            f'<h1 class="sys">{T["name"]}</h1><p class="idea">{T["idea"]}</p>'
            f'<div style="display:grid;grid-template-columns:1fr 46mm;gap:8mm"><div><span class="tag">colour tokens</span><div class="sw">{sw}</div>'
            f'<div class="ts" style="margin-top:4mm">{tsh}</div></div><div><span class="tag">page grid</span>{gridsvg}'
            f'<span class="tag" style="margin-top:3mm">header · footer</span><div style="height:7mm;background:{c["dark"]};border-radius:{T["r"]}mm;color:#f4f1ec;font-size:9pt;display:flex;align-items:center;padding:0 3mm">4 · Adaptation</div></div></div>'
            f'<div class="grid2" style="margin-top:5mm">{ph}</div></section>')

# ------------------------------------------------------------------ write
FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400..800;1,400..800&display=swap" rel="stylesheet">'
css = BASE.replace("%FONT%", FONT) + "".join(CSS.values())
PRINT = "@page{size:210mm 297mm;margin:0}body{margin:0}.pg{break-after:page}"
SHELL = b4.SHELL + ".sys-h{margin:34px 0 4px;font-size:18px;font-weight:600}.sys-p{color:rgb(244 241 236 / .62);font-size:14px;margin-bottom:14px;max-width:90ch}.grid{grid-template-columns:repeat(3,1fr)}"
PROBE = """<script>document.fonts.ready.then(()=>setTimeout(()=>{const o=[...document.querySelectorAll('.pg:not(.spec)')].map((p,i)=>{const b=p.querySelector('.body');const d=Math.round(Math.max(...[...b.querySelectorAll('p,li,figure,table,h2,aside,svg')].map(e=>e.getBoundingClientRect().bottom))-b.getBoundingClientRect().bottom);return d>1?'page'+(i+2)+':+'+d+'px':''}).filter(Boolean);document.body.dataset.overflow=o.join(',')||'none'},200))</script>"""
tokens_all = {}
index = ""
for n, T in enumerate(SYS, 1):
    op, rn = BUILD[T["key"]](T)
    st = tokens_css(T)
    pages = [("Primitives", spec(T)),
             ("Section opener", f'<section class="pg {T["key"]}" style="{st}" aria-label="Section 4 opener, page 9">{op}</section>'),
             ("Running page", f'<section class="pg {T["key"]}" style="{st}" aria-label="Section 4, page 10">{rn}</section>')]
    doc = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>System {n}: {T["name"]}</title>{FONTS}'
           f'<script type="application/json" id="design-tokens">{json.dumps({k: T[k] for k in ("key", "name", "idea", "body", "head", "size", "lead", "r", "dot", "c")})}</script>'
           f'<style>{css}{PRINT}</style></head><body>{"".join(p for _, p in pages)}{PROBE}</body></html>')
    (out / f"system-{n}-{T['key']}.html").write_text(doc)
    tokens_all[T["key"]] = {k: T[k] for k in ("name", "idea", "body", "head", "size", "lead", "r", "dot", "c")}
    figs = "".join(f'<figure><div class="fit">{p}</div><figcaption><b>{n}.{i + 1} · {nm}</b></figcaption></figure>' for i, (nm, p) in enumerate(pages))
    index += f'<h2 class="sys-h">{n} · {T["name"]}</h2><p class="sys-p">{T["idea"]} <a style="color:#eda461" href="system-{n}-{T["key"]}.html">open full size</a></p><div class="grid">{figs}</div>'
(out / "tokens.json").write_text(json.dumps(tokens_all, indent=1))
(out / "index.html").write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Five inside-page systems</title>{FONTS}'
                                f'<style>{css}{SHELL}</style></head><body><div class="wrap"><h1>Five inside-page systems, light</h1>{index}</div></body></html>')
print("ok")
