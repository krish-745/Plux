# Backend architecture

**Version 1.1, 3 Dec 2026 (tech lead).** What the backend is at submission. Version 1.0 (1 Dec) is replaced part by part:
each part freezes when its own gate is green, not on a date (D022, §14). Decisions behind each line are in
[DECISIONS.md](DECISIONS.md) (ids in brackets, e.g. [N2]); the build is [PLAN.md](PLAN.md). Request and tool shapes
stay in PRD v2 `04h-contracts.md`, which wins on any shape. A change goes through DECISIONS §6 first. *As built* means
read from the code on 3 Dec; *decided* means a §6 row exists; *open* names an owner.

## 1. The rule

**The model proposes, code checks, the student decides** [E1]. The model understands free text, holds the conversation,
words explanations and proposes. Code owns every number, rule, plan, grade, answer key, proof state and write. A model
output becomes real only after a code check, and a plan change only after the student accepts it.

| Model does | Code does |
| --- | --- |
| Read what the student means, ask a clarifying question, choose tools, word replies and change cards, shape memories, play characters | Guard, lane choice, fixed routes, tool execution and its checks, plan building (CP-SAT), mastery and proof, grading, applying changes, every validator, the ledger |

## 2. What runs

`docker compose up` from the repo root (one command, linux/amd64 and arm64, CPU only, images under 5 GB [E13]).

| Service | What | Port (host) |
| --- | --- | --- |
| `db` | Postgres 16 + pgvector, database `funda` | 127.0.0.1:5433 |
| `api` | FastAPI on Python 3.12 (Uvicorn), one process, one in-process job worker [F9] | 127.0.0.1:8001 |
| `web` | Next.js student app and admin pages | 3000 |
| `adminer` | Database viewer (PS data control) | 127.0.0.1:8080 |
| `voice` | Speech models in the image: back in scope [Voice-1]; which models ship and their share of the 5 GB are open (tech lead, sums in T157). Profile `indus`, off until then | — |

Outbound network: the model provider only (LLM_API_BASE host), through LiteLLM. Models never download at runtime
(`HF_HUB_OFFLINE=1`); Langfuse is off without keys [E12]. The egress test enforces it.

## 3. Data

One database, three schemas [E9]. Every table is created by code at start (`db.migrate()`), seeded from plain files,
and visible in Adminer.

| Schema | Tables | Owner module | Seed | Reset |
| --- | --- | --- | --- | --- |
| `public` graph | `kg_*` (nodes, edges, courses, topics, skills, goals, notes, note parts, questions, answers, hints, resources, programme slots, vectors, part vectors) | `kb/migrations`, `kg/load_pg.py` | `seed_data/kg/` JSON (6 graphs), `seed_data/vectors/text-embedding-3-large@768/` | Reloaded; admin course changes cleared [Reset-1] |
| `public` bank | `question_candidates`, `question_seen`, `question_events` | `app/qgen/migrations` | — | Items kept; history cleared (T153) |
| `public` app | `p1_*`: turns, threads, session notes, memory (+ log, tombstones, instructions, vectors), proposals, plan meta, jobs, nudges, degraded, admin edits, course changes, perf, events, sessions, flags, onboarding, spoken | module `SCHEMA` strings, `db.P1_SCHEMA` | `evals/students/memory_seed.json` | Truncated (`db.P1_TABLES`, `p1_course_changes` included), memory seed reloaded [Reset-1] |
| `engine` | `students`, `evidence_log`, `student_skill_state`, `plan_versions`, `admin_log` | `engine.py` (via `pgshim.py`) | 63 seed students (`evals/students/`) | Rebuilt from seed |
| `llm` | `llm_calls`, `llm_fallbacks`, `llm_cache`, `llm_token_ratio` | `modeldoor/store.py` | — | Truncated |
| engine2 (shadow) | `p2_*` per `04h` §5 | tech-2's `engine2/` | — | Truncated |
| Plux | `retrieval_events`, `modality_sessions`, `roleplay_briefs` (phase L) per `04h` §5 | tech-1, tech-3 | — | Truncated |

Rules:
- **One students table** [F6]: `engine.students`. Profiles are read through `World.profile()`, never copied.
- **Facts are read fresh** from these tables on every model call [E4]; nothing the student said is trusted as a fact
  until code has checked it against the record.
- **Personal details** never reach the provider: `modeldoor/redact.py` strips contacts, roll numbers and names from
  every message; the memory gate refuses grades, health, family, money, religion, other people and identifiers.

## 4. The turn: Plux v2 [N2, E2]

### 4.1 One agent for every typed message (G-1, G-2; DECISIONS §6 Turn-1)

A tap or button is a code route and never reaches the model. Every typed message goes through the same steps, in this
order. Picture: `diagrams/02-message-flow.svg` (drawn for the five-path design; the steps below replace it).

1. **Guard** (code, milliseconds): cut to 1,500 characters; attack rules give a fixed refusal; off-topic rules a fixed
   reply; abuse, disclosure and distress get fixed lines (PLX-01, PLX-02, PLX-06); suspect words cost one small
   classifier call; pasted text or a wrapped attack makes the turn *untrusted* (it can talk, it can't write).
   `plux/guard.py`.
2. **Lane** (code, never the model): `plux/lanes.choose` picks one of six lanes (§4.1a).
3. **Context** (§4.4), then the **loop**: the model calls tools or answers. One *round* is one model call. The loop
   stops the moment the model answers in text, and never runs more than **4 model calls and 5 tool calls** a turn
   (3 tool rounds, then the reply; Loop-2, measured on 88 real turns: none used more than 4, mean 0.95). No new round
   starts after 7 s. `plux/calls.py`: `MAX_ROUNDS`, `ROUND_START_CUTOFF_S`.
4. **Validators** on every sentence (§4.5), then the **ledger** commit and after-reply jobs (§9).

There is no word-rule routing in front of the model and no routing model call (G-2). The agent talks with the student
until the goal, or the action the message needs, is clear; then it acts. Code owns every plan, number, rule and write
(E1): the model proposes through tools, and the ledger commits a turn's writes together or not at all.

#### 4.1a The six lanes (`plux/lanes.py`, as built)

| Lane | Chosen when | Tools offered | What it can write | Input cap | Status |
| --- | --- | --- | --- | --- | --- |
| `main` | Any typed message not matched below | All 12 | Through tools, staged in the ledger | 50K | Core |
| `side` | `/btw`, the aside button, or a practice question on screen | `search_notes`, `recall`, `remember` | Memory only (rows saved `proposed`); never the plan, profile or a check | 5K | Core (Side-1) |
| `offrecord` | The student turns off the record | As `main`, but `remember` is always refused | Nothing is stored (T154) | 50K | Core |
| `system` | A code event (a nudge, a returning student) | None | The event's own record | 50K | Core |
| `talk` | The talk screen, or the student has no goal | `main`'s set without `start_check`; `update_profile` only while there is no goal | As `main` | 50K | Phase L, flag `PLUX_LANES_L` (off) |
| `roleplay` | A mock, viva or role-play session is open (M5, M6, M8) | None | The session transcript only | 6K | Phase L, flag `PLUX_LANES_L` (off) |

**The side lane (Side-1).** A side question is a short doubt about what the student is doing now. It sees the thread but
writes nothing into it: its turns are stored as asides that the main line never reads, and the reply carries a
"Back to ..." resume. It may keep context and add to memory (through `remember`, saved `proposed`, and the same
after-reply "worth remembering" scan). It cannot change a plan. If the message hides a request ("make my plan lighter"),
the reply says it will do that back in the main chat and offers one tap that sends the request as a normal message.
Nothing is changed in the aside.

**Off the record is core** (as built, T154). Nothing is written; no extraction runs; the turn is not kept.

### 4.2 The five use cases (eval tracks, not routes)

The five old paths remain as the agent's use cases and eval tracks. Each has its own cases and the same bar: the right
tools, no invented fact, a fallback when the model is off.

| Track | Example | What runs | Model calls | Ledger |
| --- | --- | --- | --- | --- |
| Tap | Approve a card, submit an answer | A code route: check ids, act, new plan version if needed | 0 | The route's own transaction |
| Fixed question | "What's next?", "Why is this here?" | The agent calls `explain_path` or `show_cards`; code computes the answer | 1 | Turn row |
| Learn | "Explain recursion" | `search_notes` through `ground()` (§6), answer with sources | 1 + embedding | Turn row |
| Change or unclear | "Fewer hours next week", a vague goal | The loop with `propose_change`, `update_profile`, `ask_choice`; `blocked` when impossible | 1-4 | Yes: turn, card, tool calls, memory, jobs together |
| Side or small talk | "btw, what is a stack?" | The side lane | 1 | No (aside thread) |

### 4.2b Time limits (Lat-1)

The PS sets no number. It grades "latency" and "graceful handling of LLM timeouts and rate limits" under Engineering
(PS §7, 10%), so we set our own and prove them. They follow Nielsen's three limits: about 0.1 s feels instant, about
1 s keeps the student's flow of thought, about 10 s is the limit of attention, and past it the student needs a progress
sign and a way to cancel. PRD `04g` §2 and `04c` §1 already held most of these numbers; this keeps them and fills the
gaps. `TURN_DEADLINE_S` and the rest are env settings, so a number can move without code.

| What | Target | Hard limit | At the limit |
| --- | --- | --- | --- |
| Tap (code route) | Acknowledged under 400 ms; code-only routes p50 65 ms | 2 s | Error state with retry |
| First sentence of a chat reply | p50 under 2 s, p95 under 4 s (R-042) | none | A "thinking" line from 1 s, so the wait reads as work |
| Chat turn, main or side | p95 under 8 s | **12 s** (`TURN_DEADLINE_S`); first chunk by 8 s; no new round after 7 s (`ROUND_START_CUTOFF_S`) | A code-led reply ("I'll have that in a moment ..."); counted as degraded |
| Plan change (needs a card) | Same as a chat turn | Same 12 s; past 3 s the screen shows what it is checking and a Cancel | Nothing is saved; the reply says so |
| One model call | Per call type (§8) | Retries stay inside the turn: 2, with backoff, honouring `Retry-After`, only before the first chunk, in one layer (the door) | Code-led reply |
| `ground()` and memory search | `ground()` p50 350 ms, p95 900 ms; memory waits at most 150 ms for the vector | 2.5 s for graph search (`EMBED_TIMEOUT_MS`) | Word-only search for that turn |
| Background job | None student-facing | Retries 30 s, 2 min, 10 min | Failed job shown on the status page |

**Measured 3 Dec** (88 real turns, Terra, effort low, cache off, $0.46, on the Professor path): all turns p50 3.8 s,
p90 5.8 s, max 15.2 s; plan changes p50 3.9 s, p90 6.8 s, max 15.2 s. By model calls in the turn: 0 calls p50 3.1 s,
1 call 3.7 s, 2 calls 4.3 s, 4 calls 11.7 s. One turn in 88 passed 12 s. **Rule:** the tune plan (B-2d.8) re-measures on
Plux; if more than 2% of plan-change turns reach 12 s, `TURN_DEADLINE_S` goes to 20 s for plan changes (env only).
First-sentence time is not measured yet: the trace has no field for it, and B-2d.8 adds `first_sentence_ms` so the
cut-over gate (§4.9, item 5) can read p50 and p95.

### 4.3 The 12 tools [E17, F7]

Strict schemas from `04h` §3, built in `plux/tools.py`. Errors come in one shape `{error, detail}`: `not_found`,
`blocked`, `unsupported`, `gated`, `timeout`, `refused`. Every id is checked against the graph before a tool runs. A write
tool stages its write in the ledger (`plux/ledger.py`); the turn commits them together, or none if it fails. Lanes are
from `plux/lanes.py`.

| Tool | Writes | Lanes | Kept on an untrusted turn | Built on |
| --- | --- | --- | --- | --- |
| `propose_change` | A proposal only; never applies | main, talk, offrecord | No | `proposals.create` (dry run on a copy, `control.decide`) |
| `update_profile` | Profile, checked and read back | main, talk (while no goal), offrecord | No | `onboarding.profile_update`, `tools._limits_check` |
| `forget` | Memory | main, talk, offrecord | No | `forget.py` |
| `remember` | Memory, through the gate; `proposed` on untrusted turns | main, side, talk (never offrecord) | Yes, as `proposed` only | `memory_store.save` |
| `start_check` | Starts a check session | main, offrecord | Yes | `diagnostic.py` |
| `search_notes` | No | main, side, talk, offrecord | Yes | `retrieval_port.passages`, `ground()` |
| `recall` | No | main, side, talk, offrecord | Yes | `memory_store.search`, session notes |
| `show_cards`, `open_lesson` | No | main, talk, offrecord | Yes | `show` tool, `copilot.py` |
| `ask_choice` | No | main, talk, offrecord | Yes | Chips (`ASK_CHIPS`) |
| `start_modality` | A session (mock only until phase L) | main, talk, offrecord | Yes | `mock.py` |
| `explain_path` | No | main, talk, offrecord | Yes | `views`, `reasons.py`, plan log; back path `gated` until G-EDGE [O6] |

E17 says write tools leave untrusted turns. As built, the plan, profile and forget writes leave; `remember` stays but can
only save a `proposed` row (04c §7), and `start_check` stays because it writes no plan or memory (Untrusted-1). An
untrusted side turn has a test. `check_change` and `look_up` stay as functions the tools call, not tools.

### 4.4 Context blocks [E4]

Ceiling 50K tokens of input a call (`CHAT_CONTEXT_TARGET`). The answer's own tokens come from the call type's output cap
(§8), not from this ceiling. Order, stable first so the provider can cache the prefix:

1. Fixed rules and tool rules · 1b. Persona (`persona/plux.md`, at most 600 tokens, versioned and hashed) · 2. Student
brief · 2b. Skill map · 3. Memory index and last session note · 3b. Session goal (code proposes from the next plan step,
the model adjusts, `session_goal.check` refuses one outside the plan) · 4. Summary chunks · 5. This session, word for
word · 6. Recalled past chat, only on "earlier / you said": the top 3 to 5 dated turns, never forgotten or off-record
text · 7. Extra context by question type (Learn adds notes and past misses) · 8. Page, plan, matching memory bodies,
grounding passages, the message.

**Sizes** (from `context.CAPS` and `config`, tokens): rules 1,200 · brief 250 · skill map and card 350 · memory index 600 ·
last notes 200 · summary 2,000 · gap digests 200 · plan 1,100 · page 150 · focus 250 · memory bodies 400 · message 400 ·
recent turns up to 35,000 (`CHAT_RECENT_TOKENS`, never fewer than 4 turns) · passages 2,000 (`CHAT_PASSAGE_TOKENS`) · tool
schemas at most 1,400 · persona 600. These add up to about 46,100, which leaves about 3,900 for blocks 6 and 7. The
maxima never all fill at once, but the ceiling is checked every call. The side lane's cap is 5,000 and role play's 6,000
(`plux/calls.py`). This replaces the old 8,000-token envelope (`04c` §5).

**Shrink order** (`context.py`, levels 1 to 7, applied until it fits): 1 passages shrink to a floor of 600 · 2 session
notes go · 3 memory bodies, recalled chat and extra context go · 4 recent turns shrink to the floor, then two turns are
cut short, gap digests go · 5 the lowest-scored memory index lines go · 6 summary shrinks to 250 · 7 last resort.
**Never cut:** rules, brief, skill map and card, plan, page, message.

**Summary as chunks (Sum-1, decided 3 Dec).** Each fold of about 10K tokens becomes one chunk, not one rolling text. A chunk
holds the checked form (the 04i headings plus "Promised" and "Confused by"; exact dates and promises kept), the ids of the
first and last turn it came from, and its date. Block 4 carries the newest chunks up to its cap. Older chunks are found
only through block 6 on a refer-back. Forget on any source turn invalidates its chunk, which is rebuilt from the turns that
remain or dropped. The code-only fallback summary passes the same form check (headings, dates, no blocked terms, true
source spans), not only the blocked-word scrub it has today. Today one rolling summary is built; the chunk store is B-2d.9.

### 4.5 Validators: one module [E3]

Every model output is checked before it counts. One result shape `{ok, rule, detail}`; every result is counted in
`degraded` and shown in the lab. As built the checks live in several files; B-2a.6 puts them behind one entry point,
`plux/validate.check(kind, output, facts)`.

| Output | Checks | Today |
| --- | --- | --- |
| Reply sentence | Leak (prompt, keys); numbers and codes not in the facts; prerequisite claims; "change is done" claims | `professor._bad`, `stream.py`, `plux/claims.py` |
| Tool arguments | Schema, ids exist, lane permission | `plux/tools.py`, `tools.run` |
| Memory candidate | The gate (`memory.check`, tombstones, trust, duplicates, caps) | `memory_store.save` |
| Summary chunk | Headings, dates and promises kept, size, true source spans | `context.py` |
| Session goal | Points to a real skill in the plan | `session_goal.py` |
| Question draft | Key computed or verified by code | `app/qgen` |

**The claim check (O7; Claim-1).** Exact word matching in code, no model and no embedding: skill names found as whole
words, a prerequisite connector between two of them, and the graph must hold that `requires` edge in that direction.
It runs at about 0.3 ms a sentence. Measured on 580 sentences built from real edges (held-out half): the 04c connectors
caught 45% of false claims, stemming alone 50%, stemming plus more connector words 73% at 1% wrong blocks (whole set 77%
and 1.8%). Meaning match (`text-embedding-3-large`) could not tell direction and costs 0.8 s a call, so it is not the
hard block. **One module:** `prototype/api/claims.py` (the A3 variant, off unless `CLAIM_CHECK=1`). `plux/claims.py`
keeps the numbers check and calls the shared module for prerequisites (B-2a.11, tech-3), so the two never disagree. Known
holes: paraphrases outside the connector list and loose names (loose-name recall 18%). The bar is 95 of 100 planted
claims caught and at most 2% wrongly blocked; the build must report both numbers on real model text, not templates.
Course, count and proof claims are covered by the numbers check only.

### 4.6 Fallbacks

No error text ever reaches the student. With no model, a failing model or a busy slot, every call type has a code path
(T156 tests each with the model off): template replies, rule-led answers, word-only search, the code-only summary,
rule-only memory saves. Every fallback is counted (`degraded.py`, `llm_fallbacks`) by kind (model or embedding) and shown
on `/api/admin/status`.

### 4.7 Streaming

Server-sent events, one validated sentence at a time (`stream.py`). A sentence that fails validation is replaced, never
shown.

### 4.8 Endpoints

| Route | What |
| --- | --- |
| `POST /api/plux/turn` | The turn, as an event stream (contract file §3.1) |
| `POST /api/professor/turn`, `/turn/stream` | Kept for the web app; forward to Plux after the cut-over, same request and reply |
| Threads, memory, proposals, plan log, nudges | As 6.4 today (`/api/students/{sid}/...`) |

### 4.9 Cut-over gate (Professor to Plux)

Plux replaces the Professor when all of these pass on the base, in fake mode unless noted:
1. `python -m evals.journey` all three goals; `python -m evals.behaviour` code tier all pass; `python -m evals.routing` at
   least the Professor's score.
2. The Adobe eight-case suite passes its five invariants.
3. `pytest prototype/api/tests` green with database tests run, not skipped; `python -m evals.memory` gates pass.
4. The claim bar (§4.5); the five use-case tracks (§4.2) pass through the one agent; tool choice at least 34 of 36 plus 12
   of 12 no-tool (`06` §6.9).
5. Latency (§4.2b): first-sentence p50 under 2 s and p95 under 4 s, and chat-turn p95 under 8 s, measured once on the real
   model inside the tune plan budget [N4].

**Route forwarding:** `/api/professor/turn` and `/turn/stream` call the Plux turn with the same body and event shapes, so
the web app works unchanged. **If the gate is not green by 4 Dec 12:00** the tech lead signs a §6 row. The written
default (PLAN §5) is to ship the Professor and keep Plux behind its route; that choice is the tech lead's on the day.
Phase L lanes build against the pinned Plux interface behind flags and do not wait for the cut-over. **Phase L merge
gate:** an item merges after the core gate is green, flag off by default, with its own done-when and the tech lead's yes.

## 5. Memory [E6, N10]

| Part | How |
| --- | --- |
| Store | `p1_memory` typed rows (about, learning, goals, pointers), one gate for every write (`memory_store.save`), history kept (superseded rows). Caps are the store's (60 / 150 / 600, `memory_store.py`); `04h` §5 follows them (Mem-1) |
| Writes | Explicit ("remember that ..."); on the turn (rules, then a "worth remembering" call in a job after the reply, `scan_turn`); at fold and close (summary candidates). Up to 5 per turn. The side lane writes `proposed` rows the same way |
| Crash safety | The scan is queued in the turn's own transaction; jobs live in Postgres and go back to pending at start |
| Read | The index (up to 40 lines) every turn; up to 3 bodies: a dated goal within a week, one by question type, then by rank |
| Rank | Meaning plus stemmed word match (`MEMORY_RETRIEVAL=hybrid`, on since 2 Dec): each ranks, RRF merges. Meaning match needs cosine at least `MEMORY_SIM_FLOOR` 0.35. Memory waits at most `MEMORY_WAIT_MS` (150 ms) for the turn's vector, else word match that turn. Duplicate nomination at cosine at least `MEMORY_DUP_COS` 0.65, always confirmed by words or asked as "Replace?". Values are for `text-embedding-3-large@768` |
| Student control | You page: see, edit, pin, confirm, reject, forget, forget all, pause, export |

**Corrections (Corr-1).** A student who states a new value for a numbered fact ("actually semester 5", record says 3) leaves it
as a `proposed` row; the card keeps the old value until it is confirmed (I-602). Whether Plux asks "update it?" or checks
the claim against one record is the product lead's call (open question 6 in their list). Until it is answered, the built
behaviour stands: the old value is used.

**Forget (T154, built).** One transaction clears every copy before Plux says done: rows, turn text, old log snapshots,
sibling rows, notes, vectors, summary chunks, cards, the arc and traces; delayed jobs are fenced so nothing returns. The
check is zero canary hits across every store and an isolation test between two students.

**Horizons (T155, phase L).** In-turn, session, 14-day and long-running memory, dated follow-ups the student agreed to
and the weekly arc get built after the core gate, behind a flag (spec `03f`). Sensitive categories stay refused until
then. The no-creep and forget evals they need are already built.

**Evals.** `evals.memory` runs in both modes (`fts`, `hybrid`); the switch-on rule passed on 2 Dec (reworded plus Hinglish
recall 0.975 against 0.51; same-words 1.00; noise unchanged). A fully-Hindi probe set (10 romanised, 2 Devanagari, no
English content word) is built and report-only: it does not gate the cut-over (Hindi-1).

## 6. Retrieval [E16]

One entry for the agent: `ground(graphs, text, frontier=None, k=5, turn_id=None)` → `Grounding(nodes, skills,
passages, fallback, ms)` (tech-1, `kb/src/kb/ground`). Graphs are the student's visible graphs only.

1. Resolve the words to graph nodes (`find_nodes`: word and vector lists fused by RRF, k = 30, pool 50; the frontier
   as a third list).
2. Walk edges to the material (notes, note parts, resources); rank inside that set.
3. Floors from `prototype/api/retrieval_floors.json` (measured at 768: note 0.43, link 0.49) cut weak passages.
4. Fallbacks: `no_node`, `low_rank`, `no_vector` (word match only). Each is logged in `retrieval_events` (query hash,
   graphs, reason, ms; never the text) and counted in `degraded`.
5. The turn's message vector is embedded once and shared by memory and graph search (same model key) [F3].

`retrieval_port.py` becomes a thin wrapper over `ground()` so the reading panel, side answers and `search_notes` share it.

## 7. Engine, plans and changes [N5]

| Part | How |
| --- | --- |
| Engine | `experiments/prototype_1_3`, behind `engine.py` (`World`): one Buddy, one store (schema `engine`), one clock per student |
| Planner | OR-Tools CP-SAT with the institute's rules; semester and week plans; minimal conflict sets for impossible requests |
| Mastery and proof | Knowledge tracing and a proof rule (below); "completed" and "demonstrated" kept apart |
| Impossible requests | A `blocked` reply with the rule and the best valid option (04h §2): hours, credit limit, course drops, goals. Nothing changes |
| engine2 | Shadow only, off by default (`ENGINE2_SHADOW=0`), admin lab only [F5] |
| Adobe's eight cases | One suite and admin presets; each case keeps the five invariants (valid plan; changes only where it should; the card names the edit; same snapshot and edit give the same plan; no model computes the plan) |

**One plan-change contract (E1).** Every entry point does the same five steps: a student tap (`_ui_change`, Merge-5),
a proposal approval (`proposals.approve`), an admin edit (`/api/admin/edit/*`), new evidence, a course change (E15).
**Preview** on a copy (`World.preview`), **independent verify** (the five invariants, in code), **save** as a new plan
version, **audit** (who, why, before and after) and **readback** (the reply carries the saved version and the change
card; the next request reads it, PRD `10b` P8). "Only through proposals" is no longer true; this is the rule that
replaces it. T130 proves it with the eight cases.

**Typed results (E2).** A plan request returns one of: feasible; infeasible (the rule and the nearest valid option);
unknown (a timeout or missing data, shown as "not published" or "unknown", never as a failure). Known defects the
build fixes: a solver timeout is read as infeasible (T131), an unknown CGPA is stored as 0.0 and still cut by `min_cgpa`
(T132), and a request past the last term saves an empty plan (T131).

**Proof (E3).** Proof-3 (DECISIONS §6, 3 Dec) is the decided rule: right on 2 different questions, a latest answer that is
not a miss, and the low end of the score's 90% band at least 0.75; `d017` stays one switch away and returns if any eval
shows false Proven above 1%. On the base today the live preset is still `d017`: `wbs/5.25-proof3-live` is not merged, and
`wbs/5.34-proof3-eligible-evidence` restored `d017` as the default on 3 Dec without a recorded reason. Which is live is
the tech lead's to confirm before the engine numbers are quoted. Levels follow `04e` §5-6; the Advanced-level conflict (O4)
is parked and does not change the architecture.

**A grade is a prior, not proof (Grade-1).** A course grade of 0.7 or more no longer counts a skill as mastered. It becomes
a starting guess: the plan can skip easy ground and run a quick check, and the skill is never Proven until the student
answers (T133, B-2c.4, matching G-6).

**Route inventory (E4).** About 100 routes under `/api/students/{sid}/` are the student's own screens, practice, plan,
memory and engine (levels, progress, coverage, levers, mocks, outside checks, livesim, engine2); the engine routes are
tech-2's and replace the arithmetic that `/mvp`'s `adminLab.ts` does in TypeScript (T134: feasibility, goal switch,
readiness, coverage, fast-K, levers all move to the engine). `/api/admin/*` and `/lab*` are admin or eval only. `/api/plux`,
`/api/professor`, `/api/threads`, `/api/speech`, `/api/topics`, `/api/goals`, `/api/models`, `/api/health` and `/api/sim`
are the shared surface. The frontend calls only routes in this table and the contract file.

## 8. The model door [E7, E10]

Every model and embedding call goes through `modeldoor/door.py` to LiteLLM (PS §5). Nothing else imports `litellm`.

| Concern | How |
| --- | --- |
| Config | `LLM_MODEL`, `LLM_API_KEY`, `LLM_API_BASE`, `EMBEDDING_MODEL`, `EMBEDDING_DIMENSIONS` from env; no model name in code |
| Default model | `openrouter/openai/gpt-5.6-terra` for every call type [E10, F1]. It changes only by a §6 row after tech-pm's cost analysis. The student's picker (Luna, Terra, Sol) lists only models the start-up probe passed |
| Start-up probe | Text, structured output and a tool call; a capability the model fails is turned off (tool loop off if no tools) |
| Call registry | 19 call types in `modeldoor/registry.py`; the door refuses any other name. See the table below |
| Limits | Retries (2, backoff, `Retry-After`), concurrency slots in Postgres (`LLM_CONCURRENCY`), daily cap of 500 calls [F2]; the 300K tokens per student in `04g` §3 is **not built** (F2) |
| Privacy | `redact.py` on every message; `OPENROUTER_DATA_COLLECTION=deny` |
| Records | `llm.llm_calls` (tokens, cost, latency, effort), fallbacks, degraded counts; shown in `/lab` and `/api/admin/status` |
| Fake mode | `LLM_FAKE=1`: no network, deterministic text; all tests and evals run in it by default |

| Call types | Cached | Retry may wait | Fallback |
| --- | --- | --- | --- |
| `turn`, `side_question` (the student's reply; never cached; the student's effort pick applies) | No | Inside the 12 s turn | Code-led reply |
| `reply`, `explain`, `hint`, `route`, `guard`, `rerank`, `onboard_fill` | Yes, per student | 12 s (`CHAT_S`) | Template, rule route, or word-only |
| `memory_extract`, `chat_summarize`, `admin_digest`, `course_draft` | Yes | 60 s (`BACKGROUND_S`) | Skip and count; the job retries |
| `preflight` (start-up probe) | No | 20 s (`PROBE_S`) | The capability is turned off |
| `embed_query`, `embed_rows`, `embed_backfill`, `kb_query`, `kb_rows` | No | 60 s | Word-only search |

Effort and token caps per call type come from the tune plan (B-2d.3, $5 or less, N4); until it runs they are the registry
defaults. `roleplay` has no registry row yet, so role play runs as `turn` with its own prompt version; the row is B-2d.10.

## 9. Background jobs

`p1_jobs` in Postgres: enqueue in the same transaction as the cause, claim with `SKIP LOCKED`, retry 30 s / 2 min /
10 min, running jobs back to pending at start. Kinds: `compact`, thread close and session note, `memory_scan`,
`memory_tidy`, `embed_rows`, `embed_backfill`, `kg_reembed`, `idle_sweep`. Failed jobs show on the status page.

## 10. Data control and admin (PS)

| Need | Where |
| --- | --- |
| View any table | Adminer (127.0.0.1:8080) |
| Edit profiles, scores, courses, questions; re-process at once | `/api/admin/edit/*` (audited, re-plans); course changes `/api/admin/course-changes/*` (preview, apply, revert, re-embed) [E15]. The next request reads the edit (T186) |
| Try things safely | Time machine and twins (copies), `/lab` (per-turn trace), `/lab/plan` (plan by semester, version diffs, Adobe cases) |
| Restore | `POST /api/admin/reset` returns the whole system to the seed: admin edits, course changes, user history, plans, chats and memory are cleared and every seeded row reloaded [Reset-1]. A replay of course changes, if the lab wants one, is its own action |
| Health | `/api/admin/status`: model probe, degraded counts, failed jobs |

## 11. Safety

Guard before any model call; untrusted turns (injection signs, pasted text over 400 characters) can talk but their plan,
profile and forget writes are removed (§4.3); course, note and admin text enter the prompt as marked data, never
instructions; Forget is one transaction across memory, vectors, summaries and logs; the claim check and the done-claim
check stop invented facts and false "done". The memory gate refuses health, sleep and eating facts, grades, family, money,
religion, other people and identifiers (T200). Admin routes have no login: fine for a local judged demo and said in the
README, which is why the API binds to `127.0.0.1` (§16). Postgres and Adminer bind to localhost too.

## 12. Evals that guard the build

| Eval | Command | Bar |
| --- | --- | --- |
| Unit and integration | `pytest prototype/api/tests` | Green, database tests run |
| Journey | `python -m evals.journey` | 3 goals pass |
| Behaviour | `python -m evals.behaviour` | Code tier all pass |
| Routing | `python -m evals.routing` | Not below today |
| Memory | `python -m evals.memory`; `python -m evals.memory_switch` | Gates pass; switch-on rule; Hindi set reported |
| Retrieval | `python -m evals.retrieval_port` | Floors hold (72/86 hits@3 today) |
| Adobe cases | The eight-case suite | 8 cases, 5 invariants |
| Plux | `python -m evals.plux` | Validator, lane and tool-choice bars |
| Claim check | `python -m evals.claims --check` | Recall 0.70 and wrong-block 0.03 today; goal 0.95 and 0.02 |
| Tool rounds | `evals/tool_rounds/` | Max 4 model calls, no repeats |
| Egress | `test_egress.py` | 0 outside hosts, for every call type |

**One registry (W2, T143).** One command prints every mechanism and its result and fails closed: a lever that reports
`NOT_IMPLEMENTED` is a failure, never a PASS. A sealed held-out runner gives out only aggregates. Code checks and
calibrated judges are kept apart; a judge needs agreement (kappa) of at least 0.6 on about 50 labelled replies per type.

## 13. Code layout and owners

| Path | What | Owner (stream) |
| --- | --- | --- |
| `prototype/api/plux/`, `persona/` | The Plux turn: `agent`, `lanes`, `tools`, `ledger`, `guard`, `claims`, `prompt`, `calls`, `router` | tech-3 builds, tech lead owns (6) |
| `prototype/api/` (rest) | Model door, memory, context, threads, proposals, engine bridge, admin, course changes, `claims.py`, `session_goal.py` | Tech lead (6) |
| `kb/src/kb/` (`ground`, retrieval), `kg/`, `seed_data/` | Graph, retrieval, bank | tech-1 (4) |
| `experiments/prototype_1_3/`, `prototype/api/engine2/`, `app/planner/` | Engine, planner, levers, shadow | Product lead's build lanes; tech-2 reviews (5) |
| `evals/`, Docker, CI, contracts file | Evals, integration, clean clone | tech-pm (2, 7) |
| `prototype/web/` | Student app and admin pages | Frontend owner (`ops/streams.yaml`); calls only the routes in §4.8, §7 and the contract file |

## 14. Gates by part (D022)

Each part freezes when its own gate is green, with an owner, a command and a pass rule. The submission gate (PLAN §3.3)
passes by 6 Dec. A frozen part changes only through a §6 row.

| Part | Owner | Command | Pass rule | State, 3 Dec |
| --- | --- | --- | --- | --- |
| Architecture | Tech lead | This file, PLAN and DECISIONS, read against the T161 feature feed | Every PRD v2 feature has a home in §15 or §4 | v1.1 written 3 Dec |
| Backend | Tech lead | `pytest prototype/api/tests`, the evals in §12, then the cut-over gate (§4.9) | Green with database tests run; cut-over signed | Merge-gate receipt in; T153 reset built, not merged; cut-over open |
| Data | Tech-1 builds the manifest; the tech lead signs the image | The release manifest and its seed-parity check (§16) | One version name binds graph, bank, vectors and seed; parity passes | Open: parity failed at 27,188 against 28,917 on 2 Dec |
| Evals | Tech-pm | `python -m evals` (one registry and bundle) | Fails closed; held-out aggregates only | Registry (T143) open |
| Frontend | Product lead | Vitest and the route feed | Wires frozen (T160); every screen on routes (T162) | `/mvp` made no API calls at the last check |
| Submission | Tech lead, tech-pm | PLAN §3.3 and `scripts/anonymity-check.sh` | Clean clone under 5 GB, both architectures, key rotated, README matches `.env.example`, anonymity passes | Open; the old experiment logs and old `Co-Authored-By` history (O5) fail the check |

The Plux cut-over (§4.9) is a sub-gate of Backend.

## 15. Phase L: one seam for each item (D022)

Every item builds on its own branch behind its own flag, **off by default**. It never changes a core path without the
path owner's yes, uses the same validators and ledger, and never touches plan, proof or sealed evals directly. It merges
after the core gate is green, with the tech lead's yes. Flags: `PLUX_LANES_L` (talk and role play, as built), then
`L_BOARD`, `L_TODOS`, `L_STUDIO`, `L_MILESTONES`, `L_UPLOADS`, `L_VOICE`, `L_WORKERS`, `L_FOLLOWUPS`. The product lead orders
the items.

| Item | Seam | Write scope | Gate |
| --- | --- | --- | --- |
| L.1 Board (W4) | A typed command source; answers computed on the server; lints, repair, a stock fallback, replay | Lesson rows only; the browser renders and never decides an answer or writes evidence | `04b` A.7 evals |
| L.2 To-dos (W5) | Triggers, seed tables with validity fields, a route; states proposed, accepted, skipped, returned. Grows from `nudges.py` | Own rows; they stay proposed and never invent an entity | `04b` B.6 evals |
| L.3 Talk and role play (W6) | Built, behind `PLUX_LANES_L` (§4.1a); local voice under Voice-1; role play on a `roleplay` registry row (B-2d.10) | Role play gets no tools and writes the transcript only | Talk sets a goal through `update_profile`; role play ends on End, 12 turns or 15 minutes |
| L.4 Studio (W7) | The Arena seam; workspace, artifact and report-card storage; a link to the Notebook; the E8 code recipe for open work | Open work marks only through the recipe; an open rubric cannot give Proven until its kappa gate passes; only the engine applies evidence | Same answer, same score; weights tuned on 20 to 30 team-marked answers |
| L.5 Milestones (W8) | Storage, trigger, query, edits and replay; they fit the semester plan, the week plan and the exam calendar as constraints | Never touches proof | A milestone moves the plan; an unreachable one is named |
| L.6 Voice | Back in scope [Voice-1]; which models ship and the image budget are open (tech lead) | None until the model is chosen | Voice-on egress test: 0 outside hosts |
| L.7 Uploads (W9) | Route, metadata, ingestion and checks, ownership, retention, indexing; `kb/migrations/015_uploads.sql` exists | The student's own notes; the reset clears them (T153); no paper or student data leaves | Source checks pass before anything is indexed |
| L.8 Workers (W10) | More consumers of `p1_jobs` (not agents): a cap, a lease (`SKIP LOCKED` as today), the same retries | The same validators and ledger | A load test before and after shows a queue first |
| Follow-ups and the weekly arc (T155) | Memory horizons on the store (§5), consented and dated | Memory rows only | The no-creep and forget evals stay 0 |

## 16. Release, runtime and size (W3, E5)

**One release identity (Rel-1).** One version name binds the graph export, the bank manifest, the vector model and size
and coverage, the seed and its loader. Tech-1 produces the manifest (T103); the tech lead builds and signs the final
Docker image and pins the bank version at image time (the base carries v37 plus the machine-checked questions of Merge-8,
and newer bank versions are on data lanes). The loader refuses a vector model or size that does not match, and a bank row
without `machine-checked` trust or better does not ship.

| Setting | Value |
| --- | --- |
| Ports | `db` 127.0.0.1:5433, `adminer` 127.0.0.1:8080, **`api` 127.0.0.1:8001** (Bind-1, was open to every interface), `web` 3000 |
| Images | linux/amd64 and arm64; total image size under 5 GB; the database volume does not count [E13, D003]; seed data and volumes are extra (soft limit about 2 GB). Sums, with voice, are T157's |
| Egress | One host, the model provider, through LiteLLM; the egress test covers every call type (embeddings, course-change draft, tracing) and, with the voice profile on, still shows 0 outside hosts |
| Setup | `docker compose up` from the repo root on a clean clone; the README matches `.env.example`; the four PS variables override every default |

**Frontend as a window (W1).** The web app holds no academic logic. Types are generated from `04h`; T161's feed lists every
PRD v2 feature with its route and status (built, shadow, later, not built) and is generated from the routes in code so it
cannot drift. Screens map to route families: Today, Plan and You to `/api/students/{sid}/...`; the dock to `/api/plux/turn`;
the Board to the lesson routes (L.1); the admin and eval lab to `/api/admin/*` and `/lab*`; Studio and the Arena to L.4.
Every action has a query and a replay route through the backend, with the owner named in the feed.
