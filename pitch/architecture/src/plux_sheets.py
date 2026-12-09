from plux_lib import *  # noqa: F401,F403

SHEETS = []  # (id, num, title, short, fn)


def sheet(sid, title, short, icon):
    def deco(fn):
        SHEETS.append((sid, title, short, icon, fn))
        return fn
    return deco


H = 168  # standard card height


def strip(S, title, facts, y=860, h=128, pitch=None, size=30):
    S.rect(60, y, 1806, h, MINT, RULE, rx=14)
    S.text(84, y + 36, title, 14, 700, MUTED, ls=1.3)
    pitch = pitch or 1760 / len(facts)
    for i, (a, b) in enumerate(facts):
        x = 84 + i * pitch
        S.text(x, y + 82, a, size, 700)
        S.para(x, y + 106, b, pitch - 30, 14, fill=MUTED)


def mid(i):
    return COLX[i] + CW


# ------------------------------------------------------------------ 01 turn flow
@sheet("turn-flow", "End-to-End Turn", "A question, guard to reply", "route")
def s_turn(S, n):
    S.header(n, "End-to-End Turn", "route", "One student question through the whole backend: code first, one bounded model loop, code checks last.")
    S.columns(["Student", "Entry", "Guardrails", "Context", "Agent", "Checks", "Out"])
    T, M, L = 225, 430, 640
    # arrows first
    for i in range(6):
        S.route([(mid(i), M + 84), (COLX[i + 1] - 3, M + 84)])
    S.route([(COLX[0] + 111, T + H), (COLX[0] + 111, M - 3)])
    S.route([(COLX[2] + 111, M), (COLX[2] + 111, T + H + 3)], dash=True, label="off_record", lpos=(COLX[2] + 111, T + H + 22))
    S.route([(COLX[2] + 111, M + H), (COLX[2] + 111, L - 3)], label="match", lpos=(COLX[2] + 111, M + H + 22))
    S.route([(COLX[3] + 111, T + H), (COLX[3] + 111, M - 3)], label="≤ 1.2 s", lpos=(COLX[3] + 111, T + H + 22))
    S.route([(COLX[3] + 111, L), (COLX[3] + 111, M + H + 3)])
    S.route([(COLX[4] + 80, M), (COLX[4] + 80, T + H + 3)], label="every call", lpos=(COLX[4] + 80, T + H + 22))
    S.route([(COLX[4] + 150, M + H), (COLX[4] + 150, L - 3)], label="picks", lpos=(COLX[4] + 150, M + H + 22))
    S.route([(COLX[4] + 60, L), (COLX[4] + 60, M + H + 3)], dash=True)
    S.route([(COLX[5] + 111, M), (COLX[5] + 111, T + H + 3)], dash=True, label="no cite", lpos=(COLX[5] + 111, T + H + 22))
    S.route([(COLX[5] + 111, M + H), (COLX[5] + 111, L - 3)], dash=True, label="fails", lpos=(COLX[5] + 111, M + H + 22))
    S.route([(COLX[6] + 111, M), (COLX[6] + 111, T + H + 3)])
    S.route([(COLX[6] + 111, M + H), (COLX[6] + 111, L - 3)], label="voice", lpos=(COLX[6] + 111, M + H + 22))
    # cards
    S.card(COLX[0], T, CW, "Voice In", "Parakeet TDT 0.6B in the browser; only the transcript is sent", BLUE, H, "mic", "voice")
    S.card(COLX[0], M, CW, "Student Turn", "Typed, hold-to-talk or call; page and thread go along", BLUE, H, "user")
    S.card(COLX[1], M, CW, "Turn Route", "POST /api/plux/turn; events stream back; retries are idempotent", GREEN, H, "fastapi")
    S.card(COLX[2], T, CW, "Off the Record", "RAM only, 2 h; no tools, memory, cache or log text", SALMON, H, "lock")
    S.card(COLX[2], M, CW, "Guard → Lane", "Regex for abuse, distress, \"a bot?\"; code picks main, side or off-record", GREEN, H, "shield")
    S.card(COLX[2], L, CW, "Fixed Line", "A guard match never reaches the model; nothing is saved", SALMON, H)
    S.card(COLX[3], T, CW, "Presearch", "One embedding plus one notes search, run beside the context build", PURPLE, H, "search", "retrieval")
    S.card(COLX[3], M, CW, "Context Builder", "Blocks stable first; ceiling 50K; recent 35K word for word", GREEN, H, "layers", "context")
    S.card(COLX[3], L, CW, "Records Re-read", "Goal, plan, evidence and memory index, fresh every turn", YELLOW, H, "postgresql", "profile-schema")
    S.card(COLX[4], T, CW, "Model Door", "Registry, redact, cache, 8 slots, breaker", ORANGE, H, "bolt", "model-door")
    S.card(COLX[4], M, CW, "Agent Loop", "gpt-5.6-terra · effort low · ≤ 4 model calls · ≤ 5 tools · 20 s", PURPLE, H, "openai")
    S.card(COLX[4], L, CW, "15 Tools", "12 core + 3 add-ons. Model picks tool and args; code runs it; writes are staged", GREEN, H, "tool", "tools")
    S.card(COLX[5], T, CW, "Deeper Pass", "No note cited: a second pass forces search, read-only tools", GREEN2, H, "refresh", "citations")
    S.card(COLX[5], M, CW, "Validators", "Every sentence: leaks, phone, prerequisite claims, record numbers", GREEN, H, "check", "citations")
    S.card(COLX[5], L, CW, "Fallback Line", "Timeout, 429 ×2, bad JSON, cap or breaker: code writes the line", SALMON, H)
    S.card(COLX[6], T - 0, CW, "Reply Streams", "status · reflex · tool · text · say · done, with cites and sources", LIME, H, "chat")
    S.card(COLX[6], M, CW, "Ledger Commit", "Staged writes saved only if the turn did not fall back", LIME, H, "db", "memory-schema")
    S.card(COLX[6], L, CW, "Speech Out", "Supertonic 3, sentence by sentence; barge-in trims", BLUE, H, "speaker", "voice")
    # facts strip
    strip(S, "MEASURED ON 88 SCRIPTED TURNS (4 STUDENTS, 3 DEC)", [
        ("0.95", "loop calls a turn, max 4; 34 needed none"), ("~3.0", "model calls with background work"),
        ("3.7 s", "mean turn, p95 7.1 s"), ("$0.0052", "per turn, answer cache off"), ("0", "repeated tool calls")])
    S.footnote("Source: evals/tool_rounds (3 Dec), plux/agent.py run_turn, plux/calls.py (MAX_ROUNDS 4, TURN_DEADLINE_S 20, ROUND_START_CUTOFF_S 12).")


# ------------------------------------------------------------------ 02 model door
@sheet("model-door", "Model Door", "The one gateway every model call leaves through", "bolt")
def s_door(S, n):
    S.header(n, "Model Door", "bolt", "Every completion and embedding, foreground or background, leaves through these seven steps in order.")
    S.columns(["1 Registry", "2 Redact", "3 Answer cache", "4 Slots", "5 Breaker", "6 LiteLLM 1.109.1", "7 OpenAI API"])
    Y, HH = 215, 236
    for i in range(6):
        S.route([(mid(i), Y + 118), (COLX[i + 1] - 3, Y + 118)])
    S.card(COLX[0], Y, CW, "Registry", "Each call names a type; the type sets model, effort, tokens, timeout. Unknown type: refused, no provider call", BLUE, HH, "list")
    S.card(COLX[1], Y, CW, "Redact", "Email, phone, roll numbers, keys and \"my name is…\" stripped before the cache key and the log", SALMON, HH, "eye")
    S.card(COLX[2], Y, CW, "Answer Cache", "Postgres schema llm (PgStore). Scoped per student; never for live turns, side or off-record", YELLOW, HH, "postgresql")
    S.card(COLX[3], Y, CW, "Slots", "Postgres advisory locks, 8 at once. Wait ≤ 1.5 s, then Busy and the caller's fallback", GREEN, HH, "lock", "scale")
    S.card(COLX[4], Y, CW, "Breaker", "Per model: 5 failures in 60 s opens it for 30 s, then one probe call", ORANGE, HH, "gauge")
    S.card(COLX[5], Y, CW, "LiteLLM", "One client for chat and embeddings; 2 retries, honours Retry-After", PURPLE, HH, "t:LL")
    S.card(COLX[6], Y, CW, "OpenAI API", "Direct with our OpenAI key: gpt-5.6-terra (effort low, I-606), text-embedding-3-large at 768", LIME, HH, "openai")
    S.code(60, 500, 780, "DOOR.PY  ·  SHAPE OF ONE CALL (SIMPLIFIED)", [
        "spec = REGISTRY[call_type]            # unknown -> refused",
        "msgs = redact(messages)               # before key and log",
        "if hit := store.get(key(spec, msgs, student)):",
        "    return hit                        # per-student scope",
        "with slots.acquire(max_wait=1.5):     # pg advisory lock, 8",
        "    breaker.check(spec.model)         # open -> fallback line",
        "    out = litellm.completion(model=spec.model,",
        "              reasoning_effort='low', num_retries=2,",
        "              max_tokens=spec.tokens, timeout=spec.timeout)",
        "store.put(...); log_call(llm_calls)   # tokens, cost, latency",
    ], 14.5, 330, hi=(4,))
    S.entity(880, 500, 320, "llm.llm_calls", [("id", "bigserial", "PK"), ("call_type", "text", ""), ("model", "text", ""),
             ("student_id", "text", "FK"), ("sections", "jsonb", ""), ("prompt_tokens", "int", ""),
             ("cache_read_tokens", "int", ""), ("cost_usd", "numeric", ""), ("latency_ms", "int", ""),
             ("error_kind", "text", "")], ORANGE)
    S.entity(1230, 500, 300, "llm.llm_cache", [("key", "text", "PK"), ("student_id", "text", "IX"), ("answer", "jsonb", ""),
             ("created_at", "timestamptz", "")], YELLOW, "blanked by forget")
    S.entity(1230, 690, 300, "llm.llm_fallbacks", [("turn_id", "uuid", "FK"), ("reason", "text", ""), ("at", "timestamptz", "")], SALMON)
    S.card(1560, 500, 306, "Why one door", "One place for limits, privacy and cost. A new model or provider is a registry line, not a code change. Slots live in Postgres so they hold across API processes.", MINT, 330, "shield")
    strip(S, "LIMITS, FROM CONFIG", [("500", "real calls a day, global (LLM_DAILY_CAP)"), ("5,000", "embeddings a day"),
          ("off", "per-student cap, so a judging session never hits it"), ("low", "effort on every call type; medium showed no gain (I-606)"),
          ("20 · 45 · 90 s", "timeouts by tier; tokens 1,200 · 4,000 · 8,000")])
    S.footnote("Source: prototype/api/modeldoor/{registry,redact,store,slots,breaker,door}.py · config.py · ops/insights/I-606.")


# ------------------------------------------------------------------ 03 context
@sheet("context", "Context per Call", "What the model sees, and what it costs", "layers")
def s_context(S, n):
    S.header(n, "Context per Call", "layers", "Blocks in a fixed order, stable ones first. Facts are re-read from records every turn, so no summary can lose them.")
    rows = [("S0", "Rules + persona", 1200, "never cut", BLUE), ("S1", "Tone", 250, "never cut", BLUE),
            ("—", "Tool schemas (15 tools)", 1400, "cached", BLUE), ("S2", "Student card", 800, "never cut", YELLOW),
            ("S3", "Memory index + last time", 800, "", YELLOW), ("S3b", "Session goal", 60, "", YELLOW),
            ("S4", "Thread summary", 2000, "", GREEN), ("H", "Recent turns, word for word", 35000, "min 4 turns", GREEN),
            ("V", "Plan · page · focus · app", 2300, "plan, page kept", PURPLE), ("V", "Note passages", 2000, "floor 600", PURPLE),
            ("V", "Memory bodies (3 × 400)", 1200, "", PURPLE), ("V", "Student message", 400, "never cut", PURPLE)]
    S.text(60, 180, "BLOCK", 14, 700, MUTED, ls=1.3); S.text(150, 180, "CONTENT", 14, 700, MUTED, ls=1.3)
    S.text(470, 180, "CAP (TOKENS)", 14, 700, MUTED, ls=1.3); S.text(1010, 180, "WHEN OVER CAP", 14, 700, MUTED, ls=1.3)
    S.add(f'<line x1="60" y1="192" x2="1150" y2="192" stroke="{RULE}" stroke-width="1.25"/>')
    y = 210
    for bid, name, cap, cut, col in rows:
        S.rect(60, y, 64, 40, col, INK, rx=8)
        S.text(92, y + 26, bid, 15, 700, INK, "middle")
        S.text(150, y + 26, name, 17, 600)
        w = min(cap, 2400) / 2400 * 440
        S.rect(470, y + 8, max(w, 6), 24, col, INK, rx=6)
        if cap > 2400:
            S.add(f'<path d="M{470 + w - 30} {y + 4} l8 32 M{470 + w - 20} {y + 4} l8 32" stroke="#FFFFFF" stroke-width="5"/>')
        S.text(470 + max(w, 6) + 10, y + 26, f"{'≤ ' if cap > 2400 else ''}{cap:,}", 15, 600)
        if cut:
            S.text(1010, y + 26, cut, 15, 400, MUTED)
        y += 52
    S.add(f'<path d="M1150 212 h14 v148 h-14" fill="none" stroke="{INK}" stroke-width="2"/>')
    S.text(1176, 280, "provider prefix", 14, 600); S.text(1176, 298, "cache ≈ 2,700", 14, 600)
    S.text(1176, 316, "tokens, ~0.1× price", 14, 400, MUTED)
    x = 1330
    _, _, _, h1 = S.card(x, 205, 536, "Ceiling 50,000 per main call", "CHAT_CONTEXT_TARGET. Side question 5,000 with the last 6 turns; role play 6,000. Cost per call stops growing with chat length.", GREEN, None, "gauge")
    y2 = 205 + h1 + 30
    _, _, _, h2 = S.card(x, y2, 536, "Folding after the reply", "When 10,000 unsummarised tokens sit outside the recent window, a job folds them into the summary. Raw turns are never deleted (summary_upto cursor). Model down: a code summary stands in.", YELLOW, None, "refresh", "memory-schema")
    y3 = y2 + h2 + 30
    S.card(x, y3, 536, "Shrink order when over", "1 passages to 600 · 2 session notes · 3 memory bodies, recalled chat · 4 recent turns to 4 · 5 weakest index lines · 6 summary to 250 · 7 everything optional", MINT, None, "filter")
    # I-602 chart
    cy = 860
    S.rect(60, cy - 10, 1806, 150, MINT, RULE, rx=14)
    S.text(84, cy + 24, "WHY RECENT TURNS STAY WORD FOR WORD (I-602, ANSWER QUALITY VS INPUT TOKENS)", 14, 700, MUTED, ls=1.3)
    bars = [("Recent turns + summary", 0.94, 851, LIME), ("Full history", 1.00, 2120, BLUE), ("Memory card only", 0.50, None, SALMON)]
    for i, (lab, v, tok, col) in enumerate(bars):
        bx = 84 + i * 590
        S.text(bx, cy + 60, lab, 16, 600)
        S.rect(bx, cy + 74, 420 * v, 26, col, INK, rx=6)
        S.text(bx + 420 * v + 10, cy + 93, f"{v:.2f}" + (f" at {tok:,} tokens" if tok else " (loses changed facts)"), 15, 600)
    S.footnote("Source: prototype/api/context.py, plux/agent_context.py, config.py (CHAT_FOLD_TOKENS, CHAT_RECENT_TOKENS) · ops/insights/I-602.")


# ------------------------------------------------------------------ 04 tools
@sheet("tools", "The 15 Tools", "How each tool call runs, in code", "tool")
def s_tools(S, n):
    S.header(n, "The 15 Tools", "tool", "12 core tools plus 3 add-ons. The model picks a tool and its arguments. Code checks, runs it and returns data or one error shape.")
    T = [("propose_change", "kgdata.known + _busy_day → staged proposal → dry run on a copy → control.decide", GREEN, "adaptability"),
         ("start_check", "Staged; CoreLoop picks questions near P(correct) 0.70", GREEN, "mastery"),
         ("show_cards", "progress_view.read_cards → engine world → cards on screen", GREEN, "core-loop"),
         ("open_lesson", "Board scene by card · level · language · version; next 2 pre-built", GREEN, None),
         ("explain_path", "In-memory kgdata from seed JSON → prerequisite chain (not SQL)", PURPLE, "graph-sql"),
         ("start_modality", "modality.start; only modes in the MOD-11 OFFERS table", GREEN, "personalisation"),
         ("search_notes", "retrieval_port.passages → kb.ground → _note_rows + sources_of → 4 passages [id]", PURPLE, "retrieval"),
         ("remember", "save() gate: shape → never-stored → tombstone → trust → duplicate → caps", YELLOW, "memory-schema"),
         ("recall", "English full text + vectors, RRF k=60, floor 0.35 → ≤ 3 bodies", YELLOW, "memory-schema"),
         ("forget", "One transaction: row, tombstone, turn redact, vectors, summaries, cached replies", YELLOW, "memory-schema"),
         ("update_profile", "Staged → engine store writes StudentProfile → planlog entry", BLUE, "profile-schema"),
         ("ask_choice", "Puts choices on screen; the tap comes back as the next turn", BLUE, None)]
    labels = ["PLAN", "PLAN", "PLAN", "PLAN", "GRAPH", "PLAN", "NOTES", "MEMORY", "MEMORY", "MEMORY", "STUDENT", "STUDENT"]
    for k, (name, body, col, link) in enumerate(T):
        x, y = 60 + (k % 4) * 458, 205 + (k // 4) * 170
        S.rect(x, y, 430, 148, col, INK, rx=12)
        if link:
            S.add(f'<a class="jump" href="#{link}">')
        S.text(x + 16, y + 34, name, 19, 700, family=MONO)
        S.text(x + 414, y + 32, labels[k], 12, 700, MUTED, "end", ls=1.2)
        S.para(x + 16, y + 64, body, 400, 15.5)
        if link:
            S.rect(x + 398, y + 116, 22, 22, "none", INK, rx=6)
            S.add(f'<path d="M{x + 405} {y + 131} L{x + 413} {y + 123} M{x + 406.5} {y + 123} L{x + 413} {y + 123} L{x + 413} {y + 129.5}" fill="none" stroke="{INK}" stroke-width="1.8" stroke-linecap="round"/>')
            S.add("</a>")
    S.rect(60, 715, 1806, 52, "#FFFFFF", RULE, rx=12, dash="6 5")
    S.text(84, 748, "+3 ADD-ONS", 13, 700, MUTED, ls=1.3)
    S.text(180, 748, "rehearse_switch · end_roleplay (role-play lane) · attach_figure → kg_external_passages (figures for a passage)", 16, 500, family=MONO)
    steps = [("Model emits", "tool name + JSON args", PURPLE), ("Strict schema", "bad args → error, not a guess", GREEN),
             ("Lane gate", "side: 3 tools · off-record: none · pasted text drops writes", GREEN), ("Code runs it", "inside the 20 s turn deadline", GREEN),
             ("Writes staged", "ledger commits only if the turn did not fall back", YELLOW), ("Result back", "data, or not_found · blocked · unsupported · gated · timeout · refused", LIME)]
    for i, (a, b, col) in enumerate(steps):
        x = 60 + i * 304
        if i < 5:
            S.route([(x + 276, 870), (x + 301, 870)])
        S.card(x, 800, 276, a, b, col, 140, tsize=18, bsize=14.5)
    S.footnote("≤ 5 tool calls a turn; 12 core tools (ceiling E17) + rehearse_switch, end_roleplay, attach_figure. Source: prototype/api/plux/tools.py, lanes.py, ledger.py.")


# ------------------------------------------------------------------ 05 retrieval
@sheet("retrieval", "Retrieval: Graph First", "search_notes over the KG and the notes", "search")
def s_retrieval(S, n):
    S.header(n, "Retrieval: Graph First", "search", "Words find graph nodes, edges bring the material, and ranking happens only inside that scope (DSY-01).")
    S.columns(["Message", "Embed once", "Find nodes", "Keep skills", "Walk edges", "Rank in scope", "Passages"])
    Y, HH = 215, 230
    for i in range(6):
        S.route([(mid(i), Y + 115), (COLX[i + 1] - 3, Y + 115)])
    S.card(COLX[0], Y, CW, "Student Words", "The turn text, or the forced query on a deeper pass", BLUE, HH, "user")
    S.card(COLX[1], Y, CW, "One Embedding", "text-embedding-3-large at 768; LRU of 10,000; memory search reuses it", PURPLE, HH, "openai")
    S.card(COLX[2], Y, CW, "Three Lists, RRF", "Full text (name > alias > text), pgvector halfvec cosine, frontier skills; fused k = 30", PURPLE, HH, "search")
    S.card(COLX[3], Y, CW, "≤ 10 Skills", "Only graphs the student can see: cs sees cs + common; founder sees founder", GREEN, HH, "filter")
    S.card(COLX[4], Y, CW, "Recursive SQL", "Prerequisites 2 steps out, parent topics and siblings, then covers edges to notes", GREEN, HH, "graph", "graph-sql")
    S.card(COLX[5], Y, CW, "Rank Inside", "Notes score by best paragraph. Floors: note 0.43, link 0.49. Below: cite nothing", YELLOW, HH, "target")
    S.card(COLX[6], Y, CW, "4 Passages", "{id, pages, sources} back to the model, cited as [id]", LIME, HH, "quote", "citations")
    S.code(60, 490, 800, "GROUND()  ·  WHAT RUNS, IN ORDER", [
        "q    = embed(text)                     -- cached, 768 dims",
        "fts  = rank(name:A, aliases:B, text:C) -- 'english' config",
        "vec  = 1 - (emb <=> q)                 -- halfvec cosine",
        "rrf  = Σ 1 / (30 + rank_i)             -- fts, vec, frontier",
        "keep = top 10 skills in visible graphs",
        "scope= prereqs(d<2) ∪ topics ∪ siblings ∪ covers",
        "rank passages WHERE node IN scope      -- never corpus-wide",
        "return 4 passages >= floor, else []    -- cite nothing",
    ], 15, 300, hi=(6,))
    S.rect(900, 490, 560, 300, MINT, RULE, rx=14)
    S.text(924, 524, "I-405 · 42 STUDENT-WORDED QUESTIONS", 14, 700, MUTED, ls=1.3)
    for i, (lab, a, b) in enumerate([("Skill recall@5", 92.9, 83.3), ("Note recall@5", 88.1, 64.3)]):
        yy = 566 + i * 104
        S.text(924, yy, lab, 16, 600)
        S.rect(924, yy + 12, 3.6 * a, 24, LIME, INK, rx=6); S.text(924 + 3.6 * a + 8, yy + 30, f"{a} graph first", 14, 600)
        S.rect(924, yy + 44, 3.6 * b, 24, "#FFFFFF", INK, rx=6); S.text(924 + 3.6 * b + 8, yy + 62, f"{b} words only", 14, 400, MUTED)
    S.text(924, 776, "Measured at 256 dims; the 768 rerun confirmed k = 30.", 13, 400, MUTED)
    S.card(1500, 490, 366, "Fallbacks, logged", "no_node · low_rank · no_scope · no_vector (words only). retrieval_events keeps a hash of the question, never its text or the student.", SALMON, 300, "list")
    strip(S, "WHY THIS SHAPE", [("0.92 vs 0.52", "full text vs dense only on an earlier gold set: dense never runs alone"),
          ("≤ 10", "skills in scope, so ranking cost follows scope, not corpus size"),
          ("25,455 + 2,301", "node and note vectors seeded at start; words only for the first ~45 s"),
          ("350 / 900 ms", "ground() p50 / p95 target (04d §8), not measured")])
    S.footnote("Source: kb/src/kb/{ground,retrieve,vectors}.py · plux/retrieval_port.py · ops/insights/I-405 · DSY-01.")


# ------------------------------------------------------------------ 06 graph sql
@sheet("graph-sql", "Graph Traversal in SQL", "WITH RECURSIVE over kg_edges", "graph")
def s_graphsql(S, n):
    S.header(n, "Graph Traversal in SQL", "graph", "The graph lives in two Postgres tables. Walks are plain recursive CTEs, no graph database (D013).")
    S.code(60, 190, 960, "RETRIEVE.PREREQS(GRAPH, SKILL, DEPTH = 3)", [
        "WITH RECURSIVE r(skill, depth, path) AS (",
        "  SELECT e.dst, 1, ARRAY[e.src, e.dst]",
        "  FROM kg_edges e JOIN kg_nodes n",
        "    ON n.id = e.dst AND n.kind = 'skill' AND n.graph = ANY(:g)",
        "  WHERE e.src = :skill AND e.type = 'requires'",
        "UNION ALL",
        "  SELECT e.dst, r.depth + 1, r.path || e.dst",
        "  FROM r JOIN kg_edges e ON e.src = r.skill AND e.type = 'requires'",
        "  JOIN kg_nodes n ON n.id = e.dst AND n.graph = ANY(:g)",
        "  WHERE r.depth < :d AND e.dst <> ALL(r.path)   -- no cycles",
        ")",
        "SELECT skill, name, graph, min(depth) AS depth",
        "FROM r JOIN kg_skills USING (skill) GROUP BY 1,2,3 ORDER BY 4;",
    ], 14.5, None, hi=(9,))
    S.code(60, 605, 470, "SKILLS_UNDER(NODE)", [
        "-- course/topic -> skills",
        "walk part_of edges downward",
        "WHERE depth < 2",
        "-- L1 -> L2 -> L3, two hops",
    ], 14.5, 170)
    S.code(550, 605, 470, "_SCOPE(SKILLS)  ·  USED BY GROUND()", [
        "prereqs(skill, d < 2)",
        "∪ parent topics (part_of up)",
        "∪ sibling skills (same topic)",
        "JOIN kg_skill_material  -- covers",
    ], 14.5, 170)
    # mini graph
    gx, gy = 1070, 190
    S.rect(gx, gy, 796, 586, MINT, RULE, rx=14)
    S.text(gx + 24, gy + 34, "ILLUSTRATION · ONE PREREQUISITE WALK", 14, 700, MUTED, ls=1.3)
    def node(x, y, lab, col, w=150):
        S.rect(x - w / 2, y - 20, w, 40, col, INK, rx=20)
        S.text(x, y + 6, lab, 15, 600, INK, "middle")
    def edge(a, b, lab=None, dash=False, col=INK):
        S.route([a, b], color=col, dash=dash, sw=2, label=lab, lpos=((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 4) if lab else None)
    C = (gx + 398, gy + 90); T1 = (gx + 220, gy + 190); T2 = (gx + 580, gy + 190)
    K = (gx + 580, gy + 300); A = (gx + 400, gy + 400); B = (gx + 700, gy + 400); R = (gx + 230, gy + 500)
    N = (gx + 640, gy + 520)
    edge((T1[0], T1[1] - 20), (C[0] - 60, C[1] + 20), "part_of"); edge((T2[0], T2[1] - 20), (C[0] + 60, C[1] + 20), "part_of")
    edge((K[0], K[1] - 20), (T2[0], T2[1] + 20), "part_of")
    edge((K[0] - 50, K[1] + 20), (A[0] + 40, A[1] - 20), "requires", col="#C2410C")
    edge((K[0] + 50, K[1] + 20), (B[0] - 20, B[1] - 20), None, col="#C2410C")
    edge((A[0] - 50, A[1] + 20), (R[0] + 40, R[1] - 20), "depth 2", col="#C2410C")
    edge((N[0] - 10, N[1] - 20), (A[0] + 50, A[1] + 20), "covers", dash=True)
    node(*C, "Course · L1", BLUE, 170); node(*T1, "Topic · L2", GREEN); node(*T2, "Topic · L2", GREEN)
    node(*K, "Heaps (asked)", ORANGE, 170); node(*A, "Trees · d1", YELLOW); node(*B, "Arrays · d1", YELLOW)
    node(*R, "Recursion · d2", YELLOW, 170); node(*N, "Note part", PURPLE)
    S.text(gx + 24, gy + 566, "Rank = 1 / depth. Orange: requires edges walked. Example names only.", 13, 400, MUTED)
    cards = [("Cycle-safe", "path array; a node already on the path is skipped", GREEN),
             ("Graph-scoped", "n.graph = ANY(visible): cs reaches common, not founder", BLUE),
             ("No graph DB", "D013: Postgres only; Apache AGE rejected; one backup, one store", YELLOW),
             ("explain_path", "Uses in-memory kgdata from seed JSON, not this SQL", PURPLE)]
    for i, (a, b, col) in enumerate(cards):
        S.card(60 + i * 458, 815, 430, a, b, col, 120, tsize=19, bsize=15.5)
    S.footnote("Source: kb/src/kb/retrieve.py (prereqs, skills_under, _scope, visible) · kb/migrations · DECISIONS D013.")


# ------------------------------------------------------------------ 07 citations
@sheet("citations", "Grounding & Citations", "Every taught fact carries its source", "quote")
def s_cites(S, n):
    S.header(n, "Grounding & Citations", "quote", "Sources are cited for every taught fact. Code, not the model, decides which citations survive and how they are labelled.")
    S.columns(["Retrieve", "Model writes", "Cite filter", "Label", "Stream", "Screen", ""])
    Y, HH = 215, 220
    for i in range(5):
        S.route([(mid(i), Y + 110), (COLX[i + 1] - 3, Y + 110)])
    S.card(COLX[0], Y, CW, "search_notes", "Passages come back as {id, pages, sources}", PURPLE, HH, "search", "retrieval")
    S.card(COLX[1], Y, CW, "Cites by [id]", "The model must put [id] after the sentence it supports", PURPLE, HH, "openai")
    S.card(COLX[2], Y, CW, "_cites()", "Keeps only ids retrieved in this turn; invented ids are dropped", GREEN, HH, "filter")
    S.card(COLX[3], Y, CW, "Source Label", "course code · exam · year · question no. · pages. Never the title (anonymity)", YELLOW, HH, "doc", "kg-schema")
    S.card(COLX[4], Y, CW, "done Event", "SSE done carries cites and sources with the reply", LIME, HH, "chat")
    S.card(COLX[5], Y, CW, "Source Chips", "Shown under the reply; dev_only documents get no link", BLUE, HH, "eye")
    S.card(COLX[6], Y, CW, "AI Notes", "Notes written by the model are labelled \"not checked by a person\"", SALMON, HH, "spark")
    rules = [("No cite, teaching reply", "deeper=true: the client re-asks with forced search, read-only tools; the new answer wins only if it cites", GREEN2, "refresh"),
             ("No cite, side lane", "NO_NOTES line instead of an ungrounded answer", SALMON, "lock"),
             ("\"A needs B\"", "Kept only if a direct requires edge exists in kg_edges", GREEN, "graph"),
             ("Record numbers", "CGPA, credits, hours next to a record word must be in data shown this turn", GREEN, "check")]
    for i, (a, b, col, ic) in enumerate(rules):
        S.card(60 + i * 458, 490, 430, a, b, col, 170, ic, tsize=19, bsize=15.5)
    S.code(60, 700, 1100, "STREAM SHAPE (FIELDS FROM ROUTER.PY; VALUES ILLUSTRATIVE)", [
        'data: {"type":"text","text":"A heap keeps the smallest key at the root [p_812]."}',
        'data: {"type":"done","cites":["p_812"],',
        '       "sources":[{"id":"p_812","label":"<course> · <exam> <year> · Q<n> · p. 3"}]}',
    ], 14.5, 140)
    S.card(1200, 700, 666, "Honest numbers", "The claim validator measured 73% recall with 1% wrong blocks, against a target of 95 / 2. A dropped sentence gets a back-off line at the end of the reply.", SALMON, 140, "gauge")
    S.footnote("Source: plux/agent.py (_cites, deeper pass) · plux/claims.py · plux/router.py · kb sources_of · v2-final-demo back-off placement.")


def band(S, y, label, col):
    S.rect(60, y, 1806, 4, col, "none", rx=2, sw=0)
    S.text(60, y - 8, label, 13, 700, MUTED, ls=1.3)


# ------------------------------------------------------------------ 08 kg schema
@sheet("kg-schema", "Knowledge Graph Schema", "Course → topic → skill → notes and questions", "postgresql")
def s_kg(S, n):
    S.header(n, "Knowledge Graph Schema", "postgresql", "One node table with typed twins, one edge table, then the content the OCR pipeline produced at the bottom.")
    band(S, 196, "SPINE · EVERY NODE AND EDGE", INK)
    S.entity(60, 212, 330, "kg_nodes", [("id", "text", "PK"), ("kind", "course|topic|skill|…", ""), ("graph", "cs|aids|me|econ|…", "IX"), ("origin", "text", "")], GREEN)
    S.entity(420, 212, 330, "kg_edges", [("src", "text", "FK"), ("dst", "text", "FK"), ("type", "text", "IX"), ("w", "real", ""), ("status", "proposed|…", "")], GREEN)
    S.route([(390, 270), (417, 270)], sw=2); S.route([(417, 300), (390, 300)], sw=2)
    S.card(780, 212, 330, "Edge types", "part_of · requires · tests · covers · derived_from · needs · same_as", MINT, 150, "graph", "graph-sql", tsize=19, bsize=15.5)
    # sizes table
    tx, ty = 1150, 212
    S.rect(tx, ty, 716, 190, "#FFFFFF", INK, rx=12)
    hdr = ["Graph", "Courses", "Topics", "Skills", "Questions"]
    data = [("CSE", 129, 390, 1583, 3922), ("AI & DS", 126, 367, 1512, 4015), ("ME", 111, 368, 1431, 3545), ("Econ", 108, 382, 1503, 3338)]
    for j, h in enumerate(hdr):
        S.text(tx + 20 + j * 140 + (0 if j == 0 else 100), ty + 30, h.upper(), 12.5, 700, MUTED, "start" if j == 0 else "end", ls=1)
    for i, row in enumerate(data):
        yy = ty + 62 + i * 28
        for j, v in enumerate(row):
            S.text(tx + 20 + j * 140 + (0 if j == 0 else 100), yy, v if j == 0 else f"{v:,}", 15, 600 if j == 0 else 400, INK, "start" if j == 0 else "end")
    S.text(tx + 20, ty + 176, "Plus Founder and Design graphs. All graphs: 32,380 nodes, 25,147 vectors (ops/status.md).", 12.5, 400, MUTED)
    band(S, 436, "LEVELS · TWIN TABLES, ONE ROW PER NODE (THREE LEVELS SINCE 17 NOV)", BLUE)
    S.entity(60, 452, 330, "kg_courses · L1", [("id", "text", "PK"), ("course_code", "text", "UQ"), ("name", "text", "")], BLUE)
    S.entity(480, 452, 330, "kg_topics · L2", [("id", "text", "PK"), ("name", "text", "")], BLUE)
    S.entity(900, 452, 330, "kg_skills · L3", [("id", "text", "PK"), ("name", "text", ""), ("aliases", "text[]", "")], BLUE)
    S.route([(480, 500), (393, 500)], label="part_of", lpos=(436, 490))
    S.route([(900, 500), (813, 500)], label="part_of", lpos=(856, 490))
    S.route([(1230, 520), (1290, 520), (1290, 560), (1233, 560)], color="#C2410C", label="requires", lpos=(1330, 545))
    S.card(1380, 452, 486, "Views over the spine", "kg_skill_material (skill → notes, resources) · kg_node_courses · kg_skill_canonical (same_as) · kg_search_rows (full text)", MINT, 140, "layers", tsize=19, bsize=15)
    band(S, 636, "CONTENT · FROM THE OCR PIPELINE AND LIVE UPLOADS", YELLOW)
    S.entity(60, 652, 280, "kg_notes", [("id", "text", "PK"), ("title", "text", ""), ("origin", "ocr|ai|upload", "")], YELLOW, "→ skills by covers edges")
    S.entity(360, 652, 290, "kg_note_parts", [("note_id", "text", "FK"), ("ord", "int", ""), ("pages", "int[]", ""), ("part_text", "text", ""), ("tsv", "tsvector", "GEN")], YELLOW)
    S.entity(670, 652, 290, "kg_questions", [("id", "text", "PK"), ("stem", "text", ""), ("trust", "proposed→calibrated", ""), ("difficulty", "1–10", "")], YELLOW, "→ skills by tests edges")
    S.entity(980, 652, 260, "kg_answers", [("question_id", "text", "FK"), ("answer", "text", ""), ("grading", "→ kg_answer_grading", "")], YELLOW)
    S.entity(1260, 652, 290, "kg_question_sources", [("question_id", "text", "FK"), ("exam", "text", ""), ("year", "int", ""), ("number", "text", ""), ("marks", "real", "")], YELLOW)
    S.entity(1570, 652, 296, "documents", [("id", "text", "PK"), ("sha256", "text", "UQ"), ("course_code", "text", ""), ("exam_year", "int", ""), ("page_count", "int", ""), ("dev_only", "bool", "")], YELLOW)
    S.route([(360, 700), (343, 700)], sw=2)
    S.route([(980, 700), (963, 700)], sw=2); S.route([(1260, 700), (1243, 700), (1243, 700)], head=False, sw=0.01)
    S.rect(60, 900, 1806, 96, MINT, RULE, rx=14)
    S.text(84, 932, "ALSO IN THE CONTENT LAYER", 14, 700, MUTED, ls=1.3)
    S.text(84, 966, "kg_vectors (node, halfvec 768) · kg_part_vectors (note part, halfvec 768) · kg_hints · kg_answer_grading · kg_external_passages (figures) · kg_node_summaries · bank_releases", 16, 500, family=MONO)
    S.footnote("Source: kb/migrations 001–025 · kb/SCHEMA.md · kg/build. Column lists are trimmed to the ones the code reads most.")


# ------------------------------------------------------------------ 09 content pipeline
@sheet("content-pipeline", "Content Pipeline", "A student's PDF becomes graph content", "scan")
def s_pipe(S, n):
    S.header(n, "Content Pipeline", "scan", "How an uploaded PDF becomes notes in the graph. gpt-5.6-terra reads and tags; code checks every tag before it is saved.")
    band(S, 196, "STUDENT UPLOAD · kb/src/kb/ingest", BLUE)
    Y2, HH = 226, 236
    for i in range(6):
        S.route([(mid(i), Y2 + 118), (COLX[i + 1] - 3, Y2 + 118)])
    S.card(COLX[0], Y2, CW, "sha256 Dedupe", "Same file twice is stored once (documents.sha256)", BLUE, HH, "lock")
    S.card(COLX[1], Y2, CW, "Page to Text", "pypdfium2 renders each page; gpt-5.6-terra reads it as an image. 4 pages at once, ≤ 40 pages", PURPLE, HH, "openai")
    S.card(COLX[2], Y2, CW, "Clean · Split · Embed", "Names and roll numbers stripped; parts with page numbers; text-embedding-3-large", GREEN, HH, "filter")
    S.card(COLX[3], Y2, CW, "Off-topic Gate", "Similarity below 0.45 to the graph: rejected, never tagged", SALMON, HH, "shield")
    S.card(COLX[4], Y2, CW, "Course Guess", "Top-3 courses, then a shortlist of skills to tag against", PURPLE, HH, "target")
    S.card(COLX[5], Y2, CW, "Group & Tag", "The model tags parts with skills; code checks every tag; up to 2 retries; keep or reject", GREEN, HH, "check")
    S.card(COLX[6], Y2, CW, "One Transaction", "Notes, parts and covers edges saved together; then vectors", YELLOW, HH, "db", "kg-schema")
    S.text(60, 520, "WHAT GETS SAVED", 14, 700, MUTED, ls=1.3)
    S.add(f'<line x1="60" y1="532" x2="1866" y2="532" stroke="{RULE}" stroke-width="1.25"/>')
    W = [("documents", "sha256, course, dev_only"), ("kg_notes", "one note per upload"), ("kg_note_parts", "text, pages[], tsvector"),
         ("kg_edges", "covers → skills (proposed)"), ("kg_part_vectors", "halfvec 768")]
    for i, (a_, b_) in enumerate(W):
        db(S, 60 + i * 364, 550, 340, a_, b_)
    cards = [("Model reads, code decides", "Tags outside the shortlist or below the checks are dropped, never saved", GREEN, "check"),
             ("Anonymity", "Labels use course, exam, year, number, pages; never names or titles", GREEN, "lock"),
             ("dev_only documents", "Usable for search, never linked to students", BLUE, "doc"),
             ("No human review", "New edges carry status 'proposed'; the code checks are the gate", SALMON, "eye")]
    for i, (a_, b_, col, ic) in enumerate(cards):
        S.card(60 + i * 458, 690, 430, a_, b_, col, 150, ic, tsize=19, bsize=15.5)
    S.footnote("Source: kb/src/kb/ingest (read.py: pages read by LLM_MODEL as vision; model.py; text.py) · kb/migrations.")


# ------------------------------------------------------------------ 10 memory + chat schema
@sheet("memory-schema", "Memory & Chat Schema", "Our own memory store and the chat records", "db")
def s_mem(S, n):
    S.header(n, "Memory & Chat Schema", "db", "Plain Postgres rows with dates and status. One write gate in code, one delete path that reaches everything.")
    band(S, 196, "AGENT MEMORY", YELLOW)
    S.entity(60, 212, 420, "p1_memory", [("id", "uuid", "PK"), ("student_id", "text", "FK"), ("type", "about|learning|goals|pointers", ""),
             ("name", "text", "UQ"), ("description", "text", ""), ("body", "text", ""), ("status", "active|proposed|superseded…", ""),
             ("origin", "stated|inferred", ""), ("superseded_by", "uuid", "FK"), ("pinned", "bool", ""), ("learned_day · expires_day", "date", ""),
             ("use_count", "int", ""), ("fts", "tsvector 'english'", "GEN")], YELLOW, "UNIQUE (student_id, name) WHERE active · ≤ 40 per student")
    S.entity(510, 212, 380, "p1_memory_log", [("memory_id", "uuid", "FK"), ("op", "text", ""), ("actor", "text", ""), ("before · after", "jsonb", "")], YELLOW, "NULL bodies after forget")
    S.entity(510, 400, 380, "p1_memory_tombstones", [("student_id", "text", "FK"), ("name_sha256", "text", "PK")], SALMON, "a forgotten name stays forgotten")
    S.entity(510, 548, 380, "p1_vectors", [("owner_kind · owner_id", "text", "PK"), ("model · text_sha", "text", ""), ("emb", "halfvec", "")], PURPLE, "no ANN index: ≤ 40 rows, exact scan")
    band(S, 196 + 0, "", YELLOW)
    S.text(960, 188, "CHAT SESSIONS", 13, 700, MUTED, ls=1.3)
    S.entity(960, 212, 290, "p1_threads", [("id", "uuid", "PK"), ("student_id", "text", "FK"), ("kind", "dock|board|onboard", ""), ("summary", "text", ""), ("summary_upto", "turn ref", ""), ("frozen", "bool", "")], GREEN, "one open per surface; idle 2 h closes")
    S.entity(1270, 212, 300, "p1_turns", [("id", "uuid", "PK"), ("thread_id", "uuid", "FK"), ("client_turn_id", "text", "UQ"), ("kind", "main|aside|note", ""), ("text", "text", ""), ("redacted", "bool", "")], GREEN, "never deleted by folding")
    S.route([(1270, 260), (1253, 260)], sw=2)
    S.entity(1590, 212, 276, "p1_tool_calls", [("turn_id", "uuid", "FK"), ("tool", "text", ""), ("args · result", "jsonb", "")], GREEN)
    S.entity(1590, 380, 276, "p1_voice_pending", [("student_id", "text", "PK"), ("action", "jsonb", ""), ("expires", "20 s", "")], BLUE, "one pending per student")
    S.entity(960, 470, 290, "p1_session_notes", [("student_id", "text", "FK"), ("note", "text", ""), ("from_thread", "uuid", "FK")], GREEN, "the \"last time\" note")
    S.entity(1270, 470, 300, "retrieval_events", [("query_sha", "text", ""), ("fallback", "text", ""), ("at", "timestamptz", "")], PURPLE, "no student, no question text")
    S.card(1590, 548, 276, "Off the record", "RAM only, ≤ 20 messages, 2 h. No row anywhere.", SALMON, 130, "lock", tsize=18, bsize=15)
    # why not mem0 table
    ty = 730
    S.text(60, ty, "WHY OUR OWN STORE, NOT A FRAMEWORK (03-MEMORY-AND-INSTRUCTIONS §3.1)", 14, 700, MUTED, ls=1.3)
    rows = [("mem0", "Extracts on every message (cost, stores chatter); add-only, so stale facts sit beside new ones", "Extract after the reply, seeing the nearest memories; supersede with history"),
            ("Letta / MemGPT", "The model edits its own core memory with tools every turn: too many write paths to audit", "One write path through a code gate (save())"),
            ("Zep / Graphiti", "A temporal graph database; D013 rules out a graph store; 40 facts need none", "Postgres rows with dates and status"),
            ("LangMem", "A framework dependency", "Two modules on the database we already run")]
    for i, (a, b, c) in enumerate(rows):
        y = ty + 16 + i * 62
        S.rect(60, y, 1806, 54, "#FFFFFF" if i % 2 else MINT, RULE, rx=8)
        S.text(80, y + 33, a, 17, 700)
        S.para(290, y + 23, b, 760, 14.5)
        S.para(1080, y + 23, "→ " + c, 760, 14.5, 600)
    S.footnote("Evals (evals/memory): privacy 0 stored · poisoning 0 active · forget 0 left. English stemming 0.74 vs simple 0.51 on recall.")


# ------------------------------------------------------------------ 11 profile schema
@sheet("profile-schema", "Student Profile Schema", "Who the student is, and who may change it", "user")
def s_prof(S, n):
    S.header(n, "Student Profile Schema", "user", "One typed profile the planner trusts, plus small tables for what the student said, set or disputed.")
    W = [("Onboarding", "Facts with a source tag", BLUE, "chat"),
         ("You page", "Language, tone, effort, habits", BLUE, "user"),
         ("update_profile tool", "Staged; saved only if no fallback", PURPLE, "tool"),
         ("Calendar", "Busy days, exams, free slots", BLUE, "calendar")]
    for i, (a, b, col, ic) in enumerate(W):
        y = 212 + i * 98
        S.card(60, y, 300, a, b, col, 84, ic, tsize=17, bsize=14)
        S.route([(360, y + 42), (440, y + 42), (440, 360), (517, 360)], sw=2)
    S.entity(520, 212, 520, "engine.students.profile_json  ·  StudentProfile", [
        ("student_id", "text", "PK"), ("programme", "cs|aids|me|econ|…", ""), ("year · current_semester", "int", ""),
        ("cgpa", "real", ""), ("goal_id · goal_ids", "kg_goals", "FK"), ("completed_courses", "course ids + grades", ""),
        ("self_declared_skills", "claims", ""), ("weekly_hours_available", "1–40, default 8", ""), ("preferred_modalities", "list", ""),
        ("interests", "list", "")], YELLOW, "Pydantic model; the engine store is the only writer; every change logged (planlog)", size=14.5)
    S.entity(1080, 212, 380, "p1_onboarding", [("student_id", "text", "FK"), ("fact", "text", ""), ("value", "jsonb", ""), ("source", "you_said|assumed|default|tested", "")], BLUE)
    S.entity(1490, 212, 376, "p1_you_settings", [("lang", "text", ""), ("tone", "text", ""), ("effort", "Quick|Balanced|Deep", ""), ("pick_ups", "jsonb", "")], BLUE)
    S.entity(1080, 400, 380, "p1_instructions", [("memory_paused", "bool", ""), ("habits_on · speech_on", "bool", ""), ("voice_mode", "text", ""), ("voice_patience", "text", "")], BLUE)
    S.entity(1490, 400, 376, "p1_you_disputes", [("student_id", "text", "FK"), ("field", "text", ""), ("claim · status", "text", "")], SALMON, "the student can say \"that's wrong\"")
    band(S, 620, "ENGINE TABLES THAT HANG OFF THE PROFILE", LIME)
    E = [("engine.evidence_log", [("student_id", "text", "FK"), ("skill", "text", "FK"), ("outcome · weight", "", "")]),
         ("engine.student_skill_state", [("student_id", "text", "FK"), ("skill", "text", "FK"), ("proof", "Elo 0.85", "")]),
         ("engine.plan_versions", [("student_id", "text", "FK"), ("version", "int", "PK"), ("plan", "jsonb", "")]),
         ("p1_calendar_busy · exams · slots", [("student_id", "text", "FK"), ("day", "date", ""), ("kind", "text", "")])]
    for i, (nm, cols) in enumerate(E):
        S.entity(60 + i * 458, 640, 430, nm, cols, LIME)
    R = [("S2 student card", "800 tokens in every model call", "layers", "context"), ("Planner", "Semester CP-SAT and week plan read it", "calendar", "adaptability"),
         ("CoreLoop sync", "sync_student: programme, semester, goals, grades, hours, CPI", "refresh", "personalisation"),
         ("Claims check", "Record numbers in a reply must match it", "check", "citations")]
    for i, (a, b, ic, l) in enumerate(R):
        S.card(60 + i * 458, 820, 430, "Read by · " + a, b, MINT, 120, ic, l, tsize=18, bsize=15)
    S.footnote("Source: prototype_1_3 engine store (StudentProfile) · prototype/api onboarding, you, instructions, calendar · planlog.")


def db(S, x, y, w, name, sub, col=YELLOW):
    S.rect(x, y, w, 64, "#FFFFFF", INK, rx=10)
    S.rect(x, y, 10, 64, col, INK, rx=4, sw=1)
    S.icon("db", x + 20, y + 18, 26)
    S.text(x + 56, y + 28, name, 14.5, 700, family=MONO)
    S.text(x + 56, y + 49, sub, 13, 400, MUTED)


# ------------------------------------------------------------------ 12 core loop
@sheet("core-loop", "Core Loop", "Answer → mastery → triggers → plan", "refresh")
def s_core(S, n):
    S.header(n, "Core Loop", "refresh", "One answer moves mastery, mastery fires triggers, triggers re-plan, and every step writes its own table. No model in this loop.")
    S.columns(["Answer", "Grade", "Mastery", "Triggers", "Plan", "Verify", "Show"])
    Y, HH = 215, 200
    for i in range(6):
        S.route([(mid(i), Y + 100), (COLX[i + 1] - 3, Y + 100)])
    S.card(COLX[0], Y, CW, "Student Answers", "A check, a review or a rapid-fire question", BLUE, HH, "user")
    S.card(COLX[1], Y, CW, "grading.py", "Compared with kg_answers; hint, retry, reveal and speed noted", GREEN, HH, "check")
    S.card(COLX[2], Y, CW, "CoreLoop", "bridge() → record_answer: B1PL posterior, FSRS-7 review due", LIME, HH, "target", "mastery")
    S.card(COLX[3], Y, CW, "Engine B", "submit_block: evidence, triggers T1–T7, micro re-plan", LIME, HH, "bolt", "adaptability")
    S.card(COLX[4], Y, CW, "Planner", "planning_states overlay → week plan; semester CP-SAT on macro triggers", LIME, HH, "calendar", "adaptability")
    S.card(COLX[5], Y, CW, "verify_plan", "Independent checker; PlanInvalid is never saved", GREEN, HH, "shield")
    S.card(COLX[6], Y, CW, "Today View", "show_cards and the Today page read the new plan", BLUE, HH, "eye")
    # writes
    S.text(60, 470, "WRITES · EACH STEP OWNS ITS TABLE", 14, 700, MUTED, ls=1.3)
    S.add(f'<line x1="60" y1="482" x2="1866" y2="482" stroke="{RULE}" stroke-width="1.25"/>')
    W = [(1, "kg_answers", "read only"), (2, "cl_answer_log", "append-only"), (3, "engine.evidence_log", "+ skill state"),
         (4, "planning_states", "overlay"), (5, "plan_versions", "one row per plan")]
    for i, nm, sub in W:
        S.route([(COLX[i] + 111, Y + HH), (COLX[i] + 111, 500 - 3)], dash=True, sw=2)
        db(S, COLX[i], 500, CW, nm, sub)
    db(S, COLX[2], 580, CW, "cl_skill_state", "posterior per skill")
    db(S, COLX[6], 500, CW, "p1_proposals", "agent plan changes")
    # engines
    S.text(60, 690, "THREE ENGINES ON ONE PROFILE", 14, 700, MUTED, ls=1.3)
    S.add(f'<line x1="60" y1="702" x2="1866" y2="702" stroke="{RULE}" stroke-width="1.25"/>')
    E = [("Mastery", "What the student can do: B1PL on a grid, proven rule, FSRS-7, nightly calibration", LIME, "target", "mastery"),
         ("Adaptability", "What changes when life does: triggers, week and semester re-plan, proposals", LIME, "calendar", "adaptability"),
         ("Personalisation", "Who this student is: goal, grades, hours, claims, placement, modality offers", LIME, "user", "personalisation"),
         ("Student Profile", "engine.students.profile_json: the one record all three read; sync_student keeps CoreLoop in step", YELLOW, "postgresql", "profile-schema")]
    for i, (a, b, col, ic, l) in enumerate(E):
        S.card(60 + i * 458, 722, 430, a, b, col, 130, ic, l, tsize=19, bsize=15)
    strip(S, "MEASURED RE-PLAN LATENCY, NO MODEL (I-504)", [("343 / 436 ms", "micro re-plan p50 / p95"), ("548 / 1,523 ms", "macro re-plan p50 / p95"),
          ("1,393 ms", "goal switch"), ("0", "model calls in the loop")], y=880, h=118)
    S.footnote("Source: experiments/core_loop_final (core-loop-final-1.2, core_loop_runtime) · prototype_1_3/engine.py · grading.py · ops/insights/I-504.", y=1040)


# ------------------------------------------------------------------ 13 mastery
@sheet("mastery", "Mastery Evaluation", "B1PL on a grid, proven rule, FSRS-7", "target")
def s_mastery(S, n):
    S.header(n, "Mastery Evaluation", "target", "A Bayesian estimate per skill, a strict \"proven\" rule, and spaced reviews so proof does not quietly decay.")
    S.code(60, 190, 900, "COREL00P · B1PL POSTERIOR (SKETCH OF THE MATHS IN CODE)".replace("0", "O"), [
        "theta grid   : -5 … 6, 221 points; prior N(0, 1.5)",
        "P(correct)   = g + (1 - g) · sigmoid(theta - b)    -- 1PL + guess floor",
        "update       : posterior ∝ prior · likelihood^w   -- w = credit weight",
        "forgetting   : half-life 30 days back toward the prior",
        "next question: P(correct) near 0.70 (band ± 0.20)",
        "proven       : P(theta ≥ level) ≥ 0.80",
        "             + 2 clean answers in 2 question families",
        "             + one fresh confirm",
        "advanced     : tau 0.90 on the hard band",
    ], 15, 290, hi=(5, 6, 7))
    S.rect(1000, 190, 866, 290, MINT, RULE, rx=14)
    S.text(1024, 224, "CREDIT WEIGHT PER ANSWER", 14, 700, MUTED, ls=1.3)
    Wt = [("clean", 1.0), ("changed answer", 0.85), ("slow", 0.85), ("after a lesson", 0.8), ("with a hint", 0.7),
          ("retry", 0.5), ("reveal (counts as wrong)", 0.5), ("rapid guess", 0.5)]
    for i, (lab, w) in enumerate(Wt):
        yy = 246 + i * 28
        S.text(1024, yy + 17, lab, 14.5, 500)
        S.rect(1240, yy + 3, 480 * w, 18, LIME if w == 1 else GREEN, INK, rx=5, sw=1)
        S.text(1240 + 480 * w + 8, yy + 17, f"{w:.2f}", 14, 600)
    C = [("FSRS-7 reviews", "Target retention 0.90; a lapse needs two strikes, so one slip does not reset a skill", GREEN, "clock"),
         ("Nightly calibration", "03:00 IST: item difficulty re-fit once it has 3 answers, anchored to known items", BLUE, "refresh"),
         ("Flags", "Rapid-guess and stuck flags change the credit and the next pick", SALMON, "eye"),
         ("Engine B fallback", "Elo proof at 0.85 for topics CoreLoop has not seen yet", YELLOW, "bolt")]
    for i, (a, b, col, ic) in enumerate(C):
        S.card(60 + i * 458, 520, 430, a, b, col, 150, ic, tsize=19, bsize=15.5)
    S.text(60, 712, "TABLES", 14, 700, MUTED, ls=1.3)
    S.add(f'<line x1="60" y1="724" x2="1866" y2="724" stroke="{RULE}" stroke-width="1.25"/>')
    T = [("cl_item*", "items, difficulty, families"), ("cl_learner", "one row per student"), ("cl_skill_state", "posterior, last seen"),
         ("cl_answer_log", "append-only evidence"), ("cl_attempt", "one check session"), ("cl_week_plan", "reviews due this week")]
    for i, (a, b) in enumerate(T):
        db(S, 60 + i * 304, 742, 280, a, b, LIME)
    S.card(60, 850, 1806, "Not built yet", "LLM grading of open answers (04e §9 is a spec only) · prove_it and test_out objects · the research-confidence formula. Grading today compares with kg_answers.", SALMON, 110, "lock", tsize=19, bsize=15.5)
    S.footnote("Source: experiments/core_loop_final (irt, fsrs, calibrate, proven) · prototype_1_3/engine.py (Elo) · grading.py.")


# ------------------------------------------------------------------ 14 adaptability
@sheet("adaptability", "Adaptability Engine", "Triggers, re-plans and proposals", "calendar")
def s_adapt(S, n):
    S.header(n, "Adaptability Engine", "calendar", "Evidence and life events fire triggers; code re-plans and verifies. The agent can only propose; the student approves.")
    band(S, 196, "FROM EVIDENCE TO A NEW PLAN", LIME)
    Y, HH = 222, 190
    for i in range(5):
        S.route([(mid(i), Y + 95), (COLX[i + 1] - 3, Y + 95)])
    S.card(COLX[0], Y, CW, "Evidence", "Answers, missed sessions, busy days, goal or hours change", BLUE, HH, "list")
    S.card(COLX[1], Y, CW, "Triggers T1–T7", "Micro T1–T3 · macro T4–T7. Priority T7, T6, T5, T2, T3, T1, T4", ORANGE, HH, "bolt")
    S.card(COLX[2], Y, CW, "Week Plan", "weekly.py presets: PROTECT_CPI, BALANCED, GOAL_SPRINT", LIME, HH, "calendar")
    S.card(COLX[3], Y, CW, "Semester Plan", "OR-Tools CP-SAT over degree_rules; minimal conflict set if infeasible", LIME, HH, "t:CP")
    S.card(COLX[4], Y, CW, "verify_plan", "A separate checker. PlanInvalid is never saved", GREEN, HH, "shield")
    S.card(COLX[5], Y, CW, "plan_versions", "New version row; Today reads it", YELLOW, HH, "postgresql")
    S.card(COLX[6], Y, CW, "Busy Days", "TAKERS = 2 days absorb the work; ≤ 56 days ahead", BLUE, HH, "clock")
    band(S, 470, "WHEN THE AGENT WANTS A CHANGE · PROPOSALS (p1_proposals)", PURPLE)
    Y2 = 496
    for i in range(5):
        S.route([(mid(i), Y2 + 95), (COLX[i + 1] - 3, Y2 + 95)])
    S.card(COLX[0], Y2, CW, "propose_change", "The model names a kind and arguments", PURPLE, HH, "tool", "tools")
    S.card(COLX[1], Y2, CW, "Dry Run", "Applied to a copy of the plan, never the real one", GREEN, HH, "layers")
    S.card(COLX[2], Y2, CW, "control.decide", "invalid · ask · apply_undo", ORANGE, HH, "filter")
    S.card(COLX[3], Y2, CW, "Student Approves", "Tap, or \"confirm\" by voice within 20 s", BLUE, HH, "user", "voice")
    S.card(COLX[4], Y2, CW, "Version Re-check", "Plan changed meanwhile? Re-run, don't apply", GREEN, HH, "refresh")
    S.card(COLX[5], Y2, CW, "Applied + Undo", "New plan version; one-tap undo", LIME, HH, "check")
    S.card(COLX[6], Y2, CW, "Stale After 7 Days", "Old proposals expire, not applied late", SALMON, HH, "clock")
    S.card(60, 730, 890, "Kinds that reach the engine", "change_goal · busy_day · set_hours", GREEN, 110, "check", tsize=19, bsize=16)
    S.card(976, 730, 890, "Kinds with no engine change yet", "add_review · pin_first · defer · set_minutes · set_steps_done (accepted, not applied)", SALMON, 110, "lock", tsize=19, bsize=16)
    strip(S, "MEASURED (I-504), NO MODEL IN THE LOOP", [("343 / 436 ms", "micro re-plan p50 / p95"), ("548 / 1,523 ms", "macro re-plan p50 / p95"),
          ("1,393 ms", "goal switch end to end"), ("7 days", "proposal lifetime")], y=870, h=118)
    S.footnote("Source: prototype_1_3/engine.py (triggers), weekly.py, semester CP-SAT, verify_plan · plux control.decide, p1_proposals · v2-final-demo busy_day.")


# ------------------------------------------------------------------ 15 personalisation
@sheet("personalisation", "Personalisation Engine", "Who the student is shapes plan, pace and voice", "user")
def s_pers(S, n):
    S.header(n, "Personalisation Engine", "user", "What the student tells us sets starting points; only answered questions move mastery.")
    S.text(60, 180, "INPUTS", 14, 700, MUTED, ls=1.3)
    S.text(760, 180, "WHERE IT GOES", 14, 700, MUTED, ls=1.3)
    S.text(1400, 180, "EFFECT", 14, 700, MUTED, ls=1.3)
    I = [("Profile sync", "sync_student: programme, semester, goals, grades, hours, CPI", YELLOW, "postgresql", "profile-schema"),
         ("Rapid fire placement", "3–8 questions from a pool of 40; stops when the week-1 set is stable", LIME, "bolt", None),
         ("Claims", "\"I know recursion\" sets a prior only; never moves theta (PRN-01)", SALMON, "chat", None),
         ("You settings", "Language, tone, effort Quick · Balanced · Deep, habits", BLUE, "user", None),
         ("Memory", "about · learning · goals · pointers, ≤ 40 facts", YELLOW, "brain", "memory-schema")]
    for i, (a, b, col, ic, l) in enumerate(I):
        y = 205 + i * 150
        S.card(60, y, 560, a, b, col, 126, ic, l, tsize=19, bsize=15.5)
    hubs = [("CoreLoop priors", 245, LIME, "mastery"), ("Week + semester planner", 455, LIME, "adaptability"), ("Context S1 · S2 · S3", 665, GREEN, "context")]
    for nm, y, col, l in hubs:
        S.card(760, y, 500, nm, "", col, 96, None, l, tsize=20)
    E = [(1400, 205, "Starting difficulty per skill", "No cold start at 0 for a student who already knows it"),
         (1400, 375, "Plan fits hours, goal, grades", "Preset picked by goal and CPI risk; hours cap the week"),
         (1400, 545, "Tone, language, effort", "The same answer, said the way this student wants"),
         (1400, 715, "Modality offers", "Only modes in the MOD-11 OFFERS table, inside the fit band")]
    for x, y, a, b in E:
        S.card(x, y, 466, a, b, MINT, 140, None, tsize=19, bsize=15.5)
    links = [(0, 0), (1, 0), (2, 0), (0, 1), (3, 2), (4, 2)]
    for a, h in links:
        ya = 205 + a * 150 + 63
        yh = hubs[h][1] + 48
        xm = 690
        S.route([(620, ya), (xm, ya), (xm, yh), (757, yh)], sw=2, r=8)
    S.route([(1260, 293), (1397, 275)], sw=2); S.route([(1260, 503), (1330, 503), (1330, 445), (1397, 445)], sw=2)
    S.route([(1260, 713), (1330, 713), (1330, 615), (1397, 615)], sw=2); S.route([(1260, 730), (1330, 730), (1330, 785), (1397, 785)], sw=2, dash=True)
    S.card(60, 960 - 10, 1806, "Rule", "Claims and settings change starting points and style; only graded answers change what Plux believes the student can do. Not built: the research-confidence formula.", SALMON, 76, None, tsize=17, bsize=14.5)
    S.footnote("Source: core_loop_runtime sync_student, rapid fire (POOL 40) · PRN-01 · MOD-11 OFFERS · p1_you_settings · memory.py.", y=1052)


# ------------------------------------------------------------------ 16 voice
@sheet("voice", "Voice Calls", "Latency, tools and the research pause", "mic")
def s_voice(S, n):
    S.header(n, "Voice Calls", "mic", "Speech in runs in the browser, speech out on a CPU container, and the same agent and tools sit in between.")
    x0, x1, t1 = 300, 1840, 4.2
    X = lambda t: x0 + (x1 - x0) * t / t1  # noqa: E731
    S.text(60, 190, "ONE SPOKEN QUESTION · MEASURED TIMES (SECONDS AFTER THE STUDENT STOPS)", 14, 700, MUTED, ls=1.3)
    for k in range(0, 9):
        t = k * 0.5
        S.add(f'<line x1="{X(t):.1f}" y1="210" x2="{X(t):.1f}" y2="560" stroke="{RULE}" stroke-width="1" stroke-dasharray="3 4"/>')
        S.text(X(t), 584, f"{t:.1f} s", 13, 500, MUTED, "middle")
    lanes = [("Browser · Parakeet STT", BLUE), ("Reflex line", LIME), ("Server · agent", PURPLE), ("tts · speech out", ORANGE), ("Speaker", GREEN)]
    for i, (lab, col) in enumerate(lanes):
        y = 222 + i * 68
        S.text(60, y + 32, lab, 16, 600)
    def bar(i, a, b, col, lab, dash=None):
        y = 222 + i * 68
        S.rect(X(a), y + 8, X(b) - X(a), 40, col, INK, rx=8, dash=dash)
        S.text(X(a) + 10, y + 34, lab, 14, 600)
    bar(0, 0, 0.76, BLUE, "Parakeet 0.37–0.76 s")
    bar(1, 0.065, 1.2, LIME, "\"Okay, one moment.\" at 65 ms")
    bar(2, 0.76, 2.8, PURPLE, "context + presearch, then the model writes")
    bar(3, 2.8, 3.4, ORANGE, "first audio 0.40–0.67 s")
    bar(4, 3.4, 4.15, GREEN, "reply, sentence by sentence")
    S.rect(X(1.2), 222 + 4 * 68 + 8, X(3.4) - X(1.2), 40, "#FFFFFF", "#C2410C", rx=8, dash="6 5")
    S.text((X(1.2) + X(3.4)) / 2, 222 + 4 * 68 + 34, "≈ 2 s of silence (honest gap)", 14, 700, "#C2410C", "middle")
    C = [("Same 15 tools", "Voice is a turn with mode=ptt|call; the agent, tools, checks and citations are the same", PURPLE, "tool", "tools"),
         ("Plan change by voice", "Pending action (p1_voice_pending); code reads it back; \"confirm\" or \"pakka\" within 20 s. Goal changes are tap-only", BLUE, "check", "adaptability"),
         ("Code grammar", "\"cancel\", \"stop\", \"haan\" matched by voice/grammar.py; never reach the model", GREEN, "shield", None),
         ("Say by reference", "Each sentence is stored first; the browser fetches audio by ref, so the voice can only say stored text", YELLOW, "speaker", None)]
    for i, (a, b, col, ic, l) in enumerate(C):
        S.card(60 + i * 458, 620, 430, a, b, col, 170, ic, l, tsize=19, bsize=15)
    S.card(60, 820, 890, "Research pauses (graph retrieval, deeper pass)", "Presearch runs beside the context build (≤ 1.2 s), so most retrieval hides inside the reflex window. A deeper pass shows \"Searching your notes\" on screen; nothing is spoken during it.", MINT, 160, "search", "retrieval", tsize=19, bsize=15.5)
    S.card(976, 820, 890, "Barge-in", "Talking over Plux stops the audio; POST /api/plux/heard trims the stored reply to what was actually heard, so memory and history match what the student heard.", MINT, 160, "mic", tsize=19, bsize=15.5)
    S.footnote("Measured: STT and tts on CPU; reflex to reply 3.2–3.4 s; gap between sentences ≤ 53 ms (n+1 fetched while n plays). Model time varies by turn.")


# ------------------------------------------------------------------ 17 scale
@sheet("scale", "Scale, Caching & Cost", "What holds, measured cost, the next levers", "gauge")
def s_scale(S, n):
    S.header(n, "Scale, Caching & Cost", "gauge", "Built and checked for one judge at a time. No load test has been run; the arithmetic below uses measured inputs.")
    cols = [(60, "PRESSURE", 250), (330, "BUILT TODAY", 520), (870, "WHY IT HOLDS", 500), (1390, "NEXT LEVER", 476)]
    for x, h, w in cols:
        S.text(x, 186, h, 13, 700, MUTED, ls=1.3)
    rows = [("Model rate limits", "8 Postgres-counted slots for every call", "Holds across API processes; nobody waits past 1.5 s", "Raise LLM_CONCURRENCY (8 untested)"),
            ("Provider errors", "Retries, breaker, code fallback", "Plan, checks and voice confirms are code", "Option: second provider via LLM_MODELS"),
            ("More API servers", "Threads, memory, plan, slots, cache all in Postgres", "Any process can serve any turn", "Move scene files before multi-node"),
            ("Background work", "One in-process job thread", "Students never wait on jobs", "4–8 consumers with leases (L.8)"),
            ("Long chats", "50K ceiling, fold every 10K", "Cost per call stops growing", "Option: lower CHAT_RECENT_TOKENS"),
            ("Search growth", "≤ 10 skills in scope; ≤ 40 memory rows; halfvec", "Cost follows scope, not corpus", "Option: HNSW when p95 shows it"),
            ("No-model work", "Guard, voice grammar, plan engine", "Re-plan p50 343 ms with no model", "More fixed routes"),
            ("Spend", "500 calls, 5,000 embeds a day", "A runaway loop can't burn the budget", "Switch on the per-student cap")]
    for i, r in enumerate(rows):
        y = 200 + i * 46
        S.rect(60, y, 1806, 40, MINT if i % 2 == 0 else "#FFFFFF", RULE, rx=8, sw=0.8)
        for j, (x, _, w) in enumerate(cols):
            S.text(x + (16 if j == 0 else 0), y + 26, r[j], 15, 700 if j == 0 else 400, INK if j < 3 else MUTED)
    S.card(60, 590, 600, "Capacity arithmetic", "1,000 students × 20 turns × 3.0 calls ≈ 60,000 calls a day → 5.6 calls/s in a 3-hour peak → at ~2 s a call (assumed) ≈ 11 in flight. So 8 slots cover ≈ 700 active students. 10,000 students ≈ 110 in flight: grow slots and the provider tier; the database and API shape stay.", ORANGE, 250, "gauge", tsize=19, bsize=15.5)
    S.card(690, 590, 560, "Cost", "Measured $0.0052 a turn, every call included, cache off. 20 turns a day ≈ $0.10 per student-day ≈ $104 a day per 1,000 active students. Embeddings ≈ $0.000013 per message.", LIME, 250, "t:$", tsize=19, bsize=15.5)
    S.rect(1280, 590, 586, 250, "#FFFFFF", INK, rx=12)
    S.text(1300, 622, "Six caches", 19, 600)
    caches = [("Provider prefix", "~2,700 stable tokens"), ("Door answer cache", "per student, Postgres"), ("Query embedding LRU", "10,000, in process"),
              ("Seeded vectors", "25,455 + 2,301 at start"), ("Lesson scenes", "next 2 cards pre-built"), ("Speech clips", "64 MB, reflex primed")]
    for i, (a, b) in enumerate(caches):
        yy = 652 + i * 31
        S.text(1300, yy, a, 15, 600); S.text(1846, yy, b, 14, 400, MUTED, "end")
    strip(S, "SERVER SHAPE", [("1", "FastAPI app (8001) + Next.js (3000)"), ("1", "Postgres 16 + pgvector; no Redis, no queue (E9)"),
          ("8 cores / 32 GB", "CPU target; speech-in runs in the browser"), ("4.87 GB", "images, of the 5 GB cap")], y=870, h=118)
    S.footnote("Source: modeldoor/slots.py, breaker.py · config.py · evals/tool_rounds · DECISIONS E9, L.8 · docker-compose.yml.")
