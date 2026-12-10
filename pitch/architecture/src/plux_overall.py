"""One-page overall architecture for Plux: three layers (one turn, knowledge & data, core loop) plus a scale strip.
Writes ../plux-overall.svg and ../plux-overall.html (with the doodle / Agentation review layer)."""
import os
from plux_lib import *  # noqa: F401,F403

os.chdir(os.path.dirname(os.path.abspath(__file__)))
W, H = 2400, 1340
P, X0, CW, CH = 318, 110, 270, 150


def cx(i):
    return X0 + i * P


S = Sheet()

# ---- title block
S.rect(54, 40, 104, 104, LIME, INK, rx=52, sw=2)
S.text(106, 114, "P", 60, 800, INK, "middle")
S.rect(178, 40, 520, 104, "#0E2A1D", INK, rx=18)
S.text(204, 88, "PLUX", 42, 800, LIME, ls=8)
S.text(204, 128, "ARCHITECTURE", 31, 800, LIME, ls=6)
S.para(730, 80, "A study buddy: one agent, checked by code, grounded in a knowledge graph.", 620, 20, 600)
S.para(730, 136, "Model proposes, code checks, the student decides.", 620, 16, 400, MUTED)

# ---- tech stack (right)
rows = [("Backend & data", [("python", "Python 3.12"), ("fastapi", "FastAPI"), ("postgresql", "Postgres 16"),
                            ("t:pg", "pgvector 0.8"), ("t:CP", "OR-Tools"), ("docker", "Compose")]),
        ("Models & AI", [("openai", "gpt-5.6-terra"), ("openai", "OpenAI API"), ("t:LL", "LiteLLM"),
                         ("openai", "emb-3-large"), ("huggingface", "Parakeet STT"), ("onnx", "Supertonic 3")]),
        ("Frontend & voice", [("nextdotjs", "Next.js 16"), ("react", "React 19"), ("typescript", "TypeScript"),
                              ("onnx", "onnxruntime-web")])]
for r, (lab, items) in enumerate(rows):
    y = 34 + r * 44
    S.text(1500, y + 24, lab, 14.5, 600, INK, "end")
    for j, (ic, nm) in enumerate(items):
        x = 1514 + j * 132
        S.icon(ic, x, y + 5, 26)
        S.text(x + 32, y + 24, nm, 13.5, 500, MUTED)

# ---- the diagram body: three layers. Positions derive from the card height so the slide copy can use bigger type.
def draw_body(S, top=196, CH=150, ts=20, bs=15):
    R1 = top + 56
    MDH = CH - 24
    R2 = R1 + CH + 44
    L1Y, L1H = top, R2 + MDH + 24 - top
    GY = L1Y + L1H + 10                              # gap between layers 1 and 2 (arrow trunk)
    L2Y = L1Y + L1H + 28
    RD, DH = L2Y + 60, CH - 10
    L2H = RD + DH + 22 - L2Y
    L3Y = L2Y + L2H + 32
    BAR = L3Y + 12
    RL = BAR + 62
    LB = RL + CH + 30                                 # loop-back line
    L3H = LB + 22 - L3Y
    am = CH / 2                                       # arrow height inside a card

    def layer(y, h, fill, label, sub, stack=False):
        S.zone(cx(0) - 22, y, 7 * P - 4, h, fill)
        S.text(cx(0) - 6, y + 30, label, 15, 800, INK, ls=1.6)
        if stack:  # subtitle under the label, inside the empty first column
            S.para(cx(0) - 6, y + 56, sub, 220, 14.5, 400, MUTED)
        else:
            S.text(cx(0) - 6 + len(label) * 11.2 + 18, y + 30, sub, 14.5, 400, MUTED)

    layer(L1Y, L1H, PURPLE, "1 · ONE TURN", "a typed or spoken message, start to finish")
    layer(L2Y, L2H, YELLOW, "2 · KNOWLEDGE & DATA", "one Postgres database with pgvector", stack=True)
    S.zone(cx(0) - 22, L3Y, 7 * P - 4, L3H, LIME)

    # ---- arrows (drawn under the cards)
    mid = lambda i: cx(i) + CW / 2  # noqa: E731
    TW, TG = 390, 57                                  # turn row: 5 wider cards over the 7-column span
    tx = lambda i: X0 + i * (TW + TG)  # noqa: E731
    for i in range(4):
        S.route([(tx(i) + TW, R1 + am), (tx(i + 1) - 3, R1 + am)], sw=2.3)
    S.route([(tx(2) + 120, R1 + CH), (tx(2) + 120, R2 - 3)], sw=2.2)                      # agent -> model door
    TRUNK = tx(2) + 330                                                                    # agent -> memory + search
    S.route([(TRUNK, R1 + CH), (TRUNK, GY), (mid(3), GY), (mid(3), RD - 3)], sw=2.2, r=8)
    S.route([(TRUNK, GY), (mid(4), GY), (mid(4), RD - 3)], sw=2.2, r=8)
    S.dot(TRUNK, GY)
    S.route([(mid(2) - 30, RD), (mid(2) - 30, R1 + CH + 3)], sw=2.2, dash=True)           # profile -> context
    S.route([(cx(4) + CW, RD + DH / 2), (cx(5) - 3, RD + DH / 2)], sw=2.2)                # search -> KG
    S.route([(cx(6), RD + DH / 2), (cx(5) + CW + 3, RD + DH / 2)], sw=2.2, dash=True)     # seed -> KG
    S.route([(cx(0) + 248, R1 + CH), (cx(0) + 248, RL - 3)], sw=2.4)                      # student answers a check
    S.route([(mid(2) + 40, RD + DH), (mid(2) + 40, RL - 3)], sw=2.4, dash=True)           # profile priors -> scores
    for i in range(6):
        S.route([(cx(i) + CW, RL + am), (cx(i + 1) - 3, RL + am)], sw=2.4)
    S.route([(mid(6), RL + CH), (mid(6), LB), (cx(0) + 200, LB), (cx(0) + 200, RL + CH + 3)], sw=2.4)

    # ---- core loop bar (drawn over the arrows that pass beneath it)
    S.rect(cx(0) - 12, BAR, 7 * P - 24, 40, LIME, INK, rx=9)
    S.text(cx(0) + 4, BAR + 27, "3 · CORE LOOP", 15, 800, "#083D27", ls=1.6)
    S.text(cx(0) + 170, BAR + 27, "personalise → practise → grade → update scores → adapt the plan → repeat  ·  "
           "no model inside the loop", 16, 600, "#083D27")

    # ---- scale frame around layers 1 and 2
    S.rect(cx(0) - 34, L1Y - 12, 7 * P + 20, L2Y + L2H - L1Y + 24, "none", "#C2410C", rx=20, sw=2, dash="9 7")

    # ---- cards
    c = lambda i, y, t, b, f, ic, h=CH, tag=None: S.card(cx(i), y, CW, t, b, f, h, ic, None, tsize=ts, bsize=bs, tag=tag)  # noqa: E731
    t = lambda i, title, b, f, ic: S.card(tx(i), R1, TW, title, b, f, CH, ic, None, tsize=ts, bsize=bs)  # noqa: E731
    t(0, "Student", "Types, or speaks: Parakeet STT runs in the browser, so only text is sent", BLUE, "mic")
    t(1, "Guard & Context", "Regex guard; code picks the lane. Profile, memory and course blocks, stable first; 50K ceiling", GREEN, "shield")
    t(2, "Agent Loop", "gpt-5.6-terra, at most 4 calls. Picks from 15 tools; code runs each one and stages every write", PURPLE, "openai")
    t(3, "Checks & Citations", "Every sentence checked; only retrieved notes cited", GREEN, "quote")
    t(4, "Reply", "Text streams; Supertonic 3 speaks it sentence by sentence", BLUE, "speaker")
    S.card(tx(2), R2, 250, "Model Door", "One gate for every call: registry · redact · cache · breaker", ORANGE, MDH, "bolt", None, tsize=ts, bsize=bs)
    c(1, RD, "One Database", "Graph, vectors, memory, profile and loop tables in Postgres", YELLOW, "db", DH)
    c(2, RD, "Student Profile", "Goals, You page, calendar; claims only set starting priors", YELLOW, "user", DH)
    c(3, RD, "Memory & Chat", "remember · recall · forget through one gate; threads, turns", YELLOW, "brain", DH)
    c(4, RD, "Graph Search", "Recursive SQL walks the graph, then meaning + word ranking", PURPLE, "search", DH)
    c(5, RD, "Knowledge Graph", "L1 course → L2 topic → L3 skill → notes, questions", YELLOW, "graph", DH)
    c(6, RD, "Course Seed", "Notes, questions and graph edges loaded from checked seed files", PURPLE, "doc", DH)
    L = [("Student Answers", "A check, a review or a rapid-fire question", BLUE, "user", None),
         ("Grade Answer", "Code grades against stored answers; hints and speed noted", GREEN, "check", "MASTERY"),
         ("Update Scores", "Skill score per student (B1PL) and next review (FSRS-7)", LIME, "target", "MASTERY"),
         ("Practice Evidence", "Time spent and paced practice recorded", LIME, "bolt", "ADAPTABILITY"),
         ("Weekly Planner", "Week presets, semester by CP-SAT; changes as proposals", LIME, "t:CP", "ADAPTABILITY"),
         ("verify_plan", "Independent check; an invalid plan is never saved", GREEN, "shield", "ADAPTABILITY"),
         ("Today View", "Next checks and reviews; every plan kept, one-tap undo", BLUE, "eye", None)]
    for i, (tt, b, f, ic, tag) in enumerate(L):
        c(i, RL, tt, b, f, ic, tag=tag)
    return L1Y - 12, L3Y + L3H                        # top of the frame, bottom of the loop


_, BOT = draw_body(S)

# ---- scale strip
SY = BOT + 28
S.rect(cx(0) - 34, SY, 7 * P + 20, 58, "#FFFFFF", "#C2410C", rx=14, sw=2, dash="9 7")
S.icon("gauge", cx(0) - 14, SY + 15, 28, "#C2410C")
S.text(cx(0) + 26, SY + 37, "SCALE & COST", 15, 800, "#C2410C", ls=1.6)
S.text(cx(0) + 170, SY + 37, "The dashed frame wraps every call above: limited Postgres connection slots · six caches · "
       "circuit breaker on the model · cost measured per turn · runs from one Docker Compose file", 16, 500, INK)

S.text(cx(0) - 34, H - 40, "Solid arrows: the turn and the loop.  Dashed: read-only or seeded inputs.  "
       "Tags show which engine owns each loop step.", 15, 400, MUTED)


# ---------------------------------------------------------------- themes
import base64
import re

LIGHT = f'<rect width="{W}" height="{H}" fill="#FFFFFE"/>' + S.svg()
# deck v3 tokens (pitch/deck/assets/v3/tokens.css): walnut ground, chalk ink, amber accent
D = {"ground": "#181410", "ink": "#f4efe6", "ink2": "#bdb5aa", "line": "#cfc6b9", "mute": "#8a8178",
     "accent": "#d8a25e", "stock": "#2e2721", "rim": "#4a4037", "loop": "#2f261c"}
CARD = {BLUE, GREEN, PURPLE, YELLOW, ORANGE, "#FFFFFF", "#0E2A1D"}


def deck_rect(m):
    r = m.group(0)
    m2 = re.search(r' fill="([^"]+)"', r)
    if not m2:
        return r
    fill = m2.group(1)
    if 'fill-opacity="0.35"' in r:   # layer zones: a whisper of tone, the loop slightly warm
        return r.replace(f'fill="{fill}"', f'fill="{D["accent"] if fill == LIME else D["ink"]}"').replace(
            'fill-opacity="0.35"', f'fill-opacity="{0.07 if fill == LIME else 0.035}"')
    if fill == LIME and 'height="40.0"' in r:  # core-loop bar: the one amber object
        return r.replace(f'fill="{fill}"', f'fill="{D["accent"]}"').replace(f'stroke="{INK}"', f'stroke="{D["accent"]}"')
    if fill == LIME and 'rx="52"' in r:        # logo disc
        return r.replace(f'fill="{fill}"', f'fill="{D["accent"]}"').replace(f'stroke="{INK}"', f'stroke="{D["accent"]}"')
    if fill == LIME:                           # core-loop step cards: amber rim
        return r.replace(f'fill="{fill}"', f'fill="{D["loop"]}"').replace(f'stroke="{INK}"', f'stroke="{D["accent"]}"')
    if fill in CARD:
        return r.replace(f'fill="{fill}"', f'fill="{D["stock"]}"').replace(f'stroke="{INK}"', f'stroke="{D["rim"]}"')
    return r


def deck_theme(s):
    s = re.sub(r"<rect [^>]*/>", deck_rect, s)
    for a, b in [('fill="#FFFFFE"', f'fill="{D["ground"]}"'), ('fill="#083D27"', f'fill="{D["ground"]}"'),
                 (f'fill="{INK}"', f'fill="{D["ink"]}"'), (f'stroke="{INK}"', f'stroke="{D["line"]}"'),
                 (f'fill="{MUTED}"', f'fill="{D["ink2"]}"'), (f'fill="{LIME}"', f'fill="{D["accent"]}"'),
                 ('#C2410C', D["mute"]), ('fill="#000000"', f'fill="{D["ink"]}"')]:
        s = s.replace(a, b)
    return s


inter = open("inter_fontface.txt", encoding="utf-8").read()
ALLO = next(p for p in ("allo.woff2", "../../deck/assets/AlloVariable.woff2") if os.path.exists(p))
allo = "data:font/woff2;base64," + base64.b64encode(open(ALLO, "rb").read()).decode()


def wrap(body, gid, font, cls=""):
    st = (f"@font-face{{font-family:'{font}';font-weight:100 900;src:url({inter if font == 'Inter' else allo}) format('woff2')}}"
          f"svg.{cls}{{font-family:'{font}',system-ui,sans-serif}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" class="{cls}" viewBox="0 0 {W} {H}" width="100%" height="100%">'
            f'<title>Plux Architecture</title><style>{st}</style>'
            f'<g id="{gid}" class="overview"><svg viewBox="0 0 {W} {H}" width="100%" height="100%">{body}</svg></g></svg>')


light = wrap(LIGHT, "overview", "Inter", "th-light")
deck = wrap(deck_theme(LIGHT), "overview-alt", "Allo", "th-deck")
open("../plux-overall.svg", "w", encoding="utf-8").write(light)
open("../plux-overall-deck.svg", "w", encoding="utf-8").write(deck.replace('id="overview-alt"', 'id="overview"'))
toggle = """<button id="th-btn" title="Switch theme">Deck theme</button>
<script>(() => {
  const b = document.getElementById('th-btn'), L = document.querySelector('svg.th-light'), Dk = document.querySelector('svg.th-deck');
  function set(t) {
    const deck = t === 'deck';
    L.style.display = deck ? 'none' : 'block'; Dk.style.display = deck ? 'block' : 'none';
    L.querySelector('g.overview').id = deck ? 'overview-alt' : 'overview';
    Dk.querySelector('g.overview').id = deck ? 'overview' : 'overview-alt';
    document.body.style.background = deck ? '#181410' : '#FFFFFF';
    b.textContent = deck ? 'Light theme' : 'Deck theme';
    try { localStorage.setItem('plux-overall-theme', t); } catch (e) {}
    window.dispatchEvent(new HashChangeEvent('hashchange'));
  }
  let t = 'light'; try { t = localStorage.getItem('plux-overall-theme') || 'light'; } catch (e) {}
  b.onclick = () => set(Dk.style.display === 'block' ? 'light' : 'deck');
  set(t);
})();</script>"""
review = open("review_layer.html", encoding="utf-8").read().replace(
    'root = document.querySelector("body > svg")', 'root = document.getElementById(id).ownerSVGElement')
html = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>Plux Architecture</title><style>html,body{margin:0;height:100%;background:#FFFFFF;overflow:hidden}"
        "body>svg{display:block;width:100vw;height:100vh}"
        "#th-btn{position:fixed;right:16px;bottom:16px;z-index:2147483000;font:600 13px Inter,system-ui,sans-serif;"
        "padding:7px 12px;border-radius:10px;border:1px solid #4a4037;background:#2e2721;color:#f4efe6;cursor:pointer}"
        "</style></head><body>" + light + deck + toggle + review + "</body></html>")
open("../plux-overall.html", "w", encoding="utf-8").write(html)
print("wrote plux-overall.html (light + deck theme), plux-overall.svg, plux-overall-deck.svg")


# ---------------------------------------------------------------- deck slide (19): body only, deck tokens, 1696 x 750
import sys

TOKENS = {D["ground"]: "var(--ground)", D["ink"]: "var(--ink)", D["line"]: "var(--ink-2)", D["ink2"]: "var(--ink-2)",
          D["mute"]: "var(--mute)", D["accent"]: "var(--accent)", D["stock"]: "var(--stock)", D["rim"]: "var(--stock-rim)",
          D["loop"]: "var(--stock)"}
STYLED = ("fill", "stroke", "font-size", "font-weight", "fill-opacity", "letter-spacing", "font-style", "font-family")


def tokenise(svg):
    """Move paint and type attributes into style= (the deck CSS outranks attributes) and swap hexes for tokens."""
    def el(m):
        tag, attrs, close = m.group(1), m.group(2), m.group(3)
        st = []
        for k in STYLED:
            a = re.search(rf'\s{k}="([^"]*)"', attrs)
            if a:
                v = TOKENS.get(a.group(1), a.group(1))
                st.append(f"{k}:{v}{'px' if k == 'font-size' else ''}")
                attrs = attrs.replace(a.group(0), "")
        return f'<{tag}{attrs} style="{";".join(st)}"{close}>' if st else m.group(0)
    return re.sub(r"<(rect|text|path|g|circle|line|ellipse)(\s[^>]*?)?(/?)>", lambda m: el(m) if m.group(2) else m.group(0), svg)


S2 = Sheet()
top, bot = draw_body(S2, top=30, CH=160, ts=22, bs=16.5)
x0, x1 = cx(0) - 34, cx(0) - 34 + 7 * P + 20
lab = "SCALE & COST  ·  the dashed frame wraps every call: connection slots, six caches, a breaker, cost per turn"
S2.rect(x1 - len(lab) * 8.6 - 40, top - 15, len(lab) * 8.6 + 24, 30, "#0E2A1D", "#C2410C", rx=8, sw=1.5)
S2.text(x1 - 28, top + 5, lab, 15, 700, "#C2410C", "end", ls=0.4)
k = min(1696 / (x1 - x0), 750 / (bot - top + 22))
ox = (1696 - (x1 - x0) * k) / 2
frag = tokenise(deck_theme(S2.svg()))
frag = f'<g transform="translate({ox:.1f} 0) scale({k:.4f}) translate({-x0} {-(top - 16)})">{frag}</g>'
left = sorted(set(re.findall(r"#[0-9A-Fa-f]{6}", frag)))
print("slide scale", round(k, 3), "leftover hexes:", left)
out = sys.argv[1] if len(sys.argv) > 1 else "../plux-overall-slide.svg"
open(out, "w", encoding="utf-8").write(frag)
print("wrote", out)
