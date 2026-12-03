# Part 1: where we stand, what is missing, and what the build stands on

Read this part first. It fixes the target codebase, lists what already exists so nothing is rebuilt, and maps every PS and PRD line about the Professor's conversation to its state today.

Evidence tags used in every part:

- **[code]** read in a branch snapshot on 2026-11-17 (`origin/wbs/2.5-prototype-1-1`, `origin/wbs/6.1-integration`, `origin/wbs/1.2-plan-you-screens`, `origin/main`).
- **[pkg]** checked in an installed LiteLLM 1.108.4 package. The app pins 1.109.1, so re-check the symbol before relying on it.
- **[docs]** taken from vendor docs or a paper by a reading agent. Open the URL before writing code against it.

## 1.1 Three Professor code lines exist. Build on one.

| Name here | Where | What it is | State |
| --- | --- | --- | --- |
| **B** (the MVP) | `prototype/api/` and `prototype/web/` on `wbs/2.5-prototype-1-1` | The live backend and the web app wired to it. FastAPI, raw SQL through psycopg, Postgres (pgvector image) plus two SQLite files, LiteLLM SDK 1.109.1 in-process through `prototype/api/modeldoor/door.py` | Newest. Serves the UI. Has side questions (`rag.py`), fast fact paths (`retrieve.py`), onboarding, admin, time machine, perf, evals |
| **A** (stream 6) | `professor/` on `wbs/6.1-integration` | A separate FastAPI package: a tool-calling loop (`agent.py`, 7 tools, 4 rounds), typed memory, compaction, one conversation per lab profile, its own `student_*` tables | Not wired to any UI. Source of the memory and compaction design agreed on 2026-11-14 |
| **C** (local port) | `experiments/prototype-v1/prototype/api/` on `wbs/3.1-kb-ingest` | An older copy of B with A's `memory.py`, `context.py`, thinking display and memory endpoints ported onto the `p1_*` tables | Proves the port works (76 tests per its handoff). Lacks everything B added since |

**Decision PC-01. Build in B. Port from C and A. Do not start a fourth line.**

- Why: B is the only line the web app calls, the only one with the evals (`evals/side_questions`, `evals/injection`, `evals/cost_latency`, `evals/professor_gold`), admin, reset and time machine the PS asks for. C shows the port from A is about a day.
- Rejected: wiring the UI to A. Cost: A has no student id on its chat route, no side questions, no onboarding, no admin, different tables. Rejected: finishing C. Cost: C is missing 20 modules that B has.
- Ownership (D007, `ops/streams.yaml` on the prototype branch): `prototype/*` and `evals/*` belong to stream 2 (tech-pm). The Professor (gateway, memory, context) belongs to stream 6 (tech lead). `docs/architecture/*` belongs to stream 2. This plan is a proposal across those streams. It needs a yes from both owners before any branch is opened, and the product lead's yes for the screens in parts 2 to 5.
- Suggested branch: `wbs/6.2-professor-conversation` cut from `wbs/2.5-prototype-1-1`.

### Port map (do these copies before writing anything new)

| Take | From | Into B | Notes |
| --- | --- | --- | --- |
| `memory.py` (types, limits, `BLOCKED` gate, `index`, `recall`, `slug`) | C | `prototype/api/memory.py` | Copy as is, then extend per part 3 |
| `context.py` (`recent_window`, `compact`, `summary_by_code`, `scrub`, `for_model`) | C | `prototype/api/context.py` | Copy, then replace the per-student summary with the per-thread one in part 2 |
| `save_memory`, `update_memory`, `_remember`, `REMEMBER_SCHEMA`, `REMEMBER_SYSTEM` | C `professor.py` | B `professor.py` | The reading agent's line map: B `professor.py` 27-35, 64-69, 81-89, 101-115, 157-187, 221-225, 359-381, 399-431, 449-453 |
| Memory routes `POST` and `PATCH /api/students/{sid}/memory` | C `main.py` | B `main.py` | B has only `DELETE` today |
| Effort override and thinking in the reply | C `professor.py`, `main.py` | B | B's door already has `effort_override` and `collect`; nothing calls them |
| `complete_tools`, `tool_calls_of` | A `llm/door.py` | B `modeldoor/door.py` | Adapt to B's `_kwargs(model, system, user, schema, name, effort, json_mode)` and `_log(...)` signatures. Needed only for part 4 |
| `test_memory_context.py` | C | `prototype/api/tests/` | Port first, watch it fail, then port the code |

Do not port: A's `chat.py` code-led flow (B's `handle()` is its equivalent), A's `student_*` tables, C's per-student `p1_conversation` table (part 2 replaces it), A's habit of letting exceptions other than `TypeError` escape `run_tool`.

## 1.2 What exists today in B [code]

| Area | State | Where |
| --- | --- | --- |
| Model gateway | One door. `litellm.completion`, non-streaming. Retries (2, honours `Retry-After`), SQLite response cache, daily cap, fake mode, one log row per call with the full prompt in clear text | `prototype/api/modeldoor/door.py`, `store.py`, `fake.py`, `prototype/api/llm.py` |
| Turn pipeline | `guard` → `retrieve.fact_answer` → `route` (rules, then a model call) → `handle` → `words` (model words the facts) → `N.check` and `leak` → `emit` | `prototype/api/professor.py` |
| Context per turn | Student card, plan slice, readiness, last 10 memory facts, last 6 turns cut to 200 characters, `screen`, `on_topic`. No summary, no token budget on history | `professor.py` `base_context` |
| Sessions | None. `session_id` is a random string made by the dock on each page load. No table, no boundary, no title | `prototype/web/components/funda/professor-dock.tsx`, `p1_turns.session_id` |
| Side questions | The `explain_topic` intent answered from note passages with citations. Written into the same `p1_turns` thread as everything else | `prototype/api/rag.py`, `evals/side_questions/` |
| Memory | Flat `p1_memory(fact, source)`, written by a "remember that" rule, read as the last 10 | `professor.py`, `db.py` |
| Standing instructions | None. Only a text-tone choice (`warm`, `brief`) from onboarding | `prototype/api/onboarding.py` `VOICES` |
| Streaming | None anywhere | - |
| Tool calling | None in B. A has it | - |
| Plan changes from chat | A reply of `kind: "change"` with an Approve button that calls the existing endpoint. Nothing is stored as a proposal. Buttons vanish when the dock reloads | `professor.py` `plan_request`, `prototype/web/components/funda/actions.ts` |
| Onboarding | A ten-step form. No model call | `prototype/api/onboarding.py`, `prototype/web/app/start/page.tsx` |
| Speech | None | - |
| Page awareness | The dock sends `{screen, topic?, item_id?}` from four pages | `prototype/web/components/funda/student-context.tsx` |
| Auth | None. The student id is in the URL | - |

The "boards" are in the other web app (`frontend/` on the stream 1 branches). There, the Board is the lesson screen. Each board is one mounted lesson with its own in-memory store, opened at `#board/<card>`, with a drawer that lists boards and a "New board" button. Its `/btw` is a canned reply today. That app makes no HTTP calls. Part 2 gives it a backend shape: one board is one thread.

## 1.3 Gap matrix: PS and PRD lines about the conversation

"Asked" means the item was in the five research questions or the follow-up brief. "Extra" means the PS or PRD needs it and nobody asked.

| # | Requirement (source) | Today | Covered in | Asked or extra |
| --- | --- | --- | --- | --- |
| 1 | Handle side questions, then return to the plan (PS 2.5; PROF-04; BRD-17 `/btw`; DEMO-09) | Answered, cited, returns. But stored in the main thread | Part 2 §2.4 | Asked |
| 2 | Keep goal, constraints, current plan and recent evidence however long the session (PS 2.5; PROF-06) | Rebuilt from records each turn, so safe. Older chat is lost after 6 turns | Part 2 §2.5, §2.6 | Asked |
| 3 | Long-term memory across sessions: profile, evidence history, plan versions, past decisions (PS 2.5; PROF-07) | Flat facts only. No session notes. Past decisions live in plan history, not reachable from chat | Part 3 | Asked |
| 4 | Explain memory design and context management; say how much context each call gets (PS 5, PS 6.4; rubric Engineering 10%) | No budget table, no per-section counts | Part 2 §2.5; part 7 | Extra |
| 5 | Multi-turn, remembers the student, clarifying question on a vague goal (rubric UX 15%; PROF-05) | `vague_goal` rule exists. No thread continuity across page loads | Part 2 §2.2 | Asked (sessions) |
| 6 | Timeouts and rate limits never show an error (NFR-04); acknowledge in about 400 ms, first words about 1.5 s | Template fallbacks exist. One measured turn took 16.8 s. No streaming | Part 2 §2.7 | Extra |
| 7 | Token cost and latency are reported (rubric; WNG-23) | `GET /api/admin/cost` exists. No cache-hit or per-section numbers | Part 2 §2.5; part 7 | Extra |
| 8 | Consistent results on re-runs (rubric; NFR-05) | Door cache keyed on the prompt | Part 2 §2.8 keeps it for message lists | Extra |
| 9 | Safe handling of off-topic and prompt injection (PS 7; PROF-10) | Guard regexes and a 20-row eval over five channels | New channels need rows: memory, summary, standing note, aside, speech transcript. Parts 2, 3, 5 | Extra |
| 10 | The agent proposes, code checks, the student decides (PRN-03; CHG-04, CHG-05; tiers 0 to 3) | Checks run only at apply time. No stored proposal. No "Not this" reason from chat | Part 4 §4.3 | Asked (agent edits plans) |
| 11 | "Not this" records a reason as a preference or constraint (CHG-06; PS "student overrides") | `p1_change_feedback` holds a verdict. Not fed to memory | Part 3 §3.4; part 4 §4.3 | Extra |
| 12 | Show the model: every belief has a source, Edit and Forget (PRN-07; YOU-01) | Memory panel with Forget only | Part 3 §3.7 | Asked (memory) |
| 13 | Observations stated as behaviour, never labels (YOU-03, YOU-06) | `patterns.py` computes metrics. Not shown to the Professor | Part 3 §3.2 (hook only) | Extra |
| 14 | The student chooses how the Professor talks (YOU-05 Warm, Crisp, Strict; brief point 4) | Tone choice in onboarding. Not editable later. No free text | Part 3 §3.9 | Asked |
| 15 | Onboarding in about 3 minutes; one clarifying question; everything saved as "you said" (ONB-01 to ONB-21) | Form works. No guide | Part 4 §4.4 | Asked |
| 16 | The Professor speaks unprompted only at four moments (PROF-11; BRD-16) | No channel | Part 4 §4.5 | Asked ("comment on stuff") |
| 17 | Admin can view and edit profiles, and the buddy reflects edits at once (PS 6.1; ADM-03) | Admin edits re-plan. Memory and threads are not in admin | Part 3 §3.8; part 7 | Extra |
| 18 | Reset restores the seed state; seed data as plain files (PS 6.1) | `P1_TABLES` truncation | Every new table joins `P1_TABLES`. Seed threads and memories as JSON. Part 7 | Extra |
| 19 | No outbound calls except the configured model provider (PS 6.1; `docs/ps-checklist.md` lines 57-58 on speech) | Egress test exists (server side only) | Speech input runs in the browser from our own origin; speech output in a `voice` container that calls nothing; part 5 v3 adds a browser egress test and a voice-service egress test | Extra |
| 20 | Works on any LiteLLM provider from env vars (PS 5) | Yes | Every feature in this plan must degrade when a provider lacks tools, caching, streaming or a large window. Stated per section | Extra |
| 21 | Speech in and out (brief; PRD scope "Later: if it can run within the network rule") | None | Part 5 | Asked |
| 22 | Simulated time: adaptation is shown by moving a student's clock (PS 7; ADM-04) | `World.clock(sid)` in days | Thread idle rules, memory expiry and nudges must read the simulated clock. Parts 2, 3, 4 | Extra |

### Things nobody asked for that the build will trip over

1. **A blind gap in the ported compaction.** In A and C the summary covers turns up to `summary_upto`, the window shows the newest 3,000 tokens, and folding starts only past 6,000 unsummarised tokens. Turns that have left the window but are not yet folded appear in neither. Part 2 §2.6 closes it. Write the failing test first.
2. **Fast paths skip memory.** `retrieve.fact_answer` and the template-only intents return before `words()`, so an in-reply memory proposal never fires on those turns. Part 3 moves extraction off the reply path.
3. **The door logs every prompt in clear text** to `llm.sqlite3`. Once memory and standing notes are in prompts, Forget must also reach that log. Part 3 §3.6.
4. **Two meanings of "voice".** In the PRD and the code, voice is the text tone (YOU-05, `VOICES`). This plan says **tone** for that and **speech** for audio.
5. **"Forget" against "nothing is ever deleted"** (YOU-01 against EXP-04). Part 3 §3.6 proposes a reading. The product lead decides.
6. **Students under 18.** India's data-protection rules ask for a guardian's consent for minors [docs, unverified wording]. The prototype runs on synthetic students, so this is a note for the report, and a consent step for a real pilot.
7. **Dock reloads lose approve buttons.** "Past actions aren't replayed" in `professor-dock.tsx`. Stored proposals (part 4) fix this.
8. **Model windows differ by 100 times.** LiteLLM's map lists `sarvam/sarvam-m` at 8,192 input tokens [pkg]; current frontier models take a million. Budgets must be computed from the model, never fixed (part 2 §2.5).

## 1.4 Rules every work package follows

These are existing repo rules. Each has caught someone already.

- **Config from env only.** No model name, key or endpoint in code or image. New settings go in `prototype/api/config.py` and `.env.example` with the tuned default.
- **One door.** Every LLM and embedding call goes through `prototype/api/modeldoor/`. No direct `litellm` import elsewhere. The egress test (`prototype/api/tests/test_egress.py`) must still pass. Speech is not a door call: it runs in the browser on local models (part 5).
- **Code decides, the model words it.** The model never computes mastery, eligibility, credits, schedules or keyed grades (D009 §5). New tools return facts from code.
- **Every model call has a template fallback** and never raises to the route (`ok=False` → fallback → `note_fallback`).
- **Test or eval first.** Each work package in part 7 names the failing check to write before the code.
- **Raw SQL, idempotent.** B has no ORM. New tables are `CREATE TABLE IF NOT EXISTS` in a module-level `SCHEMA` string run by `db.migrate()`, like `behaviour.py` and `feedback.py`. Columns are added with `ADD COLUMN IF NOT EXISTS`.
- **Reset and seed.** Add each new table to `P1_TABLES` in `prototype/api/db.py` so `POST /api/admin/reset` clears it.
- **Tests run with no model.** `conftest.py` sets `LLM_MODEL=""`. Use `ModelDoor(completion_fn=...)` and `LLM_FAKE=1`. No test may need a key.
- **Simulated clock.** Anything about "idle", "expires" or "since last time" reads `World.clock(sid)` (days) as well as wall time.
- **Student-facing copy.** No guilt words (`GUILT_WORDS` in `prototype/api/strength.py`), no engine codes (`T5_`, `NO_TRIGGER`). Strings live in `prototype/web/lib/copy.ts`. Judge-facing copy gets a `/humanizer` pass.
- **Glossary.** Use the PRD words: the Professor, the Board, the desk, plan, check, skill card, step, Change, proof state.
- **Privacy.** No names, contact details, roll numbers or grades in memory, summaries, traces or logs. Tracing stays off in the submitted build (D015).
- **Temperature is not sent** (the tuned model rejects it). Determinism comes from the cache and fixed prompts.

## 1.5 Existing decisions this plan must not contradict

| Topic | Standing position | Source |
| --- | --- | --- |
| Graph store | Plain Postgres and recursive SQL. Nothing may depend on AGE | D013 |
| Tracing | Off without keys. No prompt text unless the content flag is on and the data is synthetic | D015, T016 |
| Embeddings | Hybrid, never dense alone. Full-text beat dense on the notes (recall@5 0.92 against 0.52) | D002, prototype-1-1 part 6 |
| Image budget | Only images count toward 5 GB | D003 |
| Struggle rule | Wheel-spin: ten tries without three right in a row | D017 |
| Tier 3 changes | Only the student. The Professor may raise it | TIER-3, `docs/product/systems.md` |
| Memory shape | Four types (about, learning, goals, pointers), one fact per row, code refuses identifiers and grades | Agreed 2026-11-14, `professor/src/professor/memory.py` on the integration branch |
| Context numbers | Recent window 3,000 tokens, at least 4 turns, passages 2,000. Kept | prototype-1-1 part 6 |
| Compaction trigger | `CHAT_SUMMARY_TRIGGER` 6,000 unsummarised tokens. **This plan changes it**: the trigger becomes `CHAT_FOLD_TOKENS` 1,500 tokens outside the window (part 2 §2.6), because the old pair leaves turns that are in neither the summary nor the window. `CHAT_SUMMARY_TRIGGER` is retired; if it is set, the app logs one line at start saying it is ignored. Tech-pm should update the part 6 doc when this lands | prototype-1-1 part 6; flagged drift |
| Who writes facts | Open. D009 says the turn writes a Fact after validation; the prototype writes `p1_memory` directly | Part 3 follows D009: every write passes the gate |
| Fact extraction timing | Open experiment EXP P2 (every turn, session end, or extract and read back). Owner: tech lead | T010. Part 3 picks session end plus explicit, and says how to switch |
