# Backend build plan, 2 to 6 Dec

**Status at `efb2f428`, 3 December 2026.** Builds [ARCHITECTURE.md](ARCHITECTURE.md) on the decisions in
[DECISIONS.md](DECISIONS.md). For the tech lead to oversee the whole backend build: every task has one owner, its
files, what it waits on, and a check that says it is done. Owners are handles; the tech lead assigns, nobody is
messaged by an agent. Existing task ids (T0xx in `ops/tasks/`) are kept where a task already exists.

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
| L Guidance build | D022 proposal: work in parallel behind flags; F11 still governs release until signed, and T155 stays after the core gate | L.1–L.9; each item has a separate entry point | Flag-off parity, flag-on receipt and product lead release order |

## 2. Tasks

### Phase 0: land tonight's work (owner: tech lead)

| Id | Task | Files | Waits on | Done when |
| --- | --- | --- | --- | --- |
| B-0.1 | Re-run the full suite once memory allows (the last run was stopped for low memory) | — | — | `pytest prototype/api/tests` green; `evals.behaviour` 22/22; `evals.memory` gates pass |
| B-0.2 | Commit tonight's work in small commits: (a) the model-led conversation (last session's work), (b) README, `.env.example`, compose localhost, (c) start-up probe, (d) best credit limit, (e) memory on the turn, (f) guard classifier, (g) stemmed memory search and `evals/memory_switch`, (h) the two tool tests, (i) docs: report, DECISIONS, ARCHITECTURE, PLAN | as listed | B-0.1 | `git log` shows them; no `Co-Authored-By`; each ends `(tech lead)` |
| B-0.3 | T149 documents the 30 Nov decisions as carried in DECISIONS and the later changes on 6.4. The `04i` file is not on this base; PRD edits go to T182. | `docs/backend/` | — | Architecture separates signed design, current code and remaining work. |
| B-0.4 | Push 6.4 (every local commit, tonight's included) | — | B-0.2, **tech lead's yes** | `origin/wbs/6.4-unified-backend` = local |
| B-0.5 | Tell the team 6.4 is the base, and retarget the one-day plan's windows to it (tech lead, in person; agents don't message) | `ops/handoffs/` note | B-0.4 | Note on main says so; T042 "blocked until 6.4 is pushed" cleared |

### Phase 1: one base (2 Dec)

| Id | Task | Owner | Files | Waits on | Done when |
| --- | --- | --- | --- | --- | --- |
| B-1.1 | Merge `wbs/2.5-prototype-1-1` into 6.4. 75 backend files changed on both sides: keep 6.4's database, model door, memory and conversation code; take 2.5's engine fixes (`orchestrator.py`, `verify.py`, levers), cohort, research and the `reject_course` reason (T061) | tech lead with tech-pm | `prototype/api/*`, `experiments/*`, `evals/*` | B-0.4 | Merge gate §3.1. **2 Dec: merged as `codex/prd-v2-eval-stack` (which holds 2.5's work and the other codex branches) into 6.4, merge `4acbef08`; record and decisions in `merge-audit-codex-2026-12-02.md` and DECISIONS §6 (Merge-1 to Merge-7). Gate still open: B-1.6 to B-1.9** |
| B-1.2 | Bring in tech-3's evals commits (`9c1beab`: `evals/students`, `evals/cohort`) and `wbs/3.5-plux-evals` | tech-pm | `evals/` | B-1.1 | `python -m evals` runs |
| B-1.3 | Maintain endpoint contracts and reconcile with T161 and ARCHITECTURE §§2–4. | tech-pm (T054) | `docs/architecture/v2-contracts-2026-12-01.md` | B-1.1 | Contract names route, audience, request, reply and replay for every action. |
| B-1.4 | Retarget lane branches to 6.4: tech-1 (ground), tech-2 (engine2), tech-3 (plux) rebase or merge 6.4 into their lane | each lane owner | their paths | B-1.1 | Each lane's own tests green on top of 6.4 |
| B-1.5 | T153/Reset-1: one reset clears edits, course changes, user history, plans, chats and memories, then reloads seed. Course-change replay is separate. | Tech lead | `prototype/api/reset.py` | B-1.1 | Row counts and plan hash return to seed after edits, course change and chat; keep only migrations and seed assets as applicable. |
| B-1.6 | Merge tests: read the run of `prototype/api/tests` and `experiments/prototype_1_3/tests` on the merged code; fix failures on 6.4 (fast-forward only) | tech lead (the merging session) | as failures point | B-1.1 | Both suites green on 6.4 |
| B-1.7 | Merge evals in fake mode, no key spend: `evals.behaviour`, `evals.memory`, `evals.routing`, `evals.journey`, the egress test, the Adobe eight cases (T059); confirm no `.sqlite` file appears | tech lead | `evals/` | B-1.6 | All pass, or each failure has a fix or a DECISIONS row |
| B-1.8 | Reconcile what merged cleanly but is unread: hand-diff codex's `onboarding.py` against 6.4's blocked reply and `nearest_headroom`; run the codex tests now importing `prototype_1_3` (`test_levers_router`, `test_study_hours_edit`, `test_programme_goal_matrix`, `test_assessment_score_replay`, `test_goal_graphs_progress`) | tech lead | `prototype/api/onboarding.py`, those tests | B-1.6 | Diff read and noted; those tests green |
| B-1.9 | Vectors for the new codex seed rows: check `seed_data` vectors at `text-embedding-3-large@768` cover new and changed rows; list what's missing; embed only with the tech lead's yes (key spend) | tech lead (tech-1 for graph rows) | `seed_data/vectors/` | B-1.6 | No row without a vector, or the gap listed and approved |
| B-1.10 | **Done 2 Dec (DECISIONS §6 Merge-8, Merge-9): all four merged on `wbs/6.4-merge-codex-rest`, landing on the base after B-1.6; the learning-loop drafts' entry into the seed bank is still to build.** The codex branches not merged: decide `codex/prd-v2-learning-loop` (beyond its unreviewed drafts), `codex/prd-v2-source-intake`, `codex/prd-v2-delivery-tracker`, `codex/team-ops-branch-discovery`, each on its own | tech lead | — | B-1.7 | A DECISIONS row each |
| B-1.11 | Map all student, lab and eval routes to typed API/event contracts, query and replay paths (T161, ARCHITECTURE §§2–3). | Tech-pm and frontend owner | Backend OpenAPI, stream schemas, `prototype/web` | B-1.6 | Feature inventory agrees with T161 and route source; type check and action replay pass. |
| B-1.12 | Bind graph, bank, vector model and coverage, seed and loader into one release ID. | Tech-1 | Graph/bank manifests, `seed_data/` | B-1.9 | Loader rejects incompatible versions and unchecked drafts. |
| B-1.13 | Resolve O1/D009; keep running SQL/module schemas and retain Alembic meanwhile. | Tech lead/tech-pm | `kb/migrations/`, Alembic | B-1.5 | One signed chain, verified for clean install and upgrade, with reset unchanged. |
| B-1.14 | One fail-closed eval registry and bundle, separate deterministic checks and calibrated judges; sealed runner publishes only aggregates to lab. | Tech-pm | `evals/`, admin lab | B-1.7 | Missing suite fails; schema/version checks pass; held-out examples and rows never leave runner. |

### Phase 2: Plux and the core (2 to 4 Dec)

**2a. Plux v2 (tech-3 builds, tech lead signs) [N2]**

| Id | Task | Files | Waits on | Done when |
| --- | --- | --- | --- | --- |
| B-2a.1 | Candidate `/api/plux/turn` is on the base beside Professor. T201 adds a single tool agent behind `PLUX_AGENT_TOOLS`; flag-off lane path stays available. | `prototype/api/plux/router.py`, `agent.py` | B-1.4 | Both modes return valid SSE in fake mode; no forwarding until §3.2. |
| B-2a.2 | Keep guard and permission selection in code; replace the five-path dispatcher for typed messages with G-1. A–E remain eval cases. | `plux/guard.py`, `lanes.py`, `agent.py` | B-2a.1 | Guard and labelled intent cases pass; permissions never depend on model output. |
| B-2a.3 | Prove parity in fixed, learn, change and side use cases; taps stay code routes. | `plux/`, `evals/plux/` | B-2a.1 | Fixed facts match, Learn cites only returned passages, side resumes and cannot write. |
| B-2a.4 | The 6 ported tools (`propose_change`, `search_notes`, `remember`, `recall`, `show_cards`, `open_lesson`) with `04h` §3 schemas | `plux/tools.py` | B-2a.1 | Schema tests; untrusted turn has no write tools |
| B-2a.5 | The 6 new tools: `update_profile` (checked, read back, best valid option), `start_check`, `forget`, `ask_choice`, `start_modality` (mock only), `explain_path` (back path `gated`) | `plux/tools.py` | B-2a.4 | One test per tool, including its refusal |
| B-2a.6 | A3 prerequisite check built; Q8 enables by default (`CLAIM_CHECK=0` opts out). Finish one validator entry point and claims/lexicon review; current measured result is short of the bar. | `prototype/api/claims.py`, `plux/claims.py` | B-2a.1 | ≥95/100 caught and ≤2% false blocks; expose results without private text. |
| B-2a.7 | Replace the in-process Plux ledger with one Postgres transaction for turn rows, proposals, profile/check work, shared memory with provenance, recall metadata and jobs. Tech-3 and tech lead. | `plux/ledger.py`, `memory_store.py`, `forget.py` | B-2a.4 | Durable receipt only after commit; fallback leaves no rows; readback is student-scoped and Forget cascades. |
| B-2a.8 | Persona block (`persona/plux.md`, ≤600 tokens, versioned) and context blocks 2b skill map, 3b session goal | `persona/`, `context.py` | B-2a.1 | Context test shows block order and sizes |
| B-2a.9 | Adobe explanations (T058): change cards and the `blocked` reply name the rule and the best valid option | `plux/`, `explain.py` | B-2c.3 | 0 numbers not in the result; case 8 reply names rule and nearest |
| B-2a.10 | Cut-over: with tech lead sign-off, forward `/api/professor/turn` and `/api/professor/turn/stream` to Plux **running the one agent with tools (T201, `PLUX_AGENT_TOOLS` on; D2, 3 Dec), not the lanes (`PLUX_LANES_L` off, fallback only)**. | `main.py` | §3.2 | Web app works unchanged, stream and replay parity proven; rollback preserves Professor. |
| B-2a.11 | Compare flag-on/off permissions, loop ceilings and write sets; close side, off-record and untrusted `remember` gaps. | `plux/`, `evals/plux/` | B-2a.6, B-2a.7 | No write from excluded lanes or untrusted turns; at most four calls and five tool calls; no fabricated success receipt. |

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
| B-2c.4 | T043 gap: `mastered_skills` treats grade ≥0.7 as mastered; settle with the tech lead | engine | — | Decision row in DECISIONS §6 and a test |
| B-2c.5 | Proof-3 signs `confident_elo` at the middle setting. This base still shows D017 in `kt_engine.py`; tech-2 checks FP-1 to FP-9 and proves the active preset before marking done. | `experiments/prototype_1_3/kt_engine.py`, `settings.py` | — | Replay on same data with named preset; fall back to `d017` if false Proven exceeds 1%. |
| B-2c.6 | Unify tap, proposal, admin and evidence change receipts. | `main.py`, engine and verifier | B-2c.2 | Preview, verify, save and read back through audited plan version; Adobe eight invariants stay green. |
| B-2c.7 | Keep unknown/timeout distinct; type missing CGPA/rules and past-last-term results. | `app/planner/`, `onboarding.py` | B-2c.3 | Neither timeout nor missing data becomes false infeasible or an empty saved plan. |

**2d. Memory, context and the model door (tech lead)**

| Id | Task | Files | Waits on | Done when |
| --- | --- | --- | --- | --- |
| B-2d.1 | **Memory search: meaning + stemmed word match (DECISIONS N10, §6 2 Dec).** Steps 1a-2d below, in order | | | 2d done |
| B-2d.1a | **Done 2 Dec.** Commit stemmed word match and the offline test (B-0.2 g) | `memory_store.py`, `memory.py`, `evals/memory_switch/` | B-0.1 | Committed; the stemming test passes |
| B-2d.1b | **Done 3 Dec (V-T152).** Production calibration path exists. The repeatable duplicate sweep covers 0.65 (the deployed cut, B-2d.2f) and 0.70 to 0.98. | `evals/memory_switch/run.py` | 1a | Fake-mode runner works and sweep includes the shipped cut after B-2d.2f. |
| B-2d.1c | **Done 2 Dec:** floor 0.35, duplicate cut 0.65. Calibration run on the production model [N4; tell the tech lead before the key is used]. About 100 embeddings, under a cent | `.env.example` | 1b | `MEMORY_SIM_FLOOR` and `MEMORY_DUP_COS` written with the model key they were tuned on; numbers in the report |
| B-2d.1d | **Passed 2 Dec:** 0.975 (held-out 1.00) vs 0.51; same words 1.00; noise 0.63. Switch-on check on the production numbers: reworded + Hinglish recall ≥ 0.15 over today's word match, no drop on same-words messages, off-topic noise under 1 memory. Also report the gain over stemmed word match alone (local models: +0.07 to +0.10) | report | 1c | Pass, or **fallback: stemmed word match ships as the default and meaning match stays an option** (DECISIONS §6 row) |
| B-2d.2a | **Done 2 Dec:** all gates pass in both modes. `evals.memory` runs in both modes (`MEMORY_RETRIEVAL=fts` and `=hybrid`). Add the v2 §9 rows it lacks: fallback parity (timeout, no model), forget reaches vectors, dated near-duplicates | `evals/memory/` | 1d | Forget, privacy and poisoning stay 0 in both modes; new rows pass |
| B-2d.2b | **Done 2 Dec:** ranking +0.8 ms; embedding 0.68 s p50, so memory waits at most 150 ms (`MEMORY_WAIT_MS`), DECISIONS §6. Latency: extra p95 turn time from meaning match, cache cold | `evals/` or the lab | 1d | Under 150 ms (v2 §9), or a §6 row on what ships |
| B-2d.2c | Compose enables hybrid with floor 0.35, duplicate cut 0.65, wait 150 ms. Bare code uses `fts`, with uncalibrated hybrid thresholds unless configured. | `config.py`, `prototype/compose.yaml` | 2a, 2b | Startup and reset embed configured seed; late vector takes the words-only path. |
| B-2d.2d | Update architecture and plan for live Compose defaults; send remaining PRD drift to T182. | `docs/backend/` | 2c | Explain deployment versus bare defaults and separate the note timeout from the 150 ms memory wait. |
| B-2d.2e | **Done 3 Dec (V-T152).** Corpus: the `hindi` category of `evals/memory_switch/cases.py`, 12 probes (10 romanised, 2 Devanagari) over 3 personas, Q3 / branch `wbs/6.15-hindi-memory-set`. Measured on `text-embedding-3-large@768` through the door (Q6, 3 Dec): meaning + stemmed words (`hybrid_english`) recall 0.833, held-out 0.917; stemmed words alone 0.0 (no shared word); meaning only 0.5. **Decision (coordinator, from the data): no separate Hindi gate floor.** Twelve probes are too few to set one and the hybrid already clears 0.83. Hindi recall is reported on its own line in the `evals.memory_switch` output, split into romanised and Devanagari; the switch-on rule stays paraphrase + Hinglish. | `evals/memory_switch/cases.py`, `run.py` | — | Record the named corpus, measured result and gate/no-gate decision. Done: all three recorded here; test `test_memory_switch_eval.py`. |
| B-2d.3 | **Part done 3 Dec (Q4: low vs medium scored the same, table in `docs/backend/tune-table.md`); harder set built, not yet run (V-T152): `evals/t010/tricky_turns.py`, 20 turns, `tune --arm reply --set tricky`.** LiteLLM tune plan [N4]: per call type, effort and token cap; measure quality, latency, cost; set `LLM_EFFORT_BY_CALL`, caps, `EMBED_TIMEOUT_MS`; turn latency p50/p95 for the cut-over gate | `.env.example`, `docs/backend/` | B-2a.1 | A table per call type; budget spent ≤ $5 |
| B-2d.4 | **Done 3 Dec** in shared `context.py` (DECISIONS §6 3 Dec; `test_context_blocks.py`). Context blocks 6 (recalled past chat on "earlier / you said") and 7 (extra context by question type) | `context.py` | B-2a.8 | Tests: refer-back adds dated turns; Learn adds notes and past misses |
| B-2d.5 | **Done 3 Dec**: `professor.why_notes` through today's `retrieval_port` (`test_why_notes.py`). Plan and "why" answers can cite notes (R7) | `plux/`, `retrieval_port.py` | B-2b.2 | A why-answer shows a source |
| B-2d.6 | **Done 3 Dec (V-T152).** Session goal shared proposal/check built in `session_goal.py`; receipt: `test_session_goal_plux.py` posts to `/api/plux/turn` (agent on, fake model): a goal outside the plan or outside 5 to 180 minutes is refused and the code goal stays in block 3b; an inside one is taken. The model has no goal tool (D1), so a proposal enters through `page.session_goal_change` (`plux/agent_context.py`), the hook a later validator call uses. | `context.py`, `session_goal.py`, `plux/` | B-2a.6 | Proposed goal outside the plan or time bound is refused in the candidate route. |
| B-2d.7 | Loop-2 settles four calls, three tool rounds and five tool calls. Plux parity and a signed end-to-end deadline remain open. | `prototype/api/professor.py`, `evals/tool_rounds/` | B-2a.11 | Existing measurement is the design receipt; candidate matches the ceiling and meets accepted latency. |
| B-2d.2f | **Done 3 Dec (V-T152).** Include the deployed 0.65 duplicate cut in the sweep. `run.py` `DUP_COS` is 0.65 plus 0.70 to 0.98, and the run prints the 0.65 row (precision, recall) next to the model key. Test: `test_memory_switch_eval.py::test_the_sweep_includes_the_deployed_duplicate_cut`. The run on the real model is the coordinator's (a few cents). | `evals/memory_switch/run.py` | 1b | Repeatable receipt reports 0.65 on the named embedding model. |
| B-2d.8 | Check block budgets, output reserve, shrink order and refresh after commit in each candidate call, with real thread history. | `context.py`, `plux/agent_context.py` | B-2a.7 | Warm/cold and long-session budget checks, exact dated refer-back and no stale index after write. |
| B-2d.9 | Design and implement dated summary segments with source IDs and a safe fallback. | `context.py` | B-2d.8 | Eight headings and bounds; retain exact dates/promises; dropped source invalidates dependent content. |
| B-2d.10 | Sign memory types, writers, readers, TTLs, caps, checked skill IDs and consent rules. | `memory.py`, `memory_store.py` | B-2d.9 | Typed dates and TTLs; at most five checked skill IDs; sensitive facts still refused. |
| B-2d.11 | Close I-602: confirm a correction without serving the disputed number; respect locks, edits and pins. | `memory_store.py`, `plux/` | B-2a.7 | Pending conflict does not produce stale facts; an engine fact wins and is never overwritten by memory. |
| B-2d.12 | Fence rebuild/extraction jobs and close the two-hour to 30-minute off-record idle gap. | `forget.py`, `offrecord.py`, `evals/privacy/` | B-2a.7 | KNW-34/35 canaries across every enabled store; no resurrection or success before invalidation. |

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
| B-3.8 | Check voice-on egress, published API and shipped image size on both architectures. | tech-pm | Host port 8001; voice can fall back to text; all registered types pass egress and images fit under 5 GB. |

### Phase 4: submit (6 Dec)

| Id | Task | Owner | Done when |
| --- | --- | --- | --- |
| B-4.1 | `scripts/anonymity-check.sh` passes (history decision O5) | tech lead | Passes |
| B-4.2 | Submission snapshot from the base | tech-pm | Tag on the snapshot |
| B-4.3 | Push and merge to main | tech lead's yes | Done |

### Phase L: the guidance build (D022 proposed; F11 still in force)

In the plan as tasks since 2 Dec (tech lead), no longer "later". What is still open for each is in the last column;
the tech lead and product lead settle those before a task starts. The product lead orders the L items. None may break
the core gate: each lands behind its own flag or route until its done-when check is green.

**L. The deferred features**

| Id | Task | Already on 6.4 | Spec | Done when | Open |
| --- | --- | --- | --- | --- | --- |
| L.1 | Board command runtime and lints: the agent drives the Board with a fixed command set and component catalogue; focus tags move the pointer; lessons generated on demand | `show` tool (`copilot.py`), stock lesson scenes | `04b` A.1-A.7 | `04b` A.7 evals pass | Owner; frontend owner's part; whether lesson generation needs key spend |
| L.2 | Proactive to-dos: kinds, seed tables, pipeline, how students see them | `nudges.py` (code-timed chips, templates) is the base to grow | `04b` B.1-B.6 | `04b` B.6 evals pass | Owner; the new seed data (`04b` B.3) and who writes it |
| L.3 | Talk and role-play | `PLUX_LANES_L`; `PLUX_AGENT_TOOLS` adds agent modes (T201) | ARCHITECTURE §7, tech-3 | Talk rehearses before goal change; role-play ends on End, 12 turns or 15 min, without plan-write tools | Flag-off parity, replay and role caps |
| L.4 | Studio and open-answer marking in mock, viva and role-play | `open_marks.py` (code marks, model only gives feedback after, E8) | `03g`, `04i` §6, T039, T040 | Same answer, same score; weights tuned on 20-30 team-marked answers | Who marks the 20-30 answers; content packs (T040) |
| L.5 | Milestone scheduling: projects, internships, exam timelines as planner constraints | Milestones as hard-when-reachable constraints in `experiments/deterministic_engine/app/planner` (not the live engine) | DECISIONS N9 | A milestone moves the plan; an unreachable one is named with the reason | Port into `prototype_1_3` or keep separate; owner (tech-2) |
| L.6 | Local voice is in scope (Voice-1) | Local speech service and typed fallback | Tech lead and tech-pm | Both image architectures and voice-on egress/size gate | Final speech models and bundle |
| L.7 | Note uploads, outside core (F8) | `kb/migrations/015_uploads.sql` is schema evidence only | Tech-1 / tech lead | Flagged route, ownership, source checks, retention, indexing and reset; no raw egress | Product sign-off on exposure |
| L.8 | 4–8 job consumers, not tool agents | One worker thread (`jobs.py`) | F9, tech lead | Bounded leases and retries; same validator/ledger; no writes to plan, proof or sealed evals | Enable only after load and write isolation checks |
| L.9 | T155 consented follow-ups and weekly arc | M4/M6; shared lifecycle across Phase L | Tech lead and product lead | Dated due order, one pickup, first-open rebuild, cancellation and Forget receipts | After core gate per DECISIONS §6 |

Build IDs `B-L.1` through `B-L.9` map directly to L.1–L.9 and the owned entry points in ARCHITECTURE §7. For each: land behind its flag only with flag-off parity, publish flag-on tests and rollback steps, then ask the product lead for release order. Under D022 proposed, development can run in parallel with core; parallel work is not approval to enable it.

**G. The agent redesign (tech lead, 2 Dec; G-1, G-2, G-5, G-6, G-7 decided, G-3 and G-8 follow, G-4 settled by
the explore-then-converge rules)**

From the tech lead's review of the live turn on 2 Dec: the model is boxed in by build choices (word rules before the
model, a one-action four-sentence prompt, six turns of context, a tight tool loop), not by E1. E1 stays: code owns
every plan, number, rule and write; the validator and the ledger stay. Decisions in DECISIONS §6 (2 Dec, "Agent
redesign"); the table below is the current state.

| Id | Task | Replaces or changes | Done when | Open |
| --- | --- | --- | --- | --- |
| G-1 | **Decided.** One typed-message agent; taps stay code routes. A–E become use cases and eval tracks. T201 implements the candidate behind `PLUX_AGENT_TOOLS`. | ARCHITECTURE §4 and B-2a.1–3 | Behaviour, Adobe and five use-case tracks pass for the candidate | Latency/cost bar, write parity and cut-over. |
| G-2 | **Decided.** A real conversation: drop the "one action, at most 4 sentences" instruction and the word-rule routing in front of the model. The agent keeps talking with the student until the goal, or whatever action the student's message needs, is clear; only then does it act (check, propose, teach). No fixed turn count | `professor.CONVERSE_INSTRUCTION`, `professor.route`, the Plux prompt | Vague-goal, goal-switch and unclear-change scripts reach a clear goal or action without guessing and without a change made before it is clear | None |
| G-3 | Full context within E4's 50K. Flagged Plux builds shared blocks from a stand-in thread and caller history; durable history and habit readout are not wired. | `plux/agent_context.py`, `context.py` | Context test shows the blocks and sizes; E4 caps hold | B-2d.8 and G-5. |
| G-4 | **Settled by the explore-then-converge rules** (`docs/product/explore-converge.md` EXP-01 to EXP-15, FORK-01 to FORK-09; PRD v2 `02` §2.4b IVE-03 probe sprint and staged goal). A student may hold up to three open journeys, each Trial, Open, Leading, Committed or Stashed; committing is the **student's** deliberate act at a checkpoint (the Fork), never the agent's or code's (EXP-10); stashed journeys keep their history (EXP-04); the default stance follows the year (EXP-11 to EXP-14). The agent keeps per-thread state (which journeys are in play, what is still unclear, what the student claimed) so it knows what to ask next; code computes the Fork rows | New per-thread state; the engine's single `goal_id` (`schemas.StudentProfile`) | Journeys and the Fork exist on the engine; the agent never commits a goal itself; the simulator test of EXP §5.9 passes | **Not built:** the live engine holds one `goal_id`, so journeys, trial hands and the Fork are an engine task (tech-2) before the agent can use them |
| G-5 | **Decided: follow PRD v2 `03f`.** Habits (part 5) come from in-product events only (`p1_events`, `p1_sessions`): when they study, session length, regularity, help-seeking, kept for a rolling 4 weeks, never a label. A pattern is offered at the weekly reckoning as a fact plus an offer (KNW-25), for example said hours vs done hours. Emotions and energy shape that one reply only and are never stored (KNW-31); distress goes to human help and is never stored (PLX-06). Interest signals for the Fork (Pull, Pace) come from the same events | Memory gate (unchanged: it stays the gate for what the student *says*); new habit read-out over the events | A student who plans 8 h and does 12 gets the pattern offered at the weekly reckoning; nothing about mood is stored | **Not built:** the habit read-out and the KNW-25 weekly pattern |
| G-6 | **Covered by the engine; wire chat into it.** Claims are already priors, never proof: a verified course grade beats a self-declared level, which beats nothing (`kt_engine.init_skill`); onboarding checks a subject and turns the result into weighted credit for nearby topics (`diagnostic.claim_after_check`); only answers on the topic itself prove it. Missing is the chat side: "I'm in semester 5" or "I've done DP" in conversation goes through `update_profile` into `self_declared_skills` (and year or semester), re-plans with T7, and the agent offers a short check (`start_check`) | B-2a.5 (`update_profile`, `start_check`) | A claim said in chat moves the prior, re-plans, and never shows as Proven until answered | None |
| G-7 | **Decided: always talk a goal switch through first.** Code builds the comparison (what carries over, hours needed, the IVE case); the agent explains it, asks what is drawing the student to the new goal, and the change card comes only after. It asks about the reason in plain, respectful words (for example "What's pulling you toward this: something you tried, or something you've been hearing about?"), never "are your friends switching". When interest is ahead of the evidence, the probe sprint (IVE-03) is offered instead of a verdict; the student may always override, with its cost shown (IVE-05) | `professor.plan_request` (`change_goal` card in one turn) | IVE evals (`06` interest vs evidence: 11 of 11) pass; a goal-switch script never shows the card before the conversation | None |
| G-8 | Explain the plan: the forward part of `explain_path` now; the back path waits for G-EDGE (O6) | B-2a.5 | A why-answer names the engine's rule and cites the plan | None |

## 3. Gates

### 3.1 Merge gate (end of phase 1)

On the 6.4 base after B-1.1: `pytest prototype/api/tests` green; `evals.behaviour` code tier
all pass; `evals.journey` three goals pass; `evals.memory` gates pass; egress test passes; `docker compose up` from
clean starts and `/api/admin/status` shows the probe and no failed jobs.

### 3.2 Cut-over gate (Plux replaces the Professor)

ARCHITECTURE §4.9. Signed by the tech lead in DECISIONS §6. The candidate is the one agent with tools (T201, D2), measured with `PLUX_AGENT_TOOLS` on.

### 3.3 Submission gate

Merge gate plus: Adobe suite 8 cases pass; clean clone under 5 GB on a second machine; README and `.env.example` name
the tuned models; reset restores seed (B-1.5); anonymity check passes; key rotated.

### 3.4 Readiness receipts (proposed D022)

| Part | Owner and command | Pass rule |
| --- | --- | --- |
| Backend | Tech lead: `pytest prototype/api/tests` and `python -m evals.privacy` in fake mode | Core, reset/plan replay and privacy pass; Plux forwarding needs §3.2 separately. |
| Data | Tech-1: `pytest kb/tests` and the B-1.12 loader/manifest check | Graph, bank, seed and vector identities agree; no unvalidated item or broken source link. |
| Evals | Tech-pm: `python -m evals.behaviour`, `python -m evals.journey`, `python -m evals.memory` and B-1.14 bundle once built | Code bars and signed judge bars pass; sealed output aggregate-only; no missing required suite. |
| Frontend | Frontend owner: `npm run typecheck` in `prototype/web`; T161 route checks | Types, query and action replay pass with backend facts, no browser grading or planning. |
| Runtime (B-3.8) | Tech-pm: `docker compose config` in `prototype`, then both architecture builds, size check and voice-on `test_egress.py` | Clean boot and host port 8001, below 5 GB shipped images, zero unexpected destinations. |

Publish the SHA, flags, command, result and owner per receipt. These are checks for the lane owners, not runs performed by T149.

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
| 3 Dec | Candidate agent behind flag; shared context and hybrid memory on for the configured Compose deployment; check dated receipts. |
| 4 Dec | Review backend, data, eval and frontend receipts. Sign cut-over only after §3.2; keep F11 timing until D022 is signed. |
| 5 Dec | Clean clone, both architectures, README, key rotated, held-out numbers |
| 6 Dec | Submission gate; push with your yes |

## 5. Risks

| Risk | Sign | What we do |
| --- | --- | --- |
| The 2.5 → 6.4 merge takes more than a day (75 files on both sides) | Merge gate not green by 2 Dec 22:00 | Freeze 2.5; take only its engine fixes and evals; lanes rebase straight onto 6.4 |
| Plux misses the cut-over gate | Any required receipt missing or red | Keep the Professor student route, isolate candidate and record the failing gate. |
| Two owners touch the same file | `scripts/overlap-check.sh` | The path's stream owner decides (D007) |
| Real-model behaviour differs from fake mode | Tune plan shows failures | Fix in the tune plan's budget; no unapproved live runs |
| Memory or machine limits stop long test runs | A run is killed | Run focused suites per lane; full suite once per window |
| Notes stay thin (R1) | Answers say "no notes yet" often | Content work by teammates [N8]; the backend shows the gap honestly |
