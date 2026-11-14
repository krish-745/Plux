# What is built today, and how it fits the architecture (stream 5 notes, 2026-11-14)

A map of the code on `wbs/5.1-research` as it runs now, set against the architecture the team is working to. It records what exists, not what the team has agreed. Where a design choice is only tech-2's proposal, it says so. The agreed design lives in `ops/decisions/` (D009, D010, D011, D013, D015). The v1 architecture drafts are on `wbs/2.3-architecture-v1` (`docs/architecture/`), still proposals. The prototype's own design notes are in `experiments/prototype_1/README.md`.

Checked by running the suites on 2026-11-14:

| Suite | Command (repo root) | Result |
| --- | --- | --- |
| `app/` | `.venv/bin/python -m pytest -q tests` | 83 passed, 1 skipped |
| `engine/` | `.venv/bin/python -m pytest -q engine/tests` | 23 passed (8 need the pulled graph and students) |
| `experiments/prototype_1/` | `.venv/bin/python -m pytest -q experiments/prototype_1/tests` | 199 passed |
| `experiments/kg/` | `.venv/bin/python -m pytest -q experiments/kg/tests` | 23 passed |

## 0. The complete pipeline, target and today

The target is D009's five layers inside one FastAPI app (`app/`), over one Postgres 16. The LLM proposes, code checks, the student decides. Streams meet only at three records (Evidence, Change, Fact) and an append-only `events` table.

```mermaid
flowchart TB
  subgraph OFF["Offline build (streams 3, 4): never at runtime"]
    SRC[sources, registry, OCR] --> KGJ[reviewed kg JSON in git]
    KGJ --> LOAD[kb/build: load into Postgres]
  end
  LOAD --> PG[("One Postgres 16 (stream 7)<br/>graph: plain tables + recursive SQL (D013)<br/>pgvector + FTS, student store,<br/>Evidence, Change, Fact, events")]
  UI[Next.js: Desk, Plan, Board, You, Fork, Admin (D011)] --> API[FastAPI app/]
  API --> TURN[Professor turn (stream 6)<br/>guard, route, context, handler, validate, reply]
  API --> ENG[Engine (stream 5, no LLM)<br/>check, plan, next_step, diagnose,<br/>update_mastery, adapt, forecast]
  TURN --> GW[LiteLLM gateway app/llm<br/>the only way out, to the provider]
  TURN --> ENG
  ENG --> PG
  TURN --> PG
  PG --> WRK[Workers (5, 6, 7)<br/>evidence to mastery to adapt,<br/>session_end to memory, kb_changed to re-check]
  WRK --> ENG
  EV[Eval (stream 2): simulator, gold sets, events.yaml] -.gates every merge.-> API
  TR[Langfuse (D015): off unless keys set] -.traces.-> API
```

**Where each box stands on this branch** (stream 5's part is the Engine and the Workers' adaptation logic):

| Box | Target | On this branch today |
| --- | --- | --- |
| Offline build | `kb/` build package, reviewed `kg/` JSON | Not here. Stream 4 owns it; `experiments/kg/` only pulls its graph |
| Store | Postgres 16, plain tables, recursive SQL (D013 replaced D005's AGE) | `app/` runs SQLite by default; the prototype keeps JSON blobs in SQLite. Neither is Postgres yet |
| API and frontend | FastAPI routes; Next.js (D011) | `GET /health` only; no frontend here |
| Professor turn | stream 6's seven steps | Not here. `app/llm/` parses goals and writes explanations only |
| LiteLLM gateway | one gateway at `app/llm/` (T008) | `app/llm/client.py`; `kb/` has a second wrapper still to merge |
| Engine | pure functions from D010 | `engine/` (contracts, stub-level) plus `app/planner` and `app/validator` (plan, check) |
| Workers | poll `events`, run adaptation | `experiments/prototype_1/` runs the adaptation loop in-process, no event bus |
| Eval | stream 2's harness | Imports `engine/` only (section 6) |
| Tracing | Langfuse, off by default (D015; T016, T017) | Not on this branch; the tracing branches are pending |

**How one student's loop would run end to end, using today's parts.** Free text to plan: `app/pipeline.py:personalise`. Plan to the next step: `engine.next_step`. Evidence in, belief and plan out: `prototype_1` (`Buddy.process_event`). A plan is accepted only after an independent check: `app.validator` for the baseline, `prototype_1/verify.py` for the adaptation loop. These parts are not wired into one call chain, and the D010 `update_mastery` and `adapt` signatures are not built.

## 1. The four pieces

There are four separate code bases. They do not call each other, except where the table says so.

```mermaid
flowchart LR
  subgraph APP["app/ : baseline Personalise pipeline"]
    A1[parse goal and rules] --> A2[CP-SAT planner]
    A2 --> A3[independent validator]
    A3 --> A4[plan store + explanation]
  end
  subgraph ENG["engine/ : D010 contracts"]
    E1[card_state roll-up]
    E2[diagnose]
    E3[next_step]
    E4[check]
  end
  subgraph P1["experiments/prototype_1/ : adaptation pipeline"]
    P[event -> belief -> trigger -> re-plan -> verify -> diff]
  end
  subgraph KG["experiments/kg/ : graph variants"]
    K[pull stream 4 graph, build seeded variants]
  end
  E4 -. imports validator .-> A3
  K -. micro layer .-> P
```

| Piece | Job | Status |
| --- | --- | --- |
| `app/` | Turns a goal and rules into a validated multi-term plan, with an explanation | Works on the CLI; no HTTP API yet |
| `engine/` | Pure functions for the D010 contracts: card state, diagnose, next step, check | Stub-level, on sample data |
| `experiments/prototype_1/` | The adaptation loop: evidence in, belief update, triggers T1 to T7, plan change out | Works end to end on a mock seed |
| `experiments/kg/` | Pulls stream 4's graph and builds seeded variants for tests | Works; three variants |

Links that exist (the table above shows the target; these are the real imports): `engine/check.py` delegates to `app.validator.check.validate`, so `engine` depends on `app`. `prototype_1` can load the micro layer of a real graph through `graph.micro_layer_from_kg()`. Nothing else is shared.

## 2. `app/` : the baseline pipeline

```mermaid
flowchart TD
  U[free text: goal and rules] --> PG[parse_goal<br/>closed-world guard, LLM or keywords]
  PG --> PR[parse_rules]
  PR --> REQ[PlanRequest]
  REQ --> BP[build_problem<br/>prune with recorded reasons]
  BP --> SOLVE[solve: CP-SAT<br/>1 worker, seed 0]
  SOLVE -->|infeasible| EXPL[explain: minimal conflict<br/>QuickXPlain + verified repairs]
  SOLVE -->|plan| VAL[validate_plan<br/>independent re-check]
  VAL -->|violation| REJ[PlanRejected, nothing written]
  VAL -->|ok| SAVE[plan + plan_item rows]
  SAVE --> NARR[explain_plan<br/>LLM text must pass check_text, else template]
  EXPL --> NARR2[explain_infeasibility]
  NARR --> CW[assert_closed_world]
  NARR2 --> CW
```

Entry point: `app/pipeline.py:personalise`. There is no HTTP route besides `GET /health` (`app/main.py`). `app/api/` and `app/admin/` are empty packages.

| Module | What it does |
| --- | --- |
| `config.py`, `db.py` | Env-only settings; SQLite by default; FK pragma on |
| `models.py`, `seed.py`, alembic `0001` | 23 tables, CSV seed load, `init`, `reset` |
| `graph/store.py` | In-memory NetworkX graph from the database |
| `student_state.py` | Recomputes skill state from evidence (mastery at 0.7 or more is "mastered"; claims are capped at 0.3) |
| `llm/client.py` | One provider path through LiteLLM; `get_llm()` returns `None` when `LLM_MODEL` is unset, so the keyword fallbacks run. `FakeLLM` for tests |
| `llm/parse.py`, `llm/schemas.py` | Text to `GoalSpec` and `RuleSpec`, enum-checked against the graph; one retry; refuses course codes outside the catalogue |
| `planner/problem.py` | Snapshot of the student and catalogue; prunes courses and records why |
| `planner/model.py` | The CP-SAT model; each relaxable rule sits behind an enforcement literal |
| `planner/solve.py` | Solve and extract; deterministic (single worker, fixed seed) |
| `planner/conflicts.py` | Minimal conflict set when a request is impossible |
| `validator/check.py` | Re-checks a plan from the data alone. A test forbids importing the planner, the graph or OR-Tools |
| `service.py` | `create_plan`, `load_plan`, `replan`, `plan_diff` |
| `tagging.py` | Offline only: shortlist, LLM pick, write `course_skill` tags |

The 23 tables, by group:
- **Curriculum:** `skill`, `skill_prereq`, `question`, `question_skill`, `course`, `course_prereq`, `course_skill`, `module`, `module_skill`, `resource`, `resource_skill`, `goal`, `goal_skill`, `milestone`.
- **Rules and time:** `rule`, `calendar`, `timeslot`, `offering`.
- **Student:** `student`, `evidence`, `skill_state`.
- **Plans:** `plan` (versioned, with parent, content hash and diff), `plan_item`.

Gaps in `app/` (from the code):
- `replan()` has no caller outside tests.
- `question` and `question_skill` are seeded but no module reads them.
- The `conflicts.py` docstring mentions a "Phase 8" LLM layer; that layer exists, so the line is stale.
- `tagging.llm_pick` keeps picks sorted by skill id, not by confidence (`tagging.py:111-131`). If more than the cap come back, the kept ones are alphabetical.

## 3. `engine/` : the D010 contracts

Pure functions, no LLM, no store. The contracts run on sample data (`engine/data/cards.sample.json`: 23 cards, 15 of them one-leaf and 8 graph-backed; `graph.sample.json`) and, since 2026-11-13, on stream 4's real CSE graph with two of stream 2's students (`engine/tests/test_real_graph.py`, skipped unless the graph and students are pulled). Card ids still differ from the harness's, so the card map stays a stub until stream 4 owns it.

| Function | File | Rule |
| --- | --- | --- |
| `card_state(card, evidence, review_due)` | `cards.py` | Rolls leaf evidence up to a card. Only evidence on the card's own leaves counts. The latest assessed record per leaf decides pass or fail. Proof: no evidence is `not_started`; only claims or weak evidence is `you_said_so`; bar met with no failing leaf is `proven` (or `review_due`); else `practising`. Default bar: at least 2 distinct strong passes, one of them unseen and done alone |
| `readiness(cmap, journey, states)` | `cards.py` | Weighted share of a journey: states score 0, 0.1, 0.4, 1.0 or 0.7; core cards weigh 3, support 2, stretch 0 |
| `diagnose(card, answers, bank, mode)` | `diagnose.py` | Elo-style update (K 0.4, hint credit 0.5). Limits: test-out 3, placement 3, gaps 12 questions. Stops on `proven`, `clear`, `limit` or `bank_empty` |
| `next_step(student, minutes, cmap)` | `next_step.py` | Order: under 5 minutes is none; review due (capped at 10 minutes); the lead journey's next core card; a struggling card among the target and its ancestors; else the deepest unstarted prerequisite |
| `check(plan, req, facts)` | `check.py` | Delegates to `app.validator.check.validate` |

Known finding (tech-pm, M-07): on a one-leaf card the gaps stop rule ("every leaf seen twice and 4 questions asked") always fires at 4, so the diagnosis is within 0.15 of the truth in 37% of runs. That is input for experiment A3, not a verdict.

The `next_step` order follows D009. The PRD's HOME-09 puts a sprint deadline first. The two are unreconciled (open question).

## 4. `experiments/prototype_1/` : the adaptation pipeline

An experiment that supplies candidates and baselines for T010 (A1, A4, A6, R1). It is not the product engine.

### 4.1 The loop

```mermaid
flowchart TD
  EV[EvidenceEvent] --> NORM[normalizer<br/>y_eff, weight, completion-only]
  NORM --> LOG[(evidence_log)]
  NORM --> KT[kt_engine.update_skill<br/>Beta buckets + HMM + gates]
  KT --> ST[(student_skill_state cache)]
  ST --> TRG[triggers<br/>T1 to T4 from state change]
  CMD[commands T5, T6, T7] --> TRG
  TRG -->|micro: T1 T2 T3| MIC[micro: RA4KT or baseline,<br/>bundles, T3 holds, week]
  TRG -->|macro: T4 T5 T6 T7| MAC[macro: CP-SAT over remaining semesters,<br/>MUS for impossible requests]
  MIC --> COMP[compose one plan]
  MAC --> COMP
  COMP --> VER[verify_plan<br/>independent of solver and OR-Tools]
  VER -->|fail| INV[PlanInvalid, never saved]
  VER -->|pass| DELTA[PlanDelta]
  DELTA --> SAVE[(plan_versions)]
  DELTA --> NAR[narrate: template, or LLM for the prose only]
```

`orchestrator.Buddy` is the single entry: `initial_plan`, `process_event`, `choose_option`, `reject_course`, `request_placement`, `change_goal`, and admin edit, rule change, add course and reset. One compose step builds every plan, so a live event, an admin edit and a replay give the same plan. A plan is saved only when it changes.

### 4.2 Modules

| File | Job |
| --- | --- |
| `schemas.py` | Pydantic contracts: `EvidenceEvent`, `SkillKTState`, `StudentProfile`, `Calibration`, `PlanDelta` |
| `stats.py` | logit, sigmoid, Beta pdf, incomplete beta, `beta_ppf` (standard library only) |
| `kt_engine.py` | Priors, single-event update, forgetting, dual gate (P(L) 0.85 and N 3, plus a lower bound of 0.70), `calibrate()` |
| `normalizer.py` | Signal weights: diagnostic quiz 1.2, exercise 1.8, project 3.3, final exam 5.0; penalties for attempts and time; rapid guesses down-weighted |
| `triggers.py` | Priority T7, T6, T5, T2, T3, T1, T4. T2 fires on 2 misses below 0.50 or P(L) under 0.60. T4 needs 4 results and under 20% chance of reaching the goal level |
| `micro.py` | RA4KT (spec A) and TSPP, a plain baseline, bundles, T3 checks and holds, the weekly plan |
| `macro.py` | CP-SAT over remaining semesters; every rule is a named group; minimal conflicts by deletion filter; closest valid plan |
| `divergence.py` | T4 options A (close the gap) and B (change goal), with evidence and cost |
| `coverage.py` | The coverage boundary: `full`, `unreviewed`, `partial`, `none` |
| `rules.py` | Admin-changeable rules: `max_credits_per_sem` (8), `t3_unlock` (`routine`) |
| `graph.py` | 4-layer graph, mock seed, `micro_layer_from_kg()` |
| `event_store.py` | SQLite log, cache, replay, admin edit, reset, plan versions |
| `verify.py` | Independent plan check |
| `ordinance.py` | The ordinance's credit and contact-hour caps as numbers with clause cites (28 credits and 32 contact hours a semester, 8.4(b)); ordinance credits equal the graph's (7.1), so no conversion; also `standing()`, the CPI warning of 12.1(a) |
| `kt_variants.py`, `kt_bench.py` | Six alternative belief updates (V1 to V6) and a benchmark, for A1 and A2. `app/student_state.py` stays the baseline |
| `realdata.py`, `real_run.py`, `course_alias.py` | Real graph and students in, closed loop out (section 6b) |
| `narrate.py` | Explanation; the coverage and T4 sentences are written in code and not sent to the model |

### 4.3 The seven triggers

| Code | Fires when | Layer |
| --- | --- | --- |
| T1 `FAST_FORWARD_SKIP` | Proficiency is demonstrated on a topic | micro |
| T2 `MICRO_STRUGGLE` | Repeated misses or P(L) under 0.60 | micro |
| T3 `COMPLETED_UNVERIFIED` | A passed course or completed module is not yet proven | micro |
| T4 `INTEREST_EVIDENCE_DIVERGENCE` | The goal topic looks out of reach after 4 results | macro |
| T5 `STUDENT_OVERRIDE` | The student rejects a course or asks for a placement | macro |
| T6 `GOAL_SWITCH` | The student changes goal | macro |
| T7 `ADMIN_EDIT` | An admin edits an earlier event, then state is replayed | macro |

### 4.4 Storage

```mermaid
erDiagram
  students ||--o{ evidence_log : "has"
  students ||--o{ student_skill_state : "has"
  students ||--o{ plan_versions : "has"
  students { text student_id PK
             text profile_json }
  evidence_log { int event_id PK
                 text student_id
                 text payload_json }
  student_skill_state { text student_id PK
                        text skill_id PK
                        text state_json }
  plan_versions { text student_id PK
                  int version PK
                  text trigger
                  int trigger_event_id
                  text plan_json
                  text delta_json }
  admin_log { int id PK
              text action
              text payload_json }
```

- The catalogue (topics, prerequisites, courses, goals) is read-only to students.
- The **evidence log is the source of truth**; `student_skill_state` is a cache that `replay()` rebuilds with a frozen `Calibration`.
- Onboarding claims seed the priors once and never enter the log.
- Gaps: JSON blobs in SQLite rather than columns; no migrations (the target is Postgres, D013, with one Alembic chain owned by stream 7); forgetting is applied only when an event arrives.

### 4.5 Proposals that are not decisions

- `t3_unlock = routine` is tech-2's proposal. Awaiting a yes from the tech lead.
- Gating every topic on its prerequisites would change what a week means; not built.
- RA4KT matches the plain baseline except when the target is already close (one scenario, a default β_link of 2.0). A4 should sweep it.

### 4.6 Not built

Milestone planning; strengths mapped to electives; conformal widths from a seed cohort; SIMILAR_SUBSTITUTE edges (loaded, unused); a real item bank (the mock has one quiz item per topic, so a three-item check repeats it); Postgres; an HTTP API; the D010 signatures (`update_mastery`, `adapt`); a live LLM run.

## 5. `experiments/kg/` : graph variants

- `pull.sh [ref]` copies stream 4's `kg/` (default `origin/wbs/4.2-me-graph`; graphs land in `base/cs/`) into the git-ignored `base/` and records the commit.
- `kglib.py` loads, saves and validates a graph (ids, edge types, cycles, leaf-only `requires`, weight sums).
- `python -m experiments.kg.build <variant> [--program cse|aids] [--seed N] [--set k=v]` writes `out/<program>/<variant>-<params>-s<seed>/graph.json` and a manifest. It exits 1 if the variant adds validation errors.
- Variants: `identity` (control), `no_prereqs` (drop `requires` edges at a rate), `noisy_tags` (retarget `tests` edges at a rate).
- Graph defects found (for tech-1, no task filed): 7 CSE and 35 AIDS questions are tagged to skills missing from the programme's graph; 14 AIDS nodes come from a course not in its course list.

## 6. How the harness meets this code

Stream 2's harness (`python -m evals` on `wbs/2.2-harness`) imports `engine/` from a checkout through `ENGINE_PATH`. It loads only `engine.types` and `engine.diagnose`, to avoid the database libraries that `engine/__init__.py` pulls in. It does not touch `app/` or `prototype_1` yet. sim-1 has no prerequisite links and no leaf-level truth, so graph-backed cards and the graph-aware A3 strategy cannot be scored (the answer to tech-pm is drafted in the session, not yet sent).

## 6b. Real data in the prototype

`experiments/prototype_1/realdata.py` and `real_run.py` feed stream 4's graph (1,586 topics, 61 courses) and stream 2's 63 students through the loop in section 4. Results, limits and the choices that are this code's own are in the prototype README, "Real data".

## 7. Open threads

| Item | Where |
| --- | --- |
| Which CP-SAT is "R1's planner": `app/planner` (T010 means this) or `prototype_1/macro.py` | T010 R1 |
| The harness students have no course catalogue the planner can read | R1 inputs |
| `next_step` order: D009 vs HOME-09 | open question, both PS leads |
| The two LLM arms of R1 need a key, a model and a call budget | the user |
| `engine` imports `app.validator` (and SQLAlchemy) for `check` | design question for tech-2 |
| D009 and D010 are still `proposed`; D013 (Postgres, no AGE) and D015 (tracing) are agreed. Stream 5 code must not depend on AGE or Cypher | tech lead, product lead |
| `engine` and `prototype_1` carry two belief models (`app/student_state.py` max-ratchet, `kt_engine`); A1 picks one | T010 A1 |
| Half credits in the plan schema (T014) | tech-3 |
