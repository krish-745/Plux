# Backend build plan, 2 to 6 Dec

**Version 1.1, 3 Dec 2026 (tech lead).** Builds [ARCHITECTURE.md](ARCHITECTURE.md) on the decisions in
[DECISIONS.md](DECISIONS.md). For the tech lead to oversee the whole backend build: every task has one owner, its
files, what it waits on, and a check that says it is done. Owners are handles; the tech lead assigns, nobody is
messaged by an agent. Existing task ids (T0xx in `ops/tasks/`) are kept where a task already exists. Parts freeze by readiness, not by date (DECISIONS §6 D022-1; gates in ARCHITECTURE §14).

## 0. How to read and run this

- **Task ids** `B-<phase>.<n>`. A task is done only when its "Done when" check runs green on the 6.4 base, not on a
  side branch.
- **Merges** into `wbs/6.4-unified-backend` happen at three windows a day: 12:00, 17:00, 22:00 IST. The tech lead (or
  tech-pm, with the tech lead's yes) merges. Every window ends with the base green: `pytest`, `evals.behaviour`,
  `evals.journey`, egress test.
- **Pushes** need the tech lead's yes each time [E18].
- **Fake mode first.** Tests and evals run with `LLM_FAKE=1`. Real-model runs only inside the approved spends [N4].
- **Stop rule.** If the base is red at a window, nothing new merges until it is green again.

## 1. The phases

| Phase | When | Goal | Gate to leave it |
| --- | --- | --- | --- |
| 0 Land | 1 Dec night to 2 Dec 12:00 | Tonight's work committed and tested; 6.4 announced as the base | B-0 all done |
| 1 One base | 2 Dec | 2.5 and the lanes merged into 6.4; one running build | Merge gate (§3.1) |
| 2 Plux and the core | 2 to 4 Dec | Plux v2 on the base; retrieval, engine, memory, door items | Cut-over gate (ARCHITECTURE §4.9) by 4 Dec 17:00 |
| 3 Freeze and harden | 4 Dec 22:00 to 5 Dec | No new features; clean clone; docs; key rotation | Submission gate (§3.3) |
| 4 Submit | 6 Dec | Snapshot, anonymity, push with the tech lead's yes | Submitted |
| L Guidance build (in the plan since 2 Dec) | In parallel with the core, each item on its own branch behind its own flag, off by default (D022-1); it merges after the core gate is green, with the tech lead's yes | Board, to-dos, talk and role-play, Studio, milestones, voice, note uploads, workers, plus the agent redesign (G-1 to G-7) | Each task's own done-when; the product lead orders the L items |

## 2. Tasks

### Phase 0: land tonight's work (owner: tech lead)

| Id | Task | Files | Waits on | Done when |
| --- | --- | --- | --- | --- |
| B-0.1 | Re-run the full suite once memory allows (the last run was stopped for low memory) | — | — | `pytest prototype/api/tests` green; `evals.behaviour` 22/22; `evals.memory` gates pass |
| B-0.2 | Commit tonight's work in small commits: (a) the model-led conversation (last session's work), (b) README, `.env.example`, compose localhost, (c) start-up probe, (d) best credit limit, (e) memory on the turn, (f) guard classifier, (g) stemmed memory search and `evals/memory_switch`, (h) the two tool tests, (i) docs: report, DECISIONS, ARCHITECTURE, PLAN | as listed | B-0.1 | `git log` shows them; no `Co-Authored-By`; each ends `(tech lead)` |
| B-0.3 | Bring the 30 Nov decisions onto 6.4: `04i-endterm-agent-memory-context.md` and the `04` / `04e` §9 edits from `67c563f0` | `docs/prd_v2/` | — | The file is on 6.4; `04e` §9 shows "superseded" |
| B-0.4 | Push 6.4 (every local commit, tonight's included) | — | B-0.2, **tech lead's yes** | `origin/wbs/6.4-unified-backend` = local |
| B-0.5 | Tell the team 6.4 is the base, and retarget the one-day plan's windows to it (tech lead, in person; agents don't message) | `ops/handoffs/` note | B-0.4 | Note on main says so; T042 "blocked until 6.4 is pushed" cleared |

### Phase 1: one base (2 Dec)

| Id | Task | Owner | Files | Waits on | Done when |
| --- | --- | --- | --- | --- | --- |
| B-1.1 | Merge `wbs/2.5-prototype-1-1` into 6.4. 75 backend files changed on both sides: keep 6.4's database, model door, memory and conversation code; take 2.5's engine fixes (`orchestrator.py`, `verify.py`, levers), cohort, research and the `reject_course` reason (T061) | tech lead with tech-pm | `prototype/api/*`, `experiments/*`, `evals/*` | B-0.4 | Merge gate §3.1. **2 Dec: merged as `codex/prd-v2-eval-stack` (which holds 2.5's work and the other codex branches) into 6.4, merge `4acbef08`; record and decisions in `merge-audit-codex-2026-12-02.md` and DECISIONS §6 (Merge-1 to Merge-7). Gate still open: B-1.6 to B-1.9** |
| B-1.2 | Bring in tech-3's evals commits (`9c1beab`: `evals/students`, `evals/cohort`) and `wbs/3.5-plux-evals` | tech-pm | `evals/` | B-1.1 | `python -m evals` runs |
| B-1.3 | Contract file onto 6.4: `docs/architecture/v2-contracts-2026-12-01.md` (endpoints), with ARCHITECTURE §4.8 routes added | tech-pm (T054) | `docs/architecture/` | B-1.1 | File on 6.4; each lane names its endpoints in it |
| B-1.4 | Retarget lane branches to 6.4: tech-1 (ground), tech-2 (engine2), tech-3 (plux) rebase or merge 6.4 into their lane | each lane owner | their paths | B-1.1 | Each lane's own tests green on top of 6.4 |
| B-1.5 | **Reset-1 replaces this (DECISIONS §6).** One reset returns the whole system to the seed: `engine`, `llm`, `p1_*` (`p1_course_changes` included), `p2_*`, Plux tables, uploads, admin edits, bank history, memory seed. **T153 is built on `wbs/6.9-one-reset` (3 commits), not merged: finish the regression runs, then merge** | tech lead | `db.py`, `engine.py`, `modeldoor/store.py`, `reset.py`, `main.reset` | B-1.1 | A test resets after admin edits, a course change and a chat, then shows row counts and a plan hash equal to a fresh seed |
| B-1.6 | Merge tests: read the run of `prototype/api/tests` and `experiments/prototype_1_3/tests` on the merged code; fix failures on 6.4 (fast-forward only) | tech lead (the merging session) | as failures point | B-1.1 | Both suites green on 6.4 |
| B-1.7 | Merge evals in fake mode, no key spend: `evals.behaviour`, `evals.memory`, `evals.routing`, `evals.journey`, the egress test, the Adobe eight cases (T059); confirm no `.sqlite` file appears | tech lead | `evals/` | B-1.6 | All pass, or each failure has a fix or a DECISIONS row |
| B-1.8 | Reconcile what merged cleanly but is unread: hand-diff codex's `onboarding.py` against 6.4's blocked reply and `nearest_headroom`; run the codex tests now importing `prototype_1_3` (`test_levers_router`, `test_study_hours_edit`, `test_programme_goal_matrix`, `test_assessment_score_replay`, `test_goal_graphs_progress`) | tech lead | `prototype/api/onboarding.py`, those tests | B-1.6 | Diff read and noted; those tests green |
| B-1.9 | Vectors for the new codex seed rows: check `seed_data` vectors at `text-embedding-3-large@768` cover new and changed rows; list what's missing; embed only with the tech lead's yes (key spend) | tech lead (tech-1 for graph rows) | `seed_data/vectors/` | B-1.6 | No row without a vector, or the gap listed and approved |
| B-1.10 | **Done 2 Dec (DECISIONS §6 Merge-8, Merge-9): all four merged on `wbs/6.4-merge-codex-rest`, landing on the base after B-1.6; the learning-loop drafts' entry into the seed bank is still to build.** The codex branches not merged: decide `codex/prd-v2-learning-loop` (beyond its unreviewed drafts), `codex/prd-v2-source-intake`, `codex/prd-v2-delivery-tracker`, `codex/team-ops-branch-discovery`, each on its own | tech lead | — | B-1.7 | A DECISIONS row each |
| B-1.11 | ARCHITECTURE §2 and §7 list the routes the merge added (quant and gate mocks, outside checks, levels, loop, levers, engine2, livesim, ground); type-check `prototype/web` once `node_modules` exist | tech lead; frontend owner for the type check | `docs/backend/ARCHITECTURE.md`, `prototype/web` | B-1.6 | Doc matches `main.py`; type check clean |

### Phase 2: Plux and the core (2 to 4 Dec)

**2a. Plux v2 (tech-3 builds, tech lead signs) [N2]**

| Id | Task | Files | Waits on | Done when |
| --- | --- | --- | --- | --- |
| B-2a.1 | Plux skeleton on the base: `plux/turn.py` runs guard → lane → fixed routes → ground → context → loop → validate → ledger, reusing 6.4 modules as libraries (no copies) | `prototype/api/plux/` | B-1.4 | `POST /api/plux/turn` answers in fake mode; `evals.plux` code tier runs |
| B-2a.2 | **Replaced by G-1 (DECISIONS §6 Turn-1): there is no path picker.** The guard is `plux/guard.py` and the lane is chosen by code in `plux/lanes.py` (built). The five use cases are eval tracks (T197) | `plux/` | B-2a.1 | The five tracks pass through the one agent; the guard tests pass against Plux; no routing model call |
| B-2a.3 | **Replaced by G-1:** the old paths A, B, C and E are the agent's use cases, run by the tool loop. Taps stay code routes | `plux/agent.py`, `plux/tools.py` | B-2a.1 | `evals.behaviour` a01-a03 pass via Plux; learning answers cite only returned passages |
| B-2a.4 | The 6 ported tools (`propose_change`, `search_notes`, `remember`, `recall`, `show_cards`, `open_lesson`) with `04h` §3 schemas | `plux/tools.py` | B-2a.1 | Schema tests; untrusted turn has no write tools |
| B-2a.5 | The 6 new tools: `update_profile` (checked, read back, best valid option), `start_check`, `forget`, `ask_choice`, `start_modality` (mock only), `explain_path` (back path `gated`) | `plux/tools.py` | B-2a.4 | One test per tool, including its refusal |
| B-2a.6 | **Claim check built 3 Dec (Claim-1): `prototype/api/claims.py`, 20 tests, `evals.claims` recall 0.77 and wrong-block 0.018, off until `CLAIM_CHECK=1`.** Left: one entry point `plux/validate.check(kind, output, facts)` over `_bad`, `stream.py`, `plux/claims.py`, tool-argument checks, the memory gate, the summary form check and `session_goal.check` (that file does not exist yet); every result counted | `plux/validate.py` | B-2a.1 | The claim bar (95 caught, 2% false-block) on real model text; the lab shows each result |
| B-2a.7 | The ledger: a turn's writes (turn rows, tool writes, proposals, memory, jobs) in one transaction | `plux/ledger.py` | B-2a.4 | Test: a failure mid-turn leaves no rows |
| B-2a.8 | Persona block (`persona/plux.md`, ≤600 tokens, versioned) and context blocks 2b skill map, 3b session goal | `persona/`, `context.py` | B-2a.1 | Context test shows block order and sizes |
| B-2a.9 | Adobe explanations (T058): change cards and the `blocked` reply name the rule and the best valid option | `plux/`, `explain.py` | B-2c.3 | 0 numbers not in the result; case 8 reply names rule and nearest |
| B-2a.10 | Cut-over: `/api/professor/turn` and `/turn/stream` forward to Plux; the Professor module retired from the turn | `main.py` | Cut-over gate | Web app works unchanged; gate signed by the tech lead |
| B-2a.11 | `plux/claims.py` calls `prototype/api/claims.py` for prerequisites and keeps its numbers check, so one claim module exists (Claim-1) | `plux/claims.py` | B-2a.6 | One prerequisite check; `evals.plux` claim suite and `evals.claims` both pass | tech-3 |

**2b. Retrieval (tech-1)**

| Id | Task | Files | Waits on | Done when |
| --- | --- | --- | --- | --- |
| B-2b.1 | `ground()` on the base (T051), with `retrieval_events` | `kb/src/kb/`, migration 018 | B-1.4 | Returns within the wait with the embedder off; fallback reasons logged |
| B-2b.2 | `retrieval_port.py` becomes a wrapper over `ground()`; reading panel, side answers and `search_notes` share it | `prototype/api/retrieval_port.py` | B-2b.1 | `evals.retrieval_port` holds 72/86 hits@3 or better; no new leak |
| B-2b.3 | One embedding wait (`EMBED_TIMEOUT_MS`) for both sides [F3]; one message vector per turn | `config.py`, `vectors.py`, `kb` | B-2b.1 | Lab shows one embed call per turn |
| B-2b.4 | Data for Adobe cases (T057): offering semesters, rule and minor rows (T033 owner [O3]), goal graphs, bank trust | `seed_data/`, `kg/` | O3 | Queries return data or "not published" |
| B-2b.5 | Fix "World cup01" (no summary) and re-check the one known leak | `seed_data/` | — | `evals.retrieval_port` leak count 0 |

**2c. Engine and plans (tech-2)**

| Id | Task | Files | Waits on | Done when |
| --- | --- | --- | --- | --- |
| B-2c.1 | engine2 in shadow on the base (T052), off by default, admin lab only | `prototype/api/engine2/` | B-1.4 | Same input same output on 150; no student surface reads `p2_*` |
| B-2c.2 | Levers for Adobe cases 1, 2, 4-7 (T056), nearer-exam sprint (T060) | `experiments/prototype_1_3/`, `app/planner/levers.py` | B-1.1 | Eight cases pass the five invariants |
| B-2c.3 | Best valid option for every impossible request, as one `blocked` shape (04h §2): hours, credits (done 1 Dec), electives, CGPA floor, goals | `engine.py`, `onboarding.py`, `tools.py` | B-1.1 | Test per kind: rule named, nearest offered, nothing changed |
| B-2c.4 | **Decided 3 Dec (Grade-1): a grade of 0.7 or more is a prior, not mastery.** `mastered_skills` stops counting it; the planner may skip easy ground and run a quick check; the skill is Proven only by answers (T133) | engine | — | A test: a transcript grade of 0.9 produces no Proven skill and a quick check |
| B-2c.5 | **Decided 3 Dec (Proof-3): middle setting goes live; steps FP-1 to FP-9 in `plan-flexible-proof-2026-12-03.md`.** **Flexible proof rule (Proof-2):** add an uncertainty-aware `proof_rule` value (Proven when the low end of the score's confidence range clears the bar, plus 2 different questions and a latest answer that isn't wrong); compare it with `d017` and `d019` in the simulator on several seeds, consistent and erratic learners; port to the engine behind the switch; switch the preset only after the gate | `experiments/prototype_1_3/kt_engine.py`, `settings.py` | — | Simulator table (topics proven, false Proven, checks to proof); preset switched only if false Proven stays at `d017`'s level |

**2d. Memory, context and the model door (tech lead)**

| Id | Task | Files | Waits on | Done when |
| --- | --- | --- | --- | --- |
| B-2d.1 | **Memory search: meaning + stemmed word match (DECISIONS N10, §6 2 Dec).** Steps 1a-2d below, in order | | | 2d done |
| B-2d.1a | **Done 2 Dec.** Commit stemmed word match and the offline test (B-0.2 g) | `memory_store.py`, `memory.py`, `evals/memory_switch/` | B-0.1 | Committed; the stemming test passes |
| B-2d.1b | **Done 2 Dec** (plus a held-out score). Add `--door` to `evals.memory_switch`: embed through the model door on `text-embedding-3-large@768`. Widen the sweeps: floor 0.20 to 0.80, duplicate cut 0.70 to 0.95 (the local models' clean cuts sat below the v2 §9 range) | `evals/memory_switch/run.py` | 1a | Runs with the fake model; no key spent yet |
| B-2d.1c | **Done 2 Dec:** floor 0.35, duplicate cut 0.65. Calibration run on the production model [N4; tell the tech lead before the key is used]. About 100 embeddings, under a cent | `.env.example` | 1b | `MEMORY_SIM_FLOOR` and `MEMORY_DUP_COS` written with the model key they were tuned on; numbers in the report |
| B-2d.1d | **Passed 2 Dec:** 0.975 (held-out 1.00) vs 0.51; same words 1.00; noise 0.63. Switch-on check on the production numbers: reworded + Hinglish recall ≥ 0.15 over today's word match, no drop on same-words messages, off-topic noise under 1 memory. Also report the gain over stemmed word match alone (local models: +0.07 to +0.10) | report | 1c | Pass, or **fallback: stemmed word match ships as the default and meaning match stays an option** (DECISIONS §6 row) |
| B-2d.2a | **Done 2 Dec:** all gates pass in both modes. `evals.memory` runs in both modes (`MEMORY_RETRIEVAL=fts` and `=hybrid`). Add the v2 §9 rows it lacks: fallback parity (timeout, no model), forget reaches vectors, dated near-duplicates | `evals/memory/` | 1d | Forget, privacy and poisoning stay 0 in both modes; new rows pass |
| B-2d.2b | **Done 2 Dec:** ranking +0.8 ms; embedding 0.68 s p50, so memory waits at most 150 ms (`MEMORY_WAIT_MS`), DECISIONS §6. Latency: extra p95 turn time from meaning match, cache cold | `evals/` or the lab | 1d | Under 150 ms (v2 §9), or a §6 row on what ships |
| B-2d.2c | **On 2 Dec** in compose and `.env.example` (the code default stays `fts`, so tests and a bare run need no model). Turn it on: `MEMORY_RETRIEVAL=hybrid` default in `config.py`, compose and `.env.example` | `config.py`, compose, `.env.example` | 2a, 2b | Clean `docker compose up` embeds the seeded memories at start; reset re-embeds; a turn records `retrieval_mode=hybrid` |
| B-2d.2d | **Done 2 Dec.** Docs follow: report, ARCHITECTURE memory row, v2 §10 settings table | `docs/` | 2c | Values and mode match the code |
| B-2d.2e | **Open (tech lead):** a harder test set. The held-out half is done (2 Dec); 10 fully-Hindi messages (today 9 of 10 Hinglish ones carry an English keyword). About 2 hours, no key | `evals/memory_switch/cases.py` | — | Decide yes or no; if yes, before 1c |
| B-2d.3 | LiteLLM tune plan [N4]: per call type, effort and token cap; measure quality, latency, cost; set `LLM_EFFORT_BY_CALL`, caps, `EMBED_TIMEOUT_MS`; turn latency p50/p95 for the cut-over gate | `.env.example`, `docs/backend/` | B-2a.1 | A table per call type; budget spent ≤ $5 |
| B-2d.4 | **Done 3 Dec** in shared `context.py` (DECISIONS §6 3 Dec; `test_context_blocks.py`). Context blocks 6 (recalled past chat on "earlier / you said") and 7 (extra context by question type) | `context.py` | B-2a.8 | Tests: refer-back adds dated turns; Learn adds notes and past misses |
| B-2d.5 | **Done 3 Dec**: `professor.why_notes` through today's `retrieval_port` (`test_why_notes.py`). Plan and "why" answers can cite notes (R7) | `plux/`, `retrieval_port.py` | B-2b.2 | A why-answer shows a source |
| B-2d.6 | **Done 3 Dec**: `session_goal.py`; `plux/validate` calls its `check` (`test_context_blocks.py`). Session goal: code proposes from the next plan step, model adjusts, validator checks | `context.py`, `plux/validate.py` | B-2a.6 | Test: a goal pointing outside the plan is refused |
| B-2d.7 | **Done 3 Dec (DECISIONS §6 Loop-2): 4 calls stay.** **Tool rounds by measurement (Loop-1):** run the eval turns (behaviour, journey, Adobe eight, plan changes) on the real model with the ceiling raised for the run only; record model calls, tool calls, repeats, time and cost per turn; then set the ceiling and decide on a time budget and repeat guard. Key spend capped at $3, inside N4 | `prototype/api/professor.py`, `evals/tool_rounds/` | B-1.6 | A table per turn kind (mean, p95, max, loops, time, cost) and a §6 row with the number |
| B-2d.8 | **Time limits on Plux (Lat-1).** Add `first_sentence_ms` to the Plux trace; measure first-sentence p50 and p95 and turn p95 per turn kind inside the tune plan; apply the 2% rule for plan changes (12 s to 20 s, env only) | `plux/agent.py`, `evals/` | B-2a.1, B-2d.3 | First sentence p50 under 2 s and p95 under 4 s; chat turn p95 under 8 s; a table per turn kind |
| B-2d.9 | **Summary chunks (Sum-1):** each fold becomes one chunk with its source turn ids; block 4 carries the newest, block 6 reaches older ones; Forget rebuilds or drops a chunk; the fallback summary passes the form check | `context.py`, `forget.py` | B-2d.4 | A chunk's turns forgotten leaves no trace of them in any chunk; a refer-back finds a fact from an older chunk; canary 0 |
| B-2d.10 | A `roleplay` row in the call registry (never cached, no student effort), so role play stops borrowing `turn` | `modeldoor/registry.py`, `plux/calls.py` | — | The door accepts `roleplay`; `test_lanes_l` passes |

**2e. Evals and integration (tech-pm)**

| Id | Task | Files | Waits on | Done when |
| --- | --- | --- | --- | --- |
| B-2e.1 | Adobe eight-case suite and admin presets (T059), on the base | `evals/`, `lab_plan.html` | B-2c.2 | Prints pass / fail / blocked per case; repeatable |
| B-2e.2 | Egress test for every call type (embeddings, course-change draft), not one flow | `prototype/api/tests/test_egress.py` | B-1.1 | 0 outside hosts |
| B-2e.3 | Blocking evals at every window: pytest, behaviour, journey, egress, Adobe suite | CI or `scripts/` | B-1.1 | One command prints the green line |
| B-2e.4 | E2 no-creep and E3 forget evals (T055) | `evals/` | B-1.1 | 0 bait facts; 0 canary hits (3×3) |

### Phase 3: freeze and harden (4 Dec 22:00 to 5 Dec)

| Id | Task | Owner | Done when |
| --- | --- | --- | --- |
| B-3.1 | Clean clone on a second machine: `docker compose up`, timed; `docker images` total; web image builds (fix the onnxruntime problem) | tech-pm | Under 5 GB; time written in the README |
| B-3.2 | amd64 and arm64 builds | tech-pm | Both build and start |
| B-3.3 | LiteLLM pinned by hash; `requirements.lock` checked | tech-pm | Build fails on a changed wheel |
| B-3.4 | README: run steps, data guide, the tuned models, ports, no login on admin (local demo), where data lives, reset | tech lead | `/humanizer` pass; matches `.env.example` |
| B-3.5 | Rotate the OpenRouter key [O9]; `.env` never committed | tech lead | Old key revoked |
| B-3.6 | Held-out run of the evals; final numbers into the report | tech-pm | Numbers in `docs/backend/` |
| B-3.7 | Update D009 or record O1's answer | tech lead | Row in DECISIONS §6 |

### Phase 4: submit (6 Dec)

| Id | Task | Owner | Done when |
| --- | --- | --- | --- |
| B-4.1 | `scripts/anonymity-check.sh` passes (history decision O5) | tech lead | Passes |
| B-4.2 | Submission snapshot from the base | tech-pm | Tag on the snapshot |
| B-4.3 | Push and merge to main | tech lead's yes | Done |

### Phase L: the guidance build [N3, N9, E14; DECISIONS §6, 2 Dec]

In the plan as tasks since 2 Dec (tech lead), no longer "later". What is still open for each is in the last column;
the tech lead and product lead settle those before a task starts. The product lead orders the L items. None may break
the core gate: each lands behind its own flag or route until its done-when check is green.

**L. The deferred features**

| Id | Task | Already on 6.4 | Spec | Done when | Open |
| --- | --- | --- | --- | --- | --- |
| L.1 | Board command runtime and lints: the agent drives the Board with a fixed command set and component catalogue; focus tags move the pointer; lessons generated on demand | `show` tool (`copilot.py`), stock lesson scenes | `04b` A.1-A.7 | `04b` A.7 evals pass | Owner; frontend owner's part; whether lesson generation needs key spend |
| L.2 | Proactive to-dos: kinds, seed tables, pipeline, how students see them | `nudges.py` (code-timed chips, templates) is the base to grow | `04b` B.1-B.6 | `04b` B.6 evals pass | Owner; the new seed data (`04b` B.3) and who writes it |
| L.3 | Talk and role-play lanes (or tools, see G-1): talk is the front door for a student with no goal; role-play plays a character inside a mock or viva | Mock tests (`mock.py`, `gate_mock.py`, `quant_mock.py`) | `04c` lanes table (AGT-01) | Talk sets a goal through `update_profile`; role-play ends on End, 12 turns or 15 min; no write tools in role-play | Whether these stay lanes or become tools under G-1; caps are [untested] |
| L.4 | Studio and open-answer marking in mock, viva and role-play | `open_marks.py` (code marks, model only gives feedback after, E8) | `03g`, `04i` §6, T039, T040 | Same answer, same score; weights tuned on 20-30 team-marked answers | Who marks the 20-30 answers; content packs (T040) |
| L.5 | Milestone scheduling: projects, internships, exam timelines as planner constraints | Milestones as hard-when-reachable constraints in `experiments/deterministic_engine/app/planner` (not the live engine) | DECISIONS N9 | A milestone moves the plan; an unreachable one is named with the reason | Port into `prototype_1_3` or keep separate; owner (tech-2) |
| L.6 | Voice | `speech/`, `voice/` (deferred, untouched) | E14 | Tech lead's own plan when voice returns | Whether voice is in this build at all |
| L.7 | Student note uploads | — | `notes-and-course-pipeline-plan.md` (outside the repo) | Upload, check, tag to skills, searchable | Product lead (F8); OCR and the privacy rule (T004) |
| L.8 | 4-8 job workers and a pool | One worker thread (`jobs.py`) | F9 | Load test shows no queue | Only if a load test shows a queue |

**G. The agent redesign (tech lead, 2 Dec; G-1, G-2, G-5, G-6, G-7 decided, G-3 and G-8 follow, G-4 settled by
the explore-then-converge rules)**

From the tech lead's review of the live turn on 2 Dec: the model is boxed in by build choices (word rules before the
model, a one-action four-sentence prompt, six turns of context, a tight tool loop), not by E1. E1 stays: code owns
every plan, number, rule and write; the validator and the ledger stay. Decisions in DECISIONS §6 (2 Dec, "Agent
redesign"); the table below is the current state.

| Id | Task | Replaces or changes | Done when | Open |
| --- | --- | --- | --- | --- |
| G-1 | **Decided.** One agent for every typed message: taps stay code routes (path A); every typed message goes to one agent with the tools. Teach, explain the plan, check and propose changes, quiz, remember, mock, talk and role-play are tools or add-on instructions, not paths. The five paths become **use cases of the agent and its eval tracks** (tap, fixed question, learn, change or unclear, side talk), each with its own cases | ARCHITECTURE §4.1-4.2 (paths B to E), PLAN B-2a.2, B-2a.3; tech-3's router and lanes | `evals.behaviour`, the Adobe suite and the five use-case tracks pass through the one agent | The latency and cost bar per message (one model call per typed message); tech-3's work moves from router to tools; the routing eval becomes the five tracks |
| G-2 | **Decided.** A real conversation: drop the "one action, at most 4 sentences" instruction and the word-rule routing in front of the model. The agent keeps talking with the student until the goal, or whatever action the student's message needs, is clear; only then does it act (check, propose, teach). No fixed turn count | `professor.CONVERSE_INSTRUCTION`, `professor.route`, the Plux prompt | Vague-goal, goal-switch and unclear-change scripts reach a clear goal or action without guessing and without a change made before it is clear | None |
| G-3 | Full context: the whole session (within E4's 50K), the profile, plan, memories and habits, instead of 6 turns and 10 memory lines | `professor.base_context`, `context.py` | Context test shows the blocks and sizes; E4 caps hold | None beyond E4 |
| G-4 | **Settled by the explore-then-converge rules** (`docs/product/explore-converge.md` EXP-01 to EXP-15, FORK-01 to FORK-09; PRD v2 `02` §2.4b IVE-03 probe sprint and staged goal). A student may hold up to three open journeys, each Trial, Open, Leading, Committed or Stashed; committing is the **student's** deliberate act at a checkpoint (the Fork), never the agent's or code's (EXP-10); stashed journeys keep their history (EXP-04); the default stance follows the year (EXP-11 to EXP-14). The agent keeps per-thread state (which journeys are in play, what is still unclear, what the student claimed) so it knows what to ask next; code computes the Fork rows | New per-thread state; the engine's single `goal_id` (`schemas.StudentProfile`) | Journeys and the Fork exist on the engine; the agent never commits a goal itself; the simulator test of EXP §5.9 passes | **Not built:** the live engine holds one `goal_id`, so journeys, trial hands and the Fork are an engine task (tech-2) before the agent can use them |
| G-5 | **Decided: follow PRD v2 `03f`.** Habits (part 5) come from in-product events only (`p1_events`, `p1_sessions`): when they study, session length, regularity, help-seeking, kept for a rolling 4 weeks, never a label. A pattern is offered at the weekly reckoning as a fact plus an offer (KNW-25), for example said hours vs done hours. Emotions and energy shape that one reply only and are never stored (KNW-31); distress goes to human help and is never stored (PLX-06). Interest signals for the Fork (Pull, Pace) come from the same events | Memory gate (unchanged: it stays the gate for what the student *says*); new habit read-out over the events | A student who plans 8 h and does 12 gets the pattern offered at the weekly reckoning; nothing about mood is stored | **Not built:** the habit read-out and the KNW-25 weekly pattern |
| G-6 | **Covered by the engine; wire chat into it.** Claims are already priors, never proof: a verified course grade beats a self-declared level, which beats nothing (`kt_engine.init_skill`); onboarding checks a subject and turns the result into weighted credit for nearby topics (`diagnostic.claim_after_check`); only answers on the topic itself prove it. Missing is the chat side: "I'm in semester 5" or "I've done DP" in conversation goes through `update_profile` into `self_declared_skills` (and year or semester), re-plans with T7, and the agent offers a short check (`start_check`) | B-2a.5 (`update_profile`, `start_check`) | A claim said in chat moves the prior, re-plans, and never shows as Proven until answered | None |
| G-7 | **Decided: always talk a goal switch through first.** Code builds the comparison (what carries over, hours needed, the IVE case); the agent explains it, asks what is drawing the student to the new goal, and the change card comes only after. It asks about the reason in plain, respectful words (for example "What's pulling you toward this: something you tried, or something you've been hearing about?"), never "are your friends switching". When interest is ahead of the evidence, the probe sprint (IVE-03) is offered instead of a verdict; the student may always override, with its cost shown (IVE-05) | `professor.plan_request` (`change_goal` card in one turn) | IVE evals (`06` interest vs evidence: 11 of 11) pass; a goal-switch script never shows the card before the conversation | None |
| G-8 | Explain the plan: the forward part of `explain_path` now; the back path waits for G-EDGE (O6) | B-2a.5 | A why-answer names the engine's rule and cites the plan | None |

## 3. Gates

### 3.1 Merge gate (end of phase 1)

On the 6.4 base after B-1.1: `pytest prototype/api/tests` green (known failures: none); `evals.behaviour` code tier
all pass; `evals.journey` three goals pass; `evals.memory` gates pass; egress test passes; `docker compose up` from
clean starts and `/api/admin/status` shows the probe and no failed jobs.

### 3.2 Cut-over gate (Plux replaces the Professor)

ARCHITECTURE §4.9. Signed by the tech lead in DECISIONS §6.

### 3.3 Submission gate

Merge gate plus: Adobe suite 8 cases pass; clean clone under 5 GB on a second machine; README and `.env.example` name
the tuned models; reset restores seed (B-1.5); anonymity check passes; key rotated.
### 3.4 Gates by part (D022-1)

The parts freeze one at a time. Owners, commands and pass rules are in ARCHITECTURE §14; the Plux cut-over (§3.2) is a sub-gate of Backend. If the cut-over gate is not green by 4 Dec 12:00 the tech lead signs a §6 row (open, DECISIONS O10); the default in §5 is to ship the Professor and keep Plux behind its route.


## 4. Oversight: what the tech lead checks

**At each window (12:00, 17:00, 22:00)**
1. The green line (B-2e.3) on the base. Red → stop merging, find the owner.
2. Tasks due today: done-when check run, or a written reason.
3. `/api/admin/status`: degraded counts and failed jobs not growing.
4. Spend so far against N4 (calibration under a cent, tune plan ≤ $5).

**Daily, by evening**
| Day | Must be true |
| --- | --- |
| 2 Dec | B-0 done; 6.4 pushed with your yes; B-1.1 merged and merge gate green; lanes on 6.4 |
| 3 Dec | Plux skeleton, guard, lanes, fixed routes, 6 ported tools on the base; `ground()` wrapper in; engine2 shadow in; calibration done and hybrid memory on |
| 4 Dec | 12 tools, validator module, ledger; Adobe suite green; tune plan done; cut-over gate signed by 17:00; feature freeze 22:00 |
| 5 Dec | Clean clone, both architectures, README, key rotated, held-out numbers |
| 6 Dec | Submission gate; push with your yes |

## 5. Risks

| Risk | Sign | What we do |
| --- | --- | --- |
| The 2.5 → 6.4 merge takes more than a day (75 files on both sides) | Merge gate not green by 2 Dec 22:00 | Freeze 2.5; take only its engine fixes and evals; lanes rebase straight onto 6.4 |
| Plux misses the cut-over gate | Gate red at 4 Dec 12:00 | Ship the Professor (it passes today's evals); Plux stays behind its route; DECISIONS §6 row |
| Two owners touch the same file | `scripts/overlap-check.sh` | The path's stream owner decides (D007) |
| Real-model behaviour differs from fake mode | Tune plan shows failures | Fix in the tune plan's budget; no unapproved live runs |
| Memory or machine limits stop long test runs | A run is killed | Run focused suites per lane; full suite once per window |
| Notes stay thin (R1) | Answers say "no notes yet" often | Content work by teammates [N8]; the backend shows the gap honestly |
