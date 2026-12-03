# Backend architecture

Status at `efb2f428` on `wbs/6.4-unified-backend`, 3 December 2026. [DECISIONS](DECISIONS.md) §6 wins over older rows and diagrams. A signed design is not a shipped feature. [PLAN](PLAN.md) names the work and receipts still needed. D022 is a proposed register update in this lane's handoff, not a new approval.

## 1. Memory and context

### M1. Context budget and refresh

E4 replaces the old 8K envelope with a 50K ceiling. `prototype/api/config.py:211` budgets about 35K recent tokens and folds about 10K at a time. `prototype/api/context.py:42` caps rules S0 at 1,200, instructions S1 at 250, fresh student card S2 at 350, memory index at 600, session notes at 200, summary at 2,000 and gap at 200. The live block caps plan/page/focus/memory/message at 1,100/150/250/400/400. Passages have a separate setting, and blocks 3b, 6 and 7 share the total budget. These maxima plus history, passages, added instructions, tools and output are not additive entitlements. `prototype/api/plux/agent_context.py:54` charges prompt and tool definitions against input. The door limits output separately by effort. B-2d.8 must show how much output is reserved inside the total window; the flagged assembler does not subtract it explicitly. See `prototype/api/context.py:313` for the token estimate and safety margin.

Taps have no prompt. Fixed replies use fresh records and optionally wording; learning adds passages and block 7; full conversation adds history, summary, index, matching memory bodies and eligible blocks 3b/6/7; side replies use read-only facts and relevant passages. These are input subsets, not typed-message routes. Shrink in this order: passages to floor; drop session notes; drop memory bodies, recalled turns and extra context; shorten recent history and drop gap; trim index; shrink summary; drop remaining optional material. Keep rules, student card, plan, page and current message. `prototype/api/context.py:403` owns this order. The store refreshes frozen indexes on committed edits and Forget (`prototype/api/memory_store.py:131`, `prototype/api/forget.py:119`). Tech lead owns end-to-end checks for every call type and the durable Plux refresh (B-2d.8).

### M2. Session goal, earlier chats and learning facts

Block 3b starts with the next plan topic. Code checks suggested adjustments against the current plan and time limits; it cannot write the plan (`prototype/api/session_goal.py:20`, `:41`, `:59`). Block 6 returns four matching main turns from other chats for the same student on refer-back, ordered for reading. It excludes redacted turns and uses the thread's simulated day, not the exact turn date. Off-record text does not enter that store. Block 7 supplies Learn with up to three past misses on the topic, with day, question and attempts but no key; other question types get no extra block today (`prototype/api/context.py:642`, `:668`). Why answers can cite notes separately through `retrieval_port`. Flagged Plux gathers the shared blocks on a stand-in thread and takes history supplied by the caller, not a durable Plux thread (`prototype/api/plux/agent_context.py:40`). Tech lead and tech-3 own durable history, verified goal adjustments and a per-question block inventory (B-2d.4–6, B-2d.8).

### M3. Summaries and source spans

The rolling summary has eight headings: Goal and limits, Decisions, Taught and checked, Open items, Promised, Confused by, How they work, Next. The model fills the form; code checks identifiers, scrubs and caps at 1,500 words and 500 characters for the closing note. The prompt asks to keep dates and promises exact, but the code fallback is not proof of either fidelity or consent. Its scrub checks `BLOCKED`; the fold cursor is not a per-entry source span (`prototype/api/context.py:224`, `:737`, `:836`, `:888`). E5 closes ordinary sessions after two hours idle on a roughly ten-minute sweep (`prototype/api/context.py:962`). Proposed: keep a rolling view over dated segments keyed to the actual turn IDs, with a typed promise and a fallback that emits only checked source facts or nothing. Tech lead owns this and a rebuild check after Forget (B-2d.9).

### M4. What gets saved and when it expires

The shared store uses four types, `about`, `goals`, `learning`, `pointers`, not the PRD contract's eight. It caps active rows at 40, saves at five per turn and inferred rows at five per thread. Rules plus a worth-saving check on the turn and candidates on fold/close feed the same gate. Expiry is stored as a simulated day, with tidy jobs; it is not a typed lifecycle for all proposed categories. The gate refuses health, sleep and eating facts, among other sensitive facts; consent does not override those refusals (`prototype/api/memory.py:19`, `:48`; `prototype/api/memory_store.py:172`, `:555`, `:579`, `:667`).

Proposed lifecycle, pending tech lead and product sign-off (B-2d.10, B-L.9): episodes come from closed sessions and are read on refer-back, expiring at a named retention date; confusions come from checked misses and expire on resolution or TTL; life items and follow-ups require explicit consent and a typed due date, feed continuity and expire on completion or TTL; the arc reads checked due rows and expires with its week. Set the TTLs and per-kind caps before enabling these writers. Validate at most five skill IDs against the graph. Keep emotions one-turn only and distress out of storage; use in-product events only for the planned four-week habit readout. No new sensitive category ships by default.

### M5. Corrections, edits and pins

A changed numbered fact can become a proposed replacement. Until confirmation, the old active row remains in the index. You can confirm, reject, edit or pin; a pin protects a row, not its truth. The live engine card and plan win over memory for official facts (`prototype/api/memory_store.py:184`, `:308`, `:338`, `:382`; `prototype/api/context.py:60`). Proposed: suppress the disputed value in replies, ask for explicit confirmation in chat or check against exactly one unlocked matching fact, and never replace a locked/engine fact through chat memory. A confirmed student edit wins over inferred memory; conflicts with official records go through the engine change contract. Tech lead owns I-602 closure (B-2d.11).

### M6. Follow-ups and the weekly arc

T155 is planned behind a flag, not shipped continuity. Proposed: a student opts into a dated follow-up; the first open of the week rebuilds an arc from eligible records. Pick each due row once, in order: exam, promise, to-do, life event, landmark. Record the pickup so retry or refresh cannot repeat it. Board, to-dos, milestones, talk and role-play use the same consent, due, cancel and Forget rules rather than keeping private copies. Tech lead owns the store and scheduler, product lead owns when prompts appear (B-L.9). The signed §6 T155 row still says after the core gate.

### M7. Forget and off the record

Professor Forget finds the superseded chain, removes memories, their audit snapshots and vectors, tombstones the name by hash, redacts matching turns and client siblings, clears affected titles/notes/summaries and queues rebuilds from retained text. It also clears caches and the local door trace store as applicable (`prototype/api/forget.py:39`, `:74`, `:98`, `:119`, `:151`). Professor off-record chat is RAM-only, deletes on exit and does not feed extraction, but the lazy idle eviction is two hours, not the requested 30 minutes (`prototype/api/offrecord.py:23`, `:39`, `:58`, `:77`). It is core; do not enable a replacement merely because an offrecord lane exists. No content may reach optional external tracing on this path.

`evals/privacy/run.py:141` exercises Forget and off-record against persistent stores. Until a clean KNW-34/35 receipt exists for the candidate route, do not claim every copy is covered. Tech lead owns fencing jobs already in flight, checking all card/arc stores before they ship, testing trace coverage, and proving deletion or invalidation before saying done (B-2d.12). Rebuilds must not resurrect prior text.

### M8. Plux memory and commit receipts

Plux on this base is not on the shared Postgres mutation path. Its tools stage `remember` and `forget` against a student-scoped in-process `MemoryLedger`; `recall` reads that ledger. The tool checks and commit boundary are in `prototype/api/plux/tools.py:212`, `prototype/api/plux/ledger.py:15`, `:34`, and `prototype/api/plux/agent.py:71`. A model fallback aborts staged writes. These commits do not prove Postgres durability, shared-store provenance or a Forget cascade. B-2a.7, tech-3 with the tech lead, must route remember through the shared gate with source turn and student IDs, read the shared index and run the cascade for Forget. Commit the permitted writes and audit/jobs before a success receipt; return no durable success on abort. The store uses 60/150/600 character caps, not 04h's 40/120/600 (`prototype/api/memory.py:25`). Keep current caps until the register and contract agree.

### M9. Memory search defaults and calibration

DECISIONS §6, 2 Dec supersedes N10 and qualifies F3. Compose enables hybrid stemmed word and meaning search at 0.35 similarity floor and 0.65 duplicate cut, with up to 150 ms for memory. Bare code defaults to word search with 0.30/0.88 if hybrid is switched on without calibrated settings. Missing or late vectors fall back to words for memory; note retrieval may continue to wait for the shared vector on its longer budget (`prototype/compose.yaml:58`, `prototype/api/config.py:253`, `prototype/api/professor.py:2103`, `prototype/api/memory_store.py:433`, `prototype/api/vectors.py:135`). Calibration receipts are in [the 2 December update](report-2026-12-01.md). Tech lead owns adding 0.65 to the sweep, which starts at 0.70 on this base (`evals/memory_switch/run.py:51`), and signing whether fully Hindi probes gate cut-over. Proposed: report them separately until a floor is signed; do not silently add or waive a gate (B-2d.2e/f).

## 2. Engine and data

- **E1. One change contract.** Taps may write through `_ui_change`, not only through proposal approval. Admin edits and evidence also enter through code. For every entry point the target contract is preview, independent verification, commit with audit and plan version, then readback; blocked changes do not save. Student approval applies where policy requires it. T059 checks all eight Adobe cases for validity, edit locality, a named edit, replay equality and no model-computed plan (`prototype/api/main.py:454`, `:483`, `:983`; B-2c.2/6).
- **E2. Feasibility.** Keep feasible, infeasible and unknown/timeout distinct, including conflict reduction. Missing CGPA is not zero; unpublished rules are unknown; past the last term is not an empty saved plan. Tech-2 owns typed outcomes and no-write regressions for these gaps (B-2c.7).
- **E3. Proof.** One engine under `experiments/prototype_1_3`. The inspected base still checks the D017 0.85 line (`experiments/prototype_1_3/kt_engine.py:71`); the newer signed Proof-3 requires two distinct correct items, latest answer not a miss and lower 90% bound at least 0.75, using `CONF_Z=1.28`. Treat activation as unverified on this base. Revert to D017 if false Proven exceeds 1%. A unit is a graph skill; raw evidence, item trust, skill IDs, event order, clock and preset identify a replay. Score, level, readiness and any 0.7 display threshold are not proof; tech-2 owns separating them in contracts and checking the preset (B-2c.4/5).
- **E4. API inventory.** Student code routes own `/api/students/{sid}/goal`, `/progress`, `/blocks/{topic}`, `/outside/{skill}` and `/mock` including `/mock/gate` and `/mock/quant` (`prototype/api/main.py:136`, `:465`, `:541`, `:601`); the frontend never recomputes goal eligibility, grades or scores. Tech-2 owns `/api/engine2/{sid}/levels`, `/evidence`, `/levers/{kind}`, `/plan-or-blocked`, `/fit-band`, `/rapid-fire/*` and shadow state. Treat them as lab/eval until the route owner verifies which can write and assigns an audience. Tech-1 owns `/api/ground`; tech-pm owns `/api/admin/coverage` and `/api/admin/live/{sid}`. The lab reads server coverage and simulation receipts instead of guessing coverage or outcomes. Confirm route audience and replay in B-1.11 before new frontend exposure.
- **E5. Release identity.** One Postgres 16 + pgvector database, `public` for graph/app/bank, `engine` for authoritative student and plan facts and `llm` for calls. No Redis/AGE. The base audit names bank v37; Merge-8 supersedes Merge-7 and allows generated machine-checked items after shape, key, grade, skill and graph checks, tagged unreviewed. Unchecked drafts stay out. Tech-1 owns a release manifest binding graph export, bank, vector model/coverage, seed and loader, with compatibility verification before load (B-1.12).
- **E6. Reset and migrations.** Reset-1 replaces F10: clear course changes as well as admin edits, plans, chats, memory and user history, and restore seed, including engine state. Keep migration metadata and seed assets; a replay is a separate action. `prototype/api/reset.py:28` is the reset coordinator. Tech lead owns row-count and plan-hash receipts after edits, course change and chat. O1 remains open: SQL in `kb/migrations` and module schemas run now; retain Alembic and do not claim D009 is resolved (B-1.5/13).
- **E7. Upload seam.** F8 excludes uploads from the core build. L.7 is a separate release behind a flag, not an inference from `kb/migrations/015_uploads.sql:1` or the Merge-9 source-intake branch decision. Verify whether the route and intake are wired, then prove checked ingestion and reset before enabling (§7).

**Retrieval.** Tech-1 owns the graph-first `ground()` contract. Resolve IDs within the student's graphs, expand through allowed edges and rank only the allowed notes. Return source IDs and citations or no match; use word search without a vector. The callable and route exist (`kb/src/kb/ground.py:81`, `prototype/api/ground/router.py:23`). Professor why and side replies still have `retrieval_port` call sites (`prototype/api/professor.py:830`, `:1515`). B-2b.2 owns one shared entry point and parity before switching them or Plux note search. The UI may open cited passages but does not invent a source.

**Review status (T103, open for tech-lead review).** Questions carry `trust` in Postgres, and the engine2 picker filters on `TRUSTED` (`kb/migrations/019_bank_trust.sql`, `prototype/api/engine2/picker.py`). Notes and goals carry `review.status` in source JSON. The `kg_notes` and `kg_goals` tables and `pg_graph.py` omit it, so the planner cannot distinguish proposed notes and goals from approved ones (R-023). In the T103 source snapshot, 6,395 notes and five of six goals were proposed. Gating on approval today would hide that material. The proposed follow-up is to add a `review_status` column to both tables, populate it from source JSON in `kg/load_pg.py`, pass it through `pg_graph.py`, and agree which statuses the planner can use.

## 3. Frontend as a window

The browser renders backend facts, submits typed actions and reads results. It does not grade, plan, decide an answer or write evidence directly. Routes below distinguish existing pages from proposed destinations. The frontend owner and tech-pm own T161/B-1.11; use a checked machine-readable contract feed generated from the backend API/event schemas, with 04h as the design reference, pending sign-off. For each action publish the owning API, request/response types, query, replay ID and audience. Validate against T161 before calling this inventory complete; its feed is not on this base.

| Feature | Screen and status | Query or replay owner |
| --- | --- | --- |
| Onboarding | `/start`, exists | Tech lead: saved profile, step checks and initial plan readback |
| Today and Plan | `/s/{sid}`, `/s/{sid}/plan`, exist | Tech-2: today/week/semester, plan log, change version and undo |
| Board | Practice `/s/{sid}/practise/{topic}` exists; command Board L.1 | Tech-2 and frontend: block/item IDs, graded answer and event replay |
| Arena | `/s/{sid}/mock` exists; role-play L.3 and Studio L.4 | Tech-2: mock/session state and evidence receipt |
| Notebook | No standalone route verified; memory/thread views and note search are partial inputs | Tech lead/tech-1: thread IDs, citations and upload status; propose `/s/{sid}/notebook` |
| You | `/s/{sid}/you`, exists | Tech lead: memory query, audit/confirmation and deletion readback |
| Dock | Copilot in existing student shell; no separate page | Tech lead: thread/turn ID, stream result and proposal/version readback |
| Admin and eval lab | `/admin` and child views exist; aggregate eval feed pending | Tech-pm: run receipts; tech lead: admin audit, reset, model status |
| Studio | Proposed Arena-linked `/s/{sid}/studio`, L.4 | Tech-2: workspace, artifact/version and report card; Notebook links to these IDs |

## 4. The agent turn

**A1–A4.** The 2 Dec redesign supersedes five-path dispatch for typed messages. A–E are eval cases: tap, fixed question, learn, change/unclear and side talk. Taps stay deterministic. T201 adds one Plux agent behind `PLUX_AGENT_TOOLS` (off by default); the lane-based path remains the flag-off fallback. The Professor is still the student route until cut-over. Permission lanes remain separate from A–E: main can stage changes; side is read-only and resumes the lesson; talk is a flagged no-goal conversation; role-play cannot write plan or evidence directly; off-record must not persist; system serves fixed replies. Talk and role-play have their own Phase L gate (`prototype/api/plux/lanes.py:9`, `prototype/api/plux/agent.py:71`). Use lane budgets, not one four-sentence limit for all cases.

Loop-2 sets a ceiling of four model calls, at most three tool rounds and then a forced reply, with five tool calls total. A round is one model response requesting tools and the checked results fed back. Stop early on a reply. Plux counts up to four successful model steps and can fall back without a forced reply; retries are separate (`prototype/api/plux/agent.py:137`, `prototype/api/plux/calls.py:42`). B-2a.11 owns parity and a signed overall deadline. A turn's proposed profile, check, memory, proposal, recall-use and job writes need one ledger commit if permitted. Taps have their own code transaction; fixed/learn/side/system/off-record have no agent writes by default in the target contract. The 1 Dec path-D-only ledger is the old dispatch, not a second ledger rule for the redesigned agent.

`prototype/api/plux/tools.py:25` is the strict argument schema and `:122` rejects invalid values and extra fields. Errors are `not_found`, `blocked`, `unsupported`, `gated`, `timeout`, `refused`. F7/E17 describe 12 core tools; T201 registers two add-ons, not 14 tools offered to every request. The current allowlist still offers `remember` in side, off-record and untrusted cases, and exposes other write tools off the record (`prototype/api/plux/lanes.py:35`). The target is no writes there, including proposed memories. B-2a.11 blocks forwarding until permissions match or the tech lead signs an explicit exception.

| Tools | Permission and write boundary |
| --- | --- |
| `update_profile`, `propose_change`, `start_check` | Main or eligible talk only as allowed by code; stage profile change, proposal or check, never a direct plan write |
| `remember`, `forget`, `recall` | Memory stage/delete/read for the current student; no durable Plux receipt yet (M8) |
| `search_notes`, `explain_path` | Read checked notes and plan facts; no staging |
| `show_cards`, `open_lesson`, `ask_choice`, `start_modality` | Typed UI events or checked session start; never evidence from a model reply |
| `rehearse_switch`, `end_roleplay` | T201 add-ons: read the goal comparison or stop the active role-play. Active role-play sees only `end_roleplay` under the new flag. |

**A5. Claims.** Shared code matches whole skill names and a directed prerequisite connector against `requires`. Q8 turns the check on by default (`prototype/api/claims.py:74`, `:125`), newer than the register's setting; Plux uses its own wrapper (`prototype/api/plux/claims.py:56`). The claim test is not complete: A3 measured 73% recall and 1% wrong blocks held out, short of 95/100 and at most 2%. Tech lead/tech-3 own one validator entry point, lexicon/stop-list review, ambiguous entities and coverage for prerequisites, numeric/record assertions, citations and claims that an action is done (B-2a.6/10). Never let a text claim stand in for a commit receipt.

**A6–A7. Calls and model.** E10 names `openrouter/openai/gpt-5.6-terra`. The API reads `LLM_MODEL`, which can be empty; do not claim a configured Terra session without a probe. See §6 for the call registry, caps and fallbacks. The picker follows capabilities actually proved by the startup probe, not what a model name promises. Tech lead owns the picker, probe and per-call tuning receipts (B-2d.3).

### 4.9 Cut-over gate (A8)

1. Tech-3: journey, behaviour and five use-case tracks. Three goals pass, every code case passes, no routing/intent regression versus Professor.
2. Tech-2: Adobe eight-case receipt with all five invariants.
3. Tech lead: integration, shared memory, privacy and reset receipts. All pass on the same base and candidate route.
4. Tech-3: validator and tool choice receipt. At least 95/100 claims caught, at most 2% false blocks, use-case coverage on the agent path (A-E), at least 34/36 tool choices and 12/12 no-tool cases.
5. Tech lead: accepted p50/p95 latency and cost for the candidate, including degraded replies, with approved model spend only.

**What cuts over (tech lead, D2, 3 Dec): Plux running the one agent with tools (T201, `PLUX_AGENT_TOOLS` on, the default), not the lanes. `PLUX_LANES_L` stays off; the lanes are the fallback only if the agent's gate fails.** Receipts 1 and 4 are measured on the agent path: use cases A-E as eval tracks and tool choice, not route or path classification. Until all five receipts are signed, keep `/api/professor/turn` and its stream as the frontend route; `/api/plux/turn` remains a candidate SSE route. At cut-over forward only after parity for session IDs, status/tool/show/text/resume/done, writes and replay. Revert forwarding if parity breaks. A Phase L merge must preserve flag-off parity and prove its own flag-on checks, not grant cut-over by itself.

## 5. Evals and release checks

Tech-pm owns one proposed suite registry and bundle command (B-1.14), with nonzero exit for missing or failed required suites, including not-run suites. Keep deterministic checks separate from calibrated judges; the sealed runner publishes aggregates only. Eval lab reads versioned receipts, including base SHA, preset, flags, dataset version and thresholds, not held-out examples or student records. Existing entry points include `python -m evals.journey`, `python -m evals.behaviour`, `python -m evals.memory`, `python -m evals.privacy`, `python -m evals.claims --check` and `python -m evals.plux`. The [merge receipt](merge-gate-receipt-2026-12-03.md) is historical, not this candidate's receipt.

## 6. Runtime

`prototype/compose.yaml` runs Postgres, API, web, local voice and Adminer. API listens on container port 8000 and publishes host port 8001 (`prototype/compose.yaml:86`); the web uses `http://api:8000`. Development tracing is opt-in, off for submission. Build for amd64 and arm64. Count database and voice images, bundled speech weights and other shipped images in the 5 GB cap, not the database volume. Tech-pm owns a clean-clone boot, per-architecture image size and voice-on egress receipts (B-3.1/2/8). Voice-1 is in scope; the final model bundle is open.

All provider calls go through LiteLLM via the model door. Local code, DB and speech need no provider. Only approved provider hosts may receive model/embedding calls; no raw uploads, private student records or sealed examples. The voice-on no-egress check must exercise every registered type with fake mode, including token counting. Log call type, counts, latency, fallback and cost, with content tracing disabled for private turns. The DB counts provider calls and concurrency. `LLM_DAILY_CAP` defaults to 500 and embeddings to 5,000; the PRD 300K-token/student cap is not built (`prototype/api/config.py:166`, `:220`, `:265`).

| Registry types | Retry window and effort | Caps and degraded reply |
| --- | --- | --- |
| `turn`, `side_question`, `reply` | 12 s; student effort if enabled | Lane input/output cap and effort output cap; fixed reply with no staged writes on turn failure |
| `explain`, `hint`, `route`, `guard`, `rerank`, `onboard_fill` | 12 s; per-call effort | Bounded by caller and effort output; use code fact/template, safe refusal or manual input |
| `memory_extract`, `chat_summarize`, `admin_digest`, `course_draft` | 60 s; per-call effort | Caller input and effort output; skip extraction, use safe summary, or show no draft |
| `preflight` | 20 s; probe effort | Probe text/schema/tools; disable unsupported capability, do not silently offer it |
| `embed_query`, `embed_rows`, `embed_backfill`, `kb_query`, `kb_rows` | registry 60 s; no chat effort | Embedding timeout/caller limit; words on missing query vector, retry queued row work |

These are retry windows, not end-to-end latency promises. `prototype/api/modeldoor/registry.py:18` is the per-call source; no `side` alias. Role-play uses `turn` with its own prompt version. Plux defaults to 50K main/talk, 5K side and 6K role-play input, with a 12 s turn budget and 7 s cutoff for starting another round (`prototype/api/plux/calls.py:30`). Door output and timeout defaults by effort are 1,200/4,000/8,000 and 20/45/90 s (`prototype/api/config.py:172`). Those timeouts are not the Plux turn budget. E7 calls for at most two retries on 429 with backoff, within the deadline. Exact per-call input/output limits, measured deadlines and retry/effort compatibility are B-2d.3, not signed here.

## 7. Phase L entry points

Existing flags default off unless recorded otherwise. Names below are proposals where marked. Merge separately only with flag-off checks and receipts; release order is the product lead's call. F11 still governs timing until D022 is signed. The §6 T155 exception remains after the core gate.

| Item | Entry point and owning data | Owner and release check |
| --- | --- | --- |
| L.1 Board | Proposed `BOARD_COMMANDS`; typed commands with server answers, lints, repair and stock fallback; replay command/item IDs | Tech-2/frontend; browser never grades or writes evidence; invalid commands fall back |
| L.2 Proactive to-dos | Proposed `PROACTIVE_TODOS` and `/api/students/{sid}/todos`; seeds reference real goal/skill IDs, trigger/due/expiry, proposed/accepted/skipped/returned | Tech lead/product; idempotent triggers, no invented entities, no automatic accept |
| L.3 Talk and role-play | `PLUX_LANES_L`; T201 adds agent mode under `PLUX_AGENT_TOOLS`; local speech, typed fallback, End/12 student turns/15 min, no plan-write tools | Tech-3; cap, replay and code grading receipt; fallback lanes remain until cut-over |
| L.4 Studio | Proposed `STUDIO`; Arena to workspace, versioned artifact and engine-linked report card; Notebook reads IDs | Tech-2; E8 code recipe and agreement gate. No open rubric grants Proven without signed κ gate and engine application |
| L.5 Milestones | Proposed `MILESTONES` and student milestones read/write routes; typed due date, audit/edit history, semester/week/calendar links | Tech-2; replay edits and expiry, no proof change |
| L.6 Voice | Existing local service and speech API, gated config; audio never sent to the model door, typed fallback when down | Tech lead/tech-pm; confirm supported speech models, size and voice-on egress |
| L.7 Uploads | Proposed `NOTE_UPLOADS`; student-owned metadata/content, quarantine and source validation before indexing, retention and purge on reset | Tech-1/tech lead; reject unchecked sources; no raw papers or private data sent out; prove cleanup |
| L.8 Workers | Current Postgres jobs, one thread. Proposed flag expands to 4–8 job consumers, not autonomous agents; leases, retry limit, owner tables and audit | Tech lead; measure cap and isolation. Jobs use the same validators/ledger and cannot write plan, proof or sealed evals directly |
| L.9 Continuity | Proposed `CONTINUITY`; follow-up records and weekly arc through M6 | Tech lead/product; consent, once-only pickup, due order and Forget receipt |

## 8. Readiness gates

Under proposed D022, sign each part independently. Until then keep F11's release rule. Use PLAN §3 for commands and pass rules: backend, data, evals and frontend each need a receipt from the owner. Plux has the separate §4.9 gate. A signed backend part does not approve an untested feature flag, a new model provider or a scope change.
