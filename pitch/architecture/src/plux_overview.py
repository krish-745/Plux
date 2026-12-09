from plux_lib import *  # noqa: F401,F403

OW, OH = 2532, 1560
P = 300          # column pitch
X0 = 60
CWO = 262        # overview card width
CH = 140


def cx(i):
    return X0 + i * P


def index_sheet(sheets):
    S = Sheet()
    S.header(len(sheets) + 1, "All Diagrams", "list", "Every sheet in this file. Click one to open it.")
    for k, (sid, title, short, icon, fn) in enumerate(sheets):
        col, row = k % 4, k // 4
        x, y = 60 + col * 458, 190 + row * 168
        S.card(x, y, 430, f"{k + 1:02d}  {title}", short, [BLUE, GREEN, PURPLE, YELLOW, LIME, GREEN2][k % 6], 140,
               icon, sid)
    return ('<g id="all-diagrams" class="sheet"><svg viewBox="0 0 1920 1080" width="100%" height="100%">'
            '<rect width="1920" height="1080" fill="#FFFFFF"/>' + S.svg() + "</svg></g>")


def overview(sheets):
    S = Sheet()
    # ---- title block
    S.rect(54, 40, 112, 112, LIME, INK, rx=56, sw=2)
    S.text(110, 118, "P", 64, 800, INK, "middle")
    S.rect(186, 40, 560, 112, "#0E2A1D", INK, rx=18)
    S.text(214, 92, "PLUX", 46, 800, LIME, ls=8)
    S.text(214, 134, "ARCHITECTURE", 34, 800, LIME, ls=6)
    S.para(780, 80, "A study buddy: one agent, checked by code, grounded in a knowledge graph.", 640, 20, 600)
    S.para(780, 140, "Built on v2-final e7b82252 · judged build v2-final-demo c85b1776. Click any card.", 700, 15, 400, MUTED)
    # ---- tech stack rows
    rows = [("Backend & data", [("python", "Python 3.12"), ("fastapi", "FastAPI"),
                                ("postgresql", "Postgres 16"), ("t:pg", "pgvector 0.8"), ("t:CP", "OR-Tools"),
                                ("docker", "Compose")]),
            ("Models & AI", [("openai", "gpt-5.6-terra"), ("openai", "OpenAI API"), ("t:LL", "LiteLLM 1.109"),
                             ("openai", "emb-3-large"), ("huggingface", "Parakeet STT"), ("onnx", "Supertonic 3")]),
            ("Frontend & voice", [("nextdotjs", "Next.js 16"), ("react", "React 19"), ("typescript", "TypeScript"),
                                  ("onnx", "onnxruntime-web")])]
    # draw as three stacked rows on the right
    for r, (lab, items) in enumerate(rows):
        y = 30 + r * 50
        S.text(1626, y + 26, lab, 15, 600, INK, "end")
        for j, (ic, nm) in enumerate(items):
            x = 1640 + j * 128
            S.icon(ic, x, y + 6, 28)
            S.text(x + 34, y + 26, nm, 13.5, 500, MUTED)
    # ---- section pills
    pills = [("Student & Voice", BLUE, 0, 1, "voice"), ("Guardrails & Context", GREEN, 1, 2, "turn-flow"),
             ("Agent, Model & Tools", PURPLE, 3, 2, "tools"), ("Knowledge & Memory", YELLOW, 5, 1, "kg-schema"),
             ("Checks & Grounding", GREEN, 6, 1, "citations"), ("Reply & Scale", ORANGE, 7, 1, "scale")]
    for name, col, c0, span, link in pills:
        x, w = cx(c0) - 8, span * P - 22
        S.add(f'<a class="jump" href="#{link}">')
        S.rect(x, 186, w, 34, col, INK, rx=8)
        S.text(x + 12, 209, name, 16, 600)
        S.text(x + w - 14, 209, "↗", 16, 600, anchor="end")
        S.add("</a>")
    # ---- zones
    ZY, ZH = 236, 752
    S.zone(cx(0) - 16, ZY, P - 4, ZH, BLUE)
    S.zone(cx(1) - 16, ZY, 2 * P - 4, ZH, GREEN)
    S.zone(cx(3) - 16, ZY, 2 * P - 4, ZH, PURPLE)
    S.zone(cx(5) - 16, ZY, P - 4, ZH, YELLOW)
    S.zone(cx(6) - 16, ZY, P - 4, ZH, GREEN)
    S.zone(cx(7) - 16, ZY, P - 4, ZH, ORANGE)
    R1, R2, R3, R4 = 270, 455, 640, 825
    mx = lambda i: cx(i) + CWO  # noqa: E731
    # ---- core loop band (below the turn path)
    BY = 1052
    S.zone(cx(0) - 16, BY, 8 * P - 4, 418, LIME)
    RA, RB = 1084, 1298
    # ---- arrows, upper part
    for i in range(7):
        S.route([(mx(i), R2 + 64), (cx(i + 1) - 3, R2 + 64)], sw=2.2)
    S.route([(cx(0) + 131, R1 + CH), (cx(0) + 131, R2 - 3)], sw=2.2)
    S.route([(cx(3) + 131, R2), (cx(3) + 131, R1 + CH + 3)], sw=2.2, label="every call", lpos=(cx(3) + 131, R1 + CH + 26))
    S.route([(cx(4) + 131, R2), (cx(4) + 131, R1 + CH + 3)], sw=2.2)
    S.route([(cx(4) + 131, R2 + CH), (cx(4) + 131, R3 - 3)], sw=2.2)
    S.route([(mx(4), R3 + 64), (cx(5) - 3, R3 + 64)], sw=2.2)
    S.route([(mx(4), R4 + 64), (cx(5) - 19, R4 + 64), (cx(5) - 19, R3 + 104), (cx(5) - 3, R3 + 104)], sw=2.2, dash=True)
    S.route([(cx(2) + 131, R3), (cx(2) + 131, R2 + CH + 3)], sw=2.2, dash=True, label="re-read", lpos=(cx(2) + 131, R2 + CH + 26))
    S.route([(cx(6) + 131, R2), (cx(6) + 131, R1 + CH + 3)], sw=2.2, dash=True, label="no cite", lpos=(cx(6) + 131, R1 + CH + 26))
    S.route([(cx(7) + 131, R2), (cx(7) + 131, R1 + CH + 3)], sw=2.2, label="voice", lpos=(cx(7) + 131, R1 + CH + 26))
    S.route([(cx(6) + 131, R2 + CH), (cx(6) + 131, R3 - 3)], sw=2.2, label="staged writes", lpos=(cx(6) + 131, R2 + CH + 26))
    S.route([(cx(6) + 131, R3 + CH), (cx(6) + 131, R4 - 3)], sw=2.2)
    # ---- arrows into the core loop
    S.route([(cx(0) + 131, R2 + CH), (cx(0) + 131, RA - 3)], sw=2.4, label="answers a check", lpos=(cx(0) + 131, 900))
    S.route([(cx(2) + 131, R3 + CH), (cx(2) + 131, RA - 3)], sw=2.4, dash=True, label="sync_student", lpos=(cx(2) + 131, 900))
    S.route([(cx(6) + 131, R4 + CH), (cx(6) + 131, RA - 3)], sw=2.4, label="approved", lpos=(cx(6) + 131, 1062))
    S.add('<a class="jump" href="#core-loop">')
    S.rect(cx(0) - 8, 1004, 8 * P - 22, 38, LIME, INK, rx=8)
    S.text(cx(0) + 6, 1029, "CORE LOOP  ·  personalise → practise → grade → update scores → adapt the plan → repeat  ·  no model in the loop", 17, 700)
    S.text(cx(0) + 8 * P - 44, 1029, "↗", 17, 700, anchor="end")
    S.add("</a>")
    # ---- core loop row A + loop back
    for i in range(7):
        S.route([(mx(i), RA + 66), (cx(i + 1) - 3, RA + 66)], sw=2.4)
    S.route([(cx(7) + 131, RA + CH), (cx(7) + 131, 1258), (cx(0) + 200, 1258), (cx(0) + 200, RA + CH + 3)], sw=2.4,
            label="loop: next check, review due, new plan", lpos=(cx(4) - 20, 1263))
    # ---- cards
    c = lambda i, y, t, b, f, ic, l, tag=None: S.card(cx(i), y, CWO, t, b, f, CH, ic, l, tsize=19, bsize=14.5, tag=tag)  # noqa: E731
    c(0, R1, "Voice In", "Parakeet STT runs in the browser (WASM); only the text is sent", BLUE, "mic", "voice")
    c(0, R2, "Student Turn", "Typed or spoken; one route for both", BLUE, "user", "turn-flow")
    c(1, R2, "Guard & Lane", "Regex guard; code picks the lane; no model yet", GREEN, "shield", "turn-flow")
    c(2, R2, "Context", "Blocks stable first; 50K ceiling; folding", GREEN, "layers", "context")
    c(2, R3, "Student Profile", "engine.students + You page + calendar", YELLOW, "user", "profile-schema")
    c(3, R1, "Model Door", "Registry · redact · cache · slots · breaker", ORANGE, "bolt", "model-door")
    c(3, R2, "Agent Loop", "gpt-5.6-terra · effort low · ≤ 4 calls", PURPLE, "openai", "turn-flow")
    c(4, R2, "15 Tools", "12 core + 3 add-ons; code runs every tool; writes are staged", PURPLE, "tool", "tools")
    c(4, R1, "search_notes", "Graph first, then hybrid ranking", PURPLE, "search", "retrieval")
    c(4, R3, "Recursive SQL Traversal", "Postgres WITH RECURSIVE walks requires / part_of edges, cycle-safe", PURPLE, "graph", "graph-sql")
    c(4, R4, "Content Pipeline", "PDF pages read by gpt-5.6-terra vision; code checks tags", PURPLE, "scan", "content-pipeline")
    c(5, R3, "Knowledge Graph", "L1 course → L2 topic → L3 skill → notes, questions", YELLOW, "postgresql", "kg-schema")
    c(5, R4, "Memory & Chat", "p1_memory · threads · turns · llm log", YELLOW, "db", "memory-schema")
    c(5, R2, "Memory Tools", "remember · recall · forget, one gate", YELLOW, "brain", "memory-schema")
    c(6, R1, "Deeper Pass", "No note cited: search again, read-only tools", GREEN2, "refresh", "citations")
    c(6, R2, "Validators & Cites", "Only retrieved ids survive; claims checked", GREEN, "quote", "citations")
    c(6, R3, "Ledger Commit", "Saved only if the turn did not fall back", GREEN, "db", "memory-schema")
    c(6, R4, "Plan Proposals", "Dry run → decide → student approves", LIME, "calendar", "adaptability")
    c(7, R1, "Speech Out", "Supertonic 3, sentence by sentence; barge-in trims", BLUE, "speaker", "voice")
    c(7, R2, "Reply + Sources", "SSE text, say refs, cites, sources", LIME, "chat", "citations")
    c(7, R3, "Scale & Caching", "Slots in Postgres, six caches, measured cost", ORANGE, "gauge", "scale")
    A = [("Student Answers", "A check, a review or a rapid-fire question", BLUE, "user", None, None),
         ("Grade Answer", "grading.py vs kg_answers; hint, retry, speed noted", GREEN, "check", "core-loop", "MASTERY"),
         ("Update Scores", "Skill score per student (B1PL) and next review (FSRS-7)", LIME, "target", "mastery", "MASTERY"),
         ("Engine B", "Evidence log; triggers T1–T7", LIME, "bolt", "adaptability", "ADAPTABILITY"),
         ("Planner", "Week presets; semester CP-SAT", LIME, "t:CP", "adaptability", "ADAPTABILITY"),
         ("verify_plan", "Independent check; invalid never saved", GREEN, "shield", "adaptability", "ADAPTABILITY"),
         ("plan_versions", "One row per plan; one-tap undo", YELLOW, "postgresql", "profile-schema", None),
         ("Today View", "show_cards, next checks, reviews", BLUE, "eye", "core-loop", None)]
    for i, (t, b, f, ic, l, tag) in enumerate(A):
        c(i, RA, t, b, f, ic, l, tag)
    B = [("Personalisation", "Profile sync · rapid fire 3–8 Q · claims set priors only, never theta (PRN-01) · modality offers", LIME, "user", "personalisation"),
         ("Mastery", "B1PL grid · proven = P ≥ 0.80 + 2 clean answers in 2 families + confirm · FSRS-7 · nightly calibration", LIME, "target", "mastery"),
         ("Adaptability", "Micro T1–T3 re-plan the week · macro T4–T7 re-plan the semester · proposals with undo", LIME, "calendar", "adaptability"),
         ("Tables it writes", "cl_answer_log · cl_skill_state · engine.evidence_log · planning_states · plan_versions", YELLOW, "db", "core-loop")]
    for k, (t, b, f, ic, l) in enumerate(B):
        S.card(60 + k * 600, RB, 562, t, b, f, 140, ic, l, tsize=20, bsize=15)
    # ---- all diagrams button
    S.add('<a class="jump" href="#all-diagrams">')
    S.rect(OW - 252, OH - 74, 190, 44, BTN, RULE, rx=12)
    S.text(OW - 157, OH - 45, "All diagrams ↗", 17, 600, anchor="middle")
    S.add("</a>")
    S.text(60, OH - 45, "Model proposes, code checks, the student decides. Every number in these sheets is from code or a measured run; "
                        "targets and options are labelled.", 16, 400, MUTED)
    return (f'<g id="overview" class="overview"><svg viewBox="0 0 {OW} {OH}" width="100%" height="100%">'
            f'<rect width="{OW}" height="{OH}" fill="#FFFFFF"/>' + S.svg() + "</svg></g>")
