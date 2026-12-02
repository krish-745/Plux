# Backend architecture

**Frozen v1.0, 1 Dec 2026 (tech lead).** What the backend is at submission. Decisions behind each line are in
[DECISIONS.md](DECISIONS.md) (ids in brackets, e.g. [N2]); the build is [PLAN.md](PLAN.md). Request and tool shapes stay
in PRD v2 `04h-contracts.md`, which wins on any shape. A change goes through DECISIONS §6 first.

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
| `api` | FastAPI on Python 3.12 (Uvicorn), one process, one in-process job worker [F9] | 8001 |
| `web` | Next.js student app and admin pages | 3000 |
| `adminer` | Database viewer (PS data control) | 127.0.0.1:8080 |
| `voice` | Off: profile `indus` only, not built by default [E14] | — |

Outbound network: the model provider only (LLM_API_BASE host), through LiteLLM. Models never download at runtime
(`HF_HUB_OFFLINE=1`); Langfuse is off without keys [E12]. The egress test enforces it.

## 3. Data

One database, three schemas [E9]. Every table is created by code at start (`db.migrate()`), seeded from plain files,
and visible in Adminer.

| Schema | Tables | Owner module | Seed | Reset |
| --- | --- | --- | --- | --- |
| `public` graph | `kg_*` (nodes, edges, courses, topics, skills, goals, notes, note parts, questions, answers, hints, resources, programme slots, vectors, part vectors) | `kb/migrations`, `kg/load_pg.py` | `seed_data/kg/` JSON (6 graphs), `seed_data/vectors/text-embedding-3-large@768/` | Reloaded; course changes replayed |
| `public` bank | `question_candidates`, `question_seen`, `question_events` | `app/qgen/migrations` | — | Kept |
| `public` app | `p1_*`: turns, threads, session notes, memory (+ log, tombstones, instructions, vectors), proposals, plan meta, jobs, nudges, degraded, admin edits, course changes, perf, events, sessions, flags, onboarding, spoken | module `SCHEMA` strings, `db.P1_SCHEMA` | `evals/students/memory_seed.json` | Truncated (`db.P1_TABLES`), memory seed reloaded; `p1_course_changes` kept [F10] |
| `engine` | `students`, `evidence_log`, `student_skill_state`, `plan_versions`, `admin_log` | `engine.py` (via `pgshim.py`) | 63 seed students (`evals/students/`) | Rebuilt from seed |
| `llm` | `llm_calls`, `llm_fallbacks`, `llm_cache`, `llm_token_ratio` | `modeldoor/store.py` | — | Truncated |
| engine2 (shadow) | `p2_*` per `04h` §5 | tech-2's `engine2/` | — | Truncated |
| Plux (new) | `retrieval_events`, `modality_sessions`, `roleplay_briefs` (later) per `04h` §5 | tech-1, tech-3 | — | Truncated |

Rules:
- **One students table** [F6]: `engine.students`. Profiles are read through `World.profile()`, never copied.
- **Facts are read fresh** from these tables on every model call [E4]; nothing the student said is trusted as a fact
  until code has checked it against the record.
- **Personal details** never reach the provider: `modeldoor/redact.py` strips contacts, roll numbers and names from
  every message; the memory gate refuses grades, health, family, money, religion, other people and identifiers.
- **Review status is carried for questions only (T103, open for the tech lead's review).** Every question has a
  `trust` column (`kb/migrations/019_bank_trust.sql`: proposed, machine-checked, person-checked, calibrated), and
  engine2's picker drops anything outside `TRUSTED` (`prototype/api/engine2/picker.py:11,42`). So an unreviewed
  *question* cannot reach a student. Notes and goals are different. Their source JSON carries `review.status`
  (proposed or approved: `kg/*/goals.json` and `kg/*/*/notes/*.json`), but `kg_notes` and `kg_goals` have no status
  column and `prototype/api/pg_graph.py:13` leaves it out, so the planner cannot tell an unapproved note or goal from
  an approved one (R-023). `q.trust` does not cover them. Why it is left open today: in the source JSON 6,395 notes
  and 5 of 6 goals are `proposed` (1 goal is `approved`), so gating on status now would hide almost all of them until a
  person reviews them. To close it: add `review_status text NOT NULL DEFAULT 'proposed'` to `kg_notes` and `kg_goals`
  (one migration), have `kg/load_pg.py` write `review.status`, have `pg_graph.py` pass it through as `status`, and
  decide which statuses the planner may use (a setting, as `TRUSTED` is for questions). Counts are from the source
  JSON on this branch, not from the database.

## 4. The turn: Plux v2 [N2, E2]

### 4.1 Two steps for every message, then one path (changed 1 Dec night, DECISIONS §6)

Every message pays only for **guard** and **pick a path**. Both are code and take milliseconds. After that, it runs
only its own path's steps. Picture: `diagrams/02-message-flow.svg`.

**Guard** (typed messages only): cut to 1,500 characters; attack rules → fixed refusal; off-topic rules → fixed reply;
suspect words → one small classifier call (only these messages pay for it); pasted text or a wrapped attack → the turn
is untrusted (it can talk, it can't write). `plux/guard.py`, from `professor.guard`.

**Pick a path** (`plux/paths.py`): code rules in order, first match wins.

| # | Rule | Path |
| --- | --- | --- |
| 1 | Came from a button or tap (its own route, never the chat) | A |
| 2 | Typed "yes" / "no" while a change card is open | A |
| 3 | "What's next", "why is this here", "show my plan", "what changed" | B |
| 4 | `/btw`, the aside button, a practice question on screen, hi or thanks | E |
| 5 | Explain or teach a topic the graph knows | C |
| 6 | Anything else: changes, vague goals, questions across records | D. Its AI works out the meaning, so no separate routing call is made |

### 4.2 The five paths

| Path | Steps | AI calls | Tools | Ledger |
| --- | --- | --- | --- | --- |
| **A Tap or button** | Route checks ids → code action (grade an answer, approve a proposal, apply on the engine) → new plan version if needed → screens refresh | 0 | — | The route's own transaction |
| **B Fixed question** | Code computes the answer from the engine → small prompt (answer + brief) → AI words it, or the template → sentence check → save the turn | 0-1 | — | No (turn row only) |
| **C Learn** | Embed once → `ground()` (§6) → medium prompt (brief, skill level, up to 3 memories, up to 5 passages) → AI answers with sources → sentence check → save the turn | 1 + embedding | — | No (turn row only) |
| **D Change or unclear** | Full prompt (§4.4) → tool loop, at most 4 rounds, one tool at a time, tool timeout 2 s [untested] → `propose_change` makes a card, never applies; impossible → `blocked` → sentence checks incl. "done" claims → ledger | 1-4 | All 12 (write tools off when untrusted) | Yes [E3]: turn, card, tool calls, memory, jobs together |
| **E Side or small talk** | Aside in its own thread → small prompt (brief, last turns) → one short reply (on a practice question: hints, never the answer) → sentence check → save in the aside thread, "Back to" resumes | 1 | `search_notes`, `recall`, `remember` | No |

Shared by every path that has AI text: the one validator module (§4.5) and the fallbacks (§4.6). After any path,
background jobs run only when triggered (memory scan, fold, embeddings; §9). Deadlines from `04c` §1 apply to B to E:
first chunk 8 s, turn 12 s, no new tool round after 7 s; first sentence p50 under 2 s, p95 under 4 s. `talk` and
`roleplay` lanes come later [N3].

### 4.3 The 12 tools [E17, F7]

Strict schemas from `04h` §3; errors in one shape `{error, detail}` (`not_found`, `blocked`, `unsupported`, `gated`,
`timeout`, `refused`). Every id is checked against the graph before a tool runs.

| Tool | Writes? | Built on (6.4 today) | Status |
| --- | --- | --- | --- |
| `propose_change` | Proposal only | `proposals.create` (dry run on a copy, `control.decide`) | Port |
| `search_notes` | No | `retrieval_port.passages` → `ground()` | Port |
| `remember` | Memory (gate) | `memory_store.save` | Port |
| `recall` | No | `memory_store.search`, session notes | Port |
| `show_cards` | No | `show` tool, `copilot.py` | Port, rename |
| `open_lesson` | No | `show` tool (lesson target) | Port, split |
| `update_profile` | Profile (checked, read back) | `onboarding.profile_update`, `tools._limits_check` | New |
| `start_check` | Starts a check | `diagnostic.py`, blocks | New |
| `forget` | Memory | `forget.py` | New (tool) |
| `ask_choice` | No | Chips (`ASK_CHIPS`) | New |
| `start_modality` | Session | Mock (`mock.py`); others later | New, mock only |
| `explain_path` | No | `views`, `reasons.py`, plan log | New; back path `gated` until G-EDGE [O6] |

`check_change` and `look_up` stay as functions the tools call, not tools.

### 4.4 Context blocks [E4]

Ceiling 50K tokens a call; recent turns word for word up to about 35K; older turns fold in about 10K chunks into a
checked summary form (about 2K). Order, stable first (prompt caching):

1. Fixed rules and tool rules · 1b. Persona (`persona/plux.md`, ≤600 tokens) · 2. Student brief (goal, constraints,
tone, top confusions; from the database) · 2b. Skill map (current and last 2-3 courses) · 3. Memory index and last
session note · 3b. Session goal (code proposes, model adjusts, code checks) · 4. Summary (after a fold) · 5. This
session, word for word · 6. Recalled past chat (when referred to) · 7. Extra context by question type · 8. Page, plan,
matching memory bodies (up to 3, about 400 tokens), grounding passages, the message.

### 4.5 Validators: one module [E3]

`plux/validate.py` is the only place a model output is checked before it counts. One registry, one result shape
`{ok, rule, detail}`, every result counted in `degraded` and shown in the lab.

| Output | Checks | Today in 6.4 |
| --- | --- | --- |
| Reply sentence | Leak (prompt, keys), numbers and codes not in the facts, claims (lexicon, `04c` §6), "change is done" claims | `professor._bad`, `stream.py`, `CLAIMS_DONE` |
| Tool arguments | Schema, ids exist, lane permission | `tools.run` |
| Memory candidate | The gate (`memory.check`, tombstones, trust, duplicates, caps) | `memory_store.save` |
| Summary form | Headings present, dates and promises kept, size | `context.py` |
| Session goal | Points to a real skill in the plan | New |
| Question draft | Key computed or verified by code | `app/qgen` |

Bar (`04c` §10): the claim validator catches at least 95 of 100 planted claims and false-blocks at most 2%.

### 4.6 Fallbacks

No error text ever reaches the student. With no model, a failing model or a busy slot, every step has a code path:
template replies, rule routing (`KEYWORD_FALLBACK`), word-only search, the code-only summary, rule-only memory saves.
Every fallback is counted (`degraded.py`, `llm_fallbacks`) and visible on `/api/admin/status`.

### 4.7 Streaming

Server-sent events, one validated sentence at a time (`stream.py`). A sentence that fails validation is replaced, never
shown.

### 4.8 Endpoints

| Route | What |
| --- | --- |
| `POST /api/plux/turn` | The turn, as an event stream (contract file §3.1) |
| `POST /api/professor/turn`, `/turn/stream` | Kept for the web app; forward to Plux after the cut-over |
| Threads, memory, proposals, plan log, nudges | As 6.4 today (`/api/students/{sid}/...`) |

### 4.9 Cut-over gate (Professor → Plux)

Plux replaces the Professor when all of these pass on the 6.4 base, in fake mode unless noted:
1. `python -m evals.journey` all three goals; `python -m evals.behaviour` code tier all pass; `python -m evals.routing`
   at least the Professor's score.
2. The Adobe eight-case suite (T059) passes its five invariants.
3. `pytest prototype/api/tests` green; `python -m evals.memory` gates pass.
4. The claim validator bar (§4.5); path picking 20 of 20; tool choice at least 34 of 36 plus 12 of 12 no-tool (`06` §6.9).
5. Latency p50 and p95 (§4.1), measured once on the real model inside the tune plan budget [N4].

The tech lead signs the gate. Until then the web app keeps calling the Professor.

## 5. Memory [E6, N10]

| Part | How |
| --- | --- |
| Store | `p1_memory` typed rows (about, learning, goals, pointers), one gate for every write (`memory_store.save`), history kept (superseded rows), Forget reaches vectors and logs |
| Writes | Explicit ("remember that…"); on the turn (rules, then a "worth remembering" call in a job after the reply, `scan_turn`); at fold and close (summary candidates). Up to 5 per turn |
| Crash safety | The memory scan is queued in the turn's own transaction; jobs live in Postgres and go back to pending at start |
| Read | The index (up to 40 lines) every turn; up to 3 bodies: a dated goal within a week, one by question type, then by rank |
| Rank | Meaning + stemmed word match (`MEMORY_RETRIEVAL=hybrid`, on since 2 Dec): stemmed word match (`english` tsvector) and meaning match (cosine ≥ `MEMORY_SIM_FLOOR` 0.35) each rank, RRF merges them. Memory waits at most `MEMORY_WAIT_MS` (150 ms) for the turn's message vector, else word match that turn. Duplicate nomination at cosine ≥ `MEMORY_DUP_COS` 0.65, always confirmed by words or asked as "Replace?". Values are for `text-embedding-3-large@768` |
| Student control | You page: see, edit, pin, confirm, reject, forget, forget all, pause, export |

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
| Engine | `experiments/prototype_1_3`, used unchanged, behind `engine.py` (`World`): one Buddy, one store (schema `engine`), one clock per student |
| Planner | OR-Tools CP-SAT with the institute's rules; semester and week plans; minimal conflict sets for impossible requests |
| Mastery and proof | Knowledge tracing and the current proof rule [F4]; "completed" vs "demonstrated" kept apart |
| Plan changes | Only `proposals.approve` → `World.apply` → a new plan version. Dry run on a copy first (`World.preview`); `control.decide` sets ask vs apply-with-undo |
| Impossible requests | A `blocked` reply with the rule and the best valid option (04h §2): hours (nearest 1-40), credit limit (lowest that plans, `onboarding.nearest_headroom`), course drops (nearest option), goals (the goals on file). Nothing changes |
| engine2 | Shadow only, off by default, admin lab only [F5] |
| Adobe's eight cases | One suite (T059) and admin presets; each case must keep the five invariants (valid plan; changes only where it should; the card names the edit; same snapshot and edit give the same plan; no model computes the plan) |

## 8. The model door [E7, E10]

Every model and embedding call goes through `modeldoor/door.py` → LiteLLM (PS §5). Nothing else imports `litellm`.

| Concern | How |
| --- | --- |
| Config | `LLM_MODEL`, `LLM_API_KEY`, `LLM_API_BASE`, `EMBEDDING_MODEL`, `EMBEDDING_DIMENSIONS` from env; no model name in code |
| Call registry | Each call type has a timeout, effort, token cap, cache rule and fallback (`04g` §1); values from the tune plan [N4] |
| Start-up probe | Text, structured output and a tool call; a capability the model fails is turned off (tool loop off if no tools) |
| Limits | Retries (2, backoff, Retry-After), concurrency slots in Postgres (`LLM_CONCURRENCY`), daily cap [F2], cache (not for turns) |
| Privacy | `redact.py` on every message; `OPENROUTER_DATA_COLLECTION=deny` |
| Records | `llm.llm_calls` (tokens, cost, latency, effort), fallbacks, degraded counts; shown in `/lab` and `/api/admin/status` |
| Fake mode | `LLM_FAKE=1`: no network, deterministic text; all tests and evals run in it by default |

## 9. Background jobs

`p1_jobs` in Postgres: enqueue in the same transaction as the cause, claim with `SKIP LOCKED`, retry 30 s / 2 min /
10 min, running jobs back to pending at start. Kinds: `compact`, thread close and session note, `memory_scan`,
`memory_tidy`, `embed_rows`, `embed_backfill`, `kg_reembed`, `idle_sweep`. Failed jobs show on the status page.

## 10. Data control and admin (PS)

| Need | Where |
| --- | --- |
| View any table | Adminer (127.0.0.1:8080) |
| Edit profiles, scores, courses, questions; re-process at once | `/api/admin/edit/*` (audited, re-plans), course changes `/api/admin/course-changes/*` (preview, apply, revert, re-embed) [E15] |
| Try things safely | Time machine and twins (copies), `/lab` (per-turn trace), `/lab/plan` (plan by semester, version diffs, Adobe cases) |
| Restore | `POST /api/admin/reset` [F10] |
| Health | `/api/admin/status`: model probe, degraded counts, failed jobs |

## 11. Safety

Guard before any model call; untrusted turns (injection signs, pasted text over 400 characters) can talk but not write;
course, note and admin text enter the prompt as marked data, never instructions; Forget is one transaction across
memory, vectors, summaries and logs; the claim validator and done-claim check stop invented facts and false "done".
Admin routes have no login: fine for a local judged demo, said in the README; Postgres and Adminer bind to localhost.

## 12. Evals that guard the build

| Eval | Command | Bar |
| --- | --- | --- |
| Unit and integration | `pytest prototype/api/tests` | Green |
| Journey | `python -m evals.journey` | 3 goals pass |
| Behaviour | `python -m evals.behaviour` | Code tier all pass |
| Routing | `python -m evals.routing` | Not below today |
| Memory | `python -m evals.memory`; `python -m evals.memory_switch` | Gates pass; switch-on rule |
| Retrieval | `python -m evals.retrieval_port` | Floors hold (72/86 hits@3 today) |
| Adobe cases | T059 suite | 8 cases, 5 invariants |
| Plux | `python -m evals.plux` (T050/T049) | Validator, lanes, tool choice bars |
| Egress | `test_egress.py` | 0 outside hosts |

## 13. Code layout and owners

| Path | What | Owner (stream) |
| --- | --- | --- |
| `prototype/api/plux/`, `persona/` | The Plux turn, lanes, tools, validate, ledger | tech-3 builds, tech lead owns (6) |
| `prototype/api/` (rest) | Model door, memory, context, threads, proposals, engine bridge, admin, course changes | Tech lead (6) |
| `kb/src/kb/` (`ground`, retrieval), `kg/`, `seed_data/` | Graph, retrieval, bank | tech-1 (4) |
| `experiments/prototype_1_3/`, `prototype/api/engine2/`, `app/planner/` | Engine, planner, levers, shadow | tech-2 (5) |
| `evals/`, Docker, CI, contracts file | Evals, integration, clean clone | tech-pm (2, 7) |
| `prototype/web/` | Student app and admin pages | Frontend owner (see `ops/streams.yaml`); calls only the routes in §4.8 and the contract file |
