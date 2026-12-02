# Funda: the full pipeline in detail (personalisation, mastery, adaptation)

Stream 5 (tech-2) reference, written 2026-11-14 on `wbs/5.1-research` and updated 2026-11-15 to the code at `9942153` and knowledge graph `fa769de`. It describes the whole chain from a student's words to a validated, explained, adapting plan: every method, every number, who decides what, what is built, and what is only proposed.

**How to read the labels.** `BUILT` runs on this branch with tests. `PROTOTYPE` runs in `experiments/prototype_1_3/` and is a candidate for T010, not the product engine. `AGREED` is a dated decision in `ops/decisions/`. `PROPOSED` is a draft nobody has said yes to (D009 and D010 are still in this state). `NOT BUILT` is a gap. Where this file and a decision disagree, the decision wins and the drift should be flagged. Sources for every claim are listed in section 17.

This file lives in `experiments/prototype_1_3/` and not in `docs/` because it is over the 40 KB limit for `docs/` (`scripts/context-budget.sh`). Read it by section; do not load it whole. The short version is `docs/reading/implemented_architecture.md`. For the adaptation loop alone, checked line by line against the code, read `ADAPTIVITY_ARCHITECTURE.md` in this folder (formulas, the switches, the topic state machine, known gaps). For data counts and run results, `PROTOTYPE_FULL.md`. Sections 1 to 5, 7, 10 to 13 are unchanged from 14 Nov except where marked.

---

## 0. What changed since 14 Nov

| Area | Then | Now (15 Nov) | Section |
| --- | --- | --- | --- |
| Knowledge graph | `1d32a5d`: 1,586 leaf topics | `fa769de`: 1,583 leaf topics, the three-level view (`levels.json`, D018 proposed), 448 external skills, 8,183 resources, founder and design graphs. External skill files are now `x_l1_*.json` and `realdata.load_external` reads both names | 3.1, 9 |
| Rule sets | one set of rules | three presets: `baseline`, `d017` (proof by two passes and Elo, wheel-spin struggle, review ladder, re-plan once per block) and `i502` (adds a stricter failed-review rule, fresh review questions, wheel-spin per current course). `baseline` is still the default everywhere | 6.2a, 8.2 |
| Belief | V0 to V6 | V7 floor decay added; the demo runner (`full_run.py`) uses it, the others use V0 | 6.5 |
| The week | topics for the goal | the current semester's courses first (60% of the week), then the goal; lessons are note + exercise + questions until 65% active; checks are up to three separate quick questions | 8.3 |
| Semester plan | credits, prerequisites, mutex | plus every compulsory course in its own semester, exactly one course per elective slot, and a relaxation order when rules cannot all be met; a compulsory course can never be rejected out of the plan | 8.4 |
| Explanations | template or LLM, no timeout | LLM calls time out at 10 s and are capped per run; any course code, topic id or number not in the facts sends the text back to the template | 8.8 |
| Tests | 199 in `prototype_1` | 247 | 16 |

Open items that matter for anyone using the new rules are in section 14 (items 13 to 17) and in section 15 of `ADAPTIVITY_ARCHITECTURE.md`.

---

## 1. The idea in one page

Funda is a personalised learning buddy. A student states a goal, Funda finds what they already prove they know, builds a plan that obeys the institute's rules, shows one next step at a time, and changes the plan when evidence says it should.

Three rules shape everything (`docs/product.md` principle 3, D009):

1. **The LLM proposes, code checks, the student decides.** A model reads free text into a fixed schema, picks tags offline from a shortlist, and puts facts into words. It never decides what is feasible, valid or true about a student.
2. **Proof over claims.** A student's claim ("I know arrays") is weak evidence, capped, and never makes a skill Proven.
3. **Every plan is checked twice.** A solver builds it, a separate validator that shares no code with the solver re-checks it, and an invalid plan is never stored or shown.

The loop the student sees is **Plan, Do, Prove, Adapt**.

```
 free text goal + rules
        │  parse (LLM or keywords, closed-world guard)
        ▼
  PlanRequest ──► build_problem (prune, record reasons) ──► CP-SAT solve ──► validator ──► stored plan v1 ──► explanation
                                                              │ infeasible
                                                              ▼
                                                  minimal conflict + verified repairs
        evidence (quiz, exercise, project, exam, claim, completion)
        │  normalise ──► knowledge tracing (Beta buckets + HMM) ──► gates (routine, proficiency)
        ▼
  triggers T1..T7 ──► micro re-plan (RA4KT / baseline, T3 holds, week) or macro re-plan (CP-SAT) ──► verify ──► PlanDelta ──► plan v2 ──► explanation
        │
        ▼
  card roll-up (leaf evidence ──► card proof state ──► journey readiness) ──► next_step (one thing to do now)
```

---

## 2. Architecture (D009, with D011, D013, D015)

### 2.1 The five layers

| Layer | Owner | Runs | Does |
| --- | --- | --- | --- |
| Offline build | streams 3, 4 | Before shipping; again on admin edits | Raw files to catalogue, rules, reviewed `kg/*.json`, question bank, retrieval index. Never at runtime |
| Store | stream 7 | Always | One Postgres 16. Graph in plain tables with recursive SQL (D013 replaced D005's Apache AGE). pgvector and full-text search sit next to it |
| Professor turn | stream 6 | Each student message or Board action | The only place a student's words reach an LLM: guard, route, context, handler, validate, reply, emit events |
| Engine | stream 5 | Called by the turn and the workers | Pure functions, no LLM. Same state in, same result out |
| Workers | streams 5, 6, 7 | Background, on events | Evidence to mastery to adaptation; session end to memory; `kb_changed` to plan re-check |
| Eval | stream 2 | Every merge and nightly | Simulator, gold sets, `evals/events.yaml`, plan validity checks |

All three backend boxes are modules of **one FastAPI app** (`app/` is the runtime; `kb/` is the offline build package and never ships in the runtime image). The frontend is Next.js, App Router, TypeScript, standalone output, no outbound calls (D011).

### 2.2 The seams

Streams meet only at three records and one table. No stream writes another stream's tables.

| Record | Written by | Read by |
| --- | --- | --- |
| **Evidence** | Engine (`record_evidence`), after a check is graded | Mastery, adaptation, the You screen |
| **Change** | Engine (`adapt`); the Professor only through `propose_change` | Desk, Plan, change cards |
| **Fact** | Professor turn (memory), after validation; constraints are read back to the student | Context assembly, planner |
| **events** | Anyone, append-only | Workers |

Events: `evidence_recorded`, `mastery_changed`, `goal_changed`, `constraint_added`, `hours_changed`, `grade_entered`, `step_skipped`, `session_ended`, `exam_near`, `kb_changed`, `review_due`. The full list with expected changes is `evals/events.yaml` (T005, stream 2).

### 2.3 Engine function slots (D009 section 4)

The names are fixed. Each EXP slot ships its default until T010 reports; swapping a strategy changes no signature.

| Function | Strategy |
| --- | --- |
| `check(plan)` | Fixed: pure code; the independent validator is the reference |
| `plan(student)` | **EXP R1**. Default: CP-SAT over pruned candidates, minimal conflict sets, verified repairs |
| `next_step(student, minutes)` | Fixed rule order: review due, struggling prerequisite, lead journey's next core card |
| `diagnose(card)` / test-out | **EXP A3**. Default: Elo-adaptive |
| `update_mastery(evidence)` | **EXP A1**. Default: the PRD bar, gated by a mastery probability |
| `schedule_review(card)` | **EXP A2**. Default: FSRS-style |
| `adapt(event)` | **EXP A4**. Default: rule-triggered local patch, then `check` |
| `struggle(student, card)` | **EXP A6**. Default: the PRD 8.5 protocol |
| `forecast(student)` / `fork(student)` | Monte Carlo over the mastery model |

### 2.4 Reconciliations the tech lead called (D009 section 6)

Postgres is the store of record (the engine may hold a NetworkX snapshot as a read cache, reloaded at start-up and on `kb_changed`). One migration chain, Alembic, owned by stream 7. One LLM gateway at `app/llm/` (stream 6, T008). `app/` is the runtime, `kb/` is the build package. The score-threshold mastery stays as the interim `update_mastery` until A1 reports. Stream 4 owns the tagging pipeline.

### 2.5 Tracing (D015, AGREED)

Langfuse traces LiteLLM calls, eval runs and backend surfaces. It is **off by default** and turns on only when `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` and `LANGFUSE_HOST` are all set and the server answers; `FUNDA_TRACING=off` forces it off. The submitted build carries no keys. Prompt text is off by default. Exam images, OCR text from exam papers, audio and anything about a real student are never sent. The browser never calls Langfuse. Reference implementation: `evals/tracing.py` (on `wbs/2.2-harness`). The gateway traces each call with its own generation observation, not LiteLLM's callback. Not on this branch yet (T016 stream 6, T017 stream 7, T018 stream 2).

### 2.6 What exists on this branch against that picture

| Box | Target | Today on `wbs/5.1-research` |
| --- | --- | --- |
| Store | Postgres 16 | `app/` runs SQLite by default; `prototype_1_3` keeps JSON blobs in SQLite. Neither is Postgres |
| API and frontend | FastAPI routes, Next.js | `GET /health` only; no frontend here |
| Professor turn | seven steps | Not here. `app/llm/` parses goals and writes explanations only |
| Gateway | one at `app/llm/` | `app/llm/client.py`; `kb/` has a second wrapper still to merge |
| Engine | D010 contracts | `engine/` (stub-level) plus `app/planner`, `app/validator` |
| Workers | poll `events` | `prototype_1_3` runs the loop in-process, no bus |
| Tracing | Langfuse | Not here |

---

## 3. Data: what the pipeline reads

### 3.1 The knowledge graph (stream 4; D004, D013, D014)

A multi-level graph, a tree of free depth (course, topics, leaf skills). Graph `fa769de` (CSE, as the prototype reads it): 1,583 leaf skills and 490 topics, 129 courses (33 compulsory, 33 DE, 63 IDE and HSS, of which 61 have content and 68 are stubs), 3,254 questions and 1,586 notes. Each course has credits (half credits exist), semester, type and L-T-P-C, prerequisite edges between skills (`requires`), question-to-skill edges (`tests`, with a weight and a `difficulty_weight` from 0 to 1), notes and resource tags. Stored in `kg_nodes` and `kg_edges` plus one table per item kind (`kg/SCHEMA.md`, `kb/migrations/004_graph.sql`); multi-hop queries are `WITH RECURSIVE`. On the CSE graph recursive SQL matched AGE Cypher on all 30 prerequisite closures at about 0.8 ms against about 21 ms (I-401). An ME graph exists under D014 (T015), and standalone founder and designer goal graphs. The prototype reads only the CSE graph. A strict three-level view (L1 course, L2 topic, L3 micro-topic; 390 L2s on CSE) is generated into `levels.json` and is D018, still proposed. The branch holding all of this is `origin/wbs/4.1-knowledge-graphs`; the institute rules are in `experiments/prototype_1_3/ordinance.py` on this branch. Structure and counts: section 4.1 of `ADAPTIVITY_ARCHITECTURE.md`.

Important distinction: a skill-to-skill `requires` edge is **advice**. It is not an official course prerequisite. Official prerequisites, CGPA cut-offs, offerings and caps are rules as data from stream 3.

Known defects (for stream 4, no task filed yet): questions tagged to skills missing from the programme's graph (7 in CSE, 35 in AIDS); 14 AIDS nodes from a course not in its course list. Since 14 Nov the graph has goals (software engineer and AI engineer in the cs graph; founder and designer in their own) and external learning resources. It still has no CGPA cut-offs, mutex pairs, substitutes, resource durations or `outside_catalogue` declarations. 934 of the 1,583 leaf skills have no question, so they cannot be checked or proven.

### 3.2 `app/`'s own schema (BUILT, sample data)

23 tables, SQLAlchemy plus one Alembic revision (`0001`, regenerated rather than stacked because nothing had been deployed):

- **Curriculum:** `skill`, `skill_prereq`, `question`, `question_skill`, `course`, `course_prereq`, `course_skill`, `module`, `module_skill`, `resource`, `resource_skill`, `goal`, `goal_skill`, `milestone`.
- **Rules and time:** `rule`, `calendar`, `timeslot`, `offering`.
- **Student:** `student`, `evidence`, `skill_state`.
- **Plans:** `plan` (versioned: parent, content hash, diff), `plan_item`.

Seed data in `seed/` is an invented CSE catalogue (16 courses, 41 macro skills, 3 goals, 2 synthetic students), each file marked SAMPLE DATA. Terms are integers 1 to 8 mapped to names and dates in `calendar`. Timeslots are a table; online courses have no slot and never clash. `skill_state` is derived from `evidence`, never seeded, so the two cannot disagree.

### 3.3 Cards and journeys (D010 section 1, PROPOSED)

The product has about 35 cards in four journeys (`docs/product.md` Appendix A), many with no course behind them (customer interviews, pitching, mock rounds). D010 proposes how leaf skills roll up:

| Question | Proposal |
| --- | --- |
| What a card holds | A list of graph topic or leaf ids (`topics`), expanded to leaves through `part_of`. Arrays maps to 3 topics and 16 leaves; Recursion to 2 topics and 5 leaves |
| A card with no course | `topics: []`, with one synthetic leaf `card:<id>`, so evidence is always on a leaf and there is one code path |
| A card in two journeys | One card id with one `journeys` row per journey, each with its own branch, weight and order. Evidence counts for every journey the card is in |
| Card prerequisites | Derived, never hand-written: card A needs card B when a leaf in A `requires` a leaf in B that A does not contain |
| Where evidence lives | Per leaf. A question tagged to three leaves writes one Evidence row per leaf at the `tests` weight |
| Where the bar sits | On the card. Default is PRD 8.1: two strong passes on different items, one an unseen variant done alone. A card may name `timed_set`, `rubric` or `milestone` instead |

Ownership proposed: product lead owns the card list and bars; stream 4 owns each card's `topics`; stream 5 owns `engine/`; the real map would live in `kg/cards.json`, validated by `kg/build.py`. `engine/data/cards.sample.json` (23 cards: 15 one-leaf, 8 graph-backed) is the stand-in. Card ids differ from the harness's (`framing_problem` vs `framing_a_problem`), 17 of the harness's 37 cards have no engine card, and only 57 of 288 profile claims reach a graph topic.

### 3.4 Students (stream 2)

63 synthetic students with hidden truth (`evals/students/`), three named personas in `docs/product/students.md` (Riya, Kabir, Meher). Profiles hold completed courses with grades, claims by card, diagnostic scores, hours, preferences, and an undisclosed-CGPA case. The prototype ingests them through `pull_students.sh` into git-ignored `data/real/`.

---

## 4. Personalisation: from free text to a validated, explained plan (`app/`, BUILT)

Entry point: `app/pipeline.py:personalise(student, text)`. It runs parse, then plan or explain, then validate, store, narrate, and counts LLM calls.

### 4.1 Parse (LLM or keywords)

- `llm/parse.py` turns text into `GoalSpec` and `RuleSpec` (`llm/schemas.py`). Goal and skill ids are **enums built from the graph**, so the model can only pick what exists. Pydantic re-validates; one retry; then a clarifying question, never a guess. A vague goal stops here and stores nothing.
- **Closed-world guard, before any model call.** A regex checks course-like codes against the catalogue. An unknown code is refused and **not echoed back**, so it can never reach the planner or the output.
- Rules ("no 8am classes", "max 18 credits") parse into a kind enum with exactly the fields each kind needs. "No 8am" becomes "nothing starting before 9".
- With `LLM_MODEL` unset, `get_llm()` returns `None` and a keyword parser handles alias and fixed-phrase matches. `FakeLLM` is for tests.
- Student rules can only **tighten**. They are added to the institute's rules, never replace them, so "max credits 99" does not lift the cap.

### 4.2 Tagging (offline only, `tagging.py`)

Courses, modules and resources are tagged to skills offline: embedding shortlist, then an LLM picks from the shortlist (enum), cached by content hash. Seed, manual and rejected tags always win. Auto tags under 0.5 never reach the planner. Without a model, keyword overlap picks the top matches above a threshold. Per D009, stream 4 owns tagging going forward; this code becomes its baseline (EXP D1). Known flaw: `llm_pick` keeps picks sorted by skill id, not confidence, so if more than the cap come back the kept ones are alphabetical (`tagging.py:111-131`).

### 4.3 Student state

`student_state.py` recomputes skill state from `evidence`:

- A passed course (score at least 0.4) gives its skills mastery equal to the score.
- A quiz gives its score. A claim is capped at 0.3.
- A skill is mastered at 0.7 or more. Claims never master.
- **Test-out counts:** a course whose every skill the student has already proven is never planned, and counts as passed when it is another course's prerequisite. A real institute may need a formal waiver; revisit with real rules.

This is the "max ratchet" baseline. The prototype's `kt_engine` is the alternative being compared in T010 A1 (section 6).

### 4.4 The problem snapshot (`planner/problem.py`)

Builds a snapshot of the student and catalogue and **prunes** candidate courses, recording a reason for each prune (so the student can be shown why). Rules for what stays:

- **Core courses are hard** when offered in the window: an unpassed core course must be planned. A core course the student cannot take (CGPA, year) makes the plan infeasible, and the conflict says why.
- **Filler courses** exist only to reach minimum credits. With a `min_credits_per_term` rule, eligible courses that teach no goal skill stay in as fillers with a penalty; without one they are pruned.
- **Milestones** (a goal skill taught within `within_terms` terms) are hard only when reachable. If no eligible course can meet one, the plan still comes back and the milestone is marked `unreachable` with the reason, so one ineligible course does not erase the plan.
- Online credits are capped across the planned window only; earlier online credits are not counted yet.
- A course's `min_year` is checked against `ceil(term / 2)`.

### 4.5 The CP-SAT model (`planner/model.py`, `solve.py`)

One boolean per (course, term). Facts that are always on: a course is offered, taken at most once, and timeslots do not clash. Everything that is a rule or a choice sits behind an **enforcement literal** passed to CP-SAT as an assumption: each institute and student rule, the hours cap, each core course, each prerequisite edge, each milestone, each kept item. The same model therefore explains infeasibility.

Objective (integer weights, set per request in `Weights`):

- plus coverage times goal-skill weight for each gap skill covered (a focus skill adds 2 to its weight);
- plus format for each course in a preferred format;
- minus risk times difficulty times `max(1, 10 - CGPA)`;
- minus time times terms of delay;
- minus filler for each filler course.

**Determinism.** One worker, seed 0, a deterministic time limit (`SOLVER_DETERMINISTIC_TIME`, default 10), no wall-clock limit. Variables, groups and outputs are built in sorted order and the plan is canonical JSON. Two separate processes gave the same SHA-256. If no answer arrives in time the status is `UNKNOWN` and the response says so; a timeout is never reported as a conflict.

### 4.6 Why no plan exists (`planner/conflicts.py`)

When CP-SAT proves a request infeasible, its assumption core seeds **QuickXPlain**, which shrinks it to a minimal set of clashing groups (each subset checked by a fresh feasibility-only solve). Minimal means dropping any one group makes the rest satisfiable, and a property test checks exactly that. If the core is not infeasible on its own, the search falls back to all groups.

**Repairs are verified, not suggested.** Each repair is re-solved before being shown and recorded in `verified`. The student's own rules, the hours cap, milestones and kept items are `relax`; institute rules, core courses and prerequisites are `request_exception` (a student cannot waive them). Extending the horizon by one term is offered when the calendar allows. `Infeasibility.summary` is a template over the structured conflict. The `conflicts.py` docstring still mentions a "Phase 8" layer that now exists, so that line is stale.

### 4.7 The independent validator (`validator/check.py`)

A second computation that **shares no code with the planner**. It reads raw tables with its own queries and restates the few policies it needs (pass mark 0.4, auto-tag threshold 0.5, test-out, year = `ceil(term/2)`). A test fails if it imports `app.planner`, `app.graph` or OR-Tools. The price is that a policy change is made in two places; the planner/validator agreement tests catch drift.

It checks: catalogue membership, window, offering, timeslot and catalogue details (tamper), duplicates, already passed, mastered content, prerequisites (with corequisites and test-out), CGPA, year and programme eligibility, the hours cap, slot clashes, term summaries, every institute, stored and request rule, core courses, reachable milestones, and kept items. `validate(facts, req, plan)` is pure and returns a sorted list; `validate_plan(session, ...)` loads the facts and calls it. Tests: a property test over 40 seeded random requests (every plan the planner returns validates clean), and one perturbation test per violation kind.

A plan that fails validation raises `PlanRejected` and **nothing is written**.

### 4.8 Storage, re-planning, diffs (`service.py`)

- Every plan is stored as a version with `parent_id`, the full request, a content hash, and a diff against the parent's remaining terms (added, removed, moved, unchanged, skills gained, skills lost). Infeasible versions are stored too, so history shows when a change broke the plan.
- **Rolling horizon with a fixed end.** `replan` keeps the previous plan's last term. When the clock advances (`current_term`), earlier terms freeze into history and the rest is re-solved. New evidence goes into `evidence` and `skill_state` is recomputed first.
- A frozen course without a grade is assumed taken (`assume_passed`): it counts for prerequisites and is never re-planned but adds no mastery. A frozen course with a failing grade is marked `failed` and returns to the pool: a core course as backlog, an elective only if the goal still needs what it teaches.
- Gap: `replan()` has no caller outside tests.

### 4.9 Explanation (`llm/explain.py`)

- `plan_facts` builds a small JSON from the stored plan: goals, terms, courses with plain-word reasons, coverage counts, uncovered skills with reasons, milestones, frozen history, the diff. **The LLM sees facts, not the database.**
- The narrative is written from that JSON only. A checker requires every course code (case and hyphen normalised) and every number in the text to appear in the facts, including codes named in "not covered" reasons. One retry with the offending tokens named, then a **deterministic template** built from the same facts (a test checks the template always passes the checker).
- With no model: the template, zero calls. The template is in-product copy and needs a `/humanizer` pass before the demo.
- Last net: `assert_closed_world` in `pipeline.py` raises `ClosedWorldBreach` if any course-code token in the result is outside the catalogue. It caught two leaks while being built (clarifications echoing the unknown code; rejected narratives kept as text); both were fixed at the source.

### 4.10 LLM calls per request

Planning from free text costs 3 (goal, rules, narrative), plus at most one retry each. With no model: 0. Tagging calls are offline. `count_llm_calls` counts them.

---

## 5. Who decides what (LLM or code), feature by feature

The rule: the LLM never decides what is feasible, valid or true about a student.

| Feature | Who | The check on it | With no model |
| --- | --- | --- | --- |
| Goal from free text | LLM | Enum ids from the graph; Pydantic; one retry; clarifying question | Keyword parser |
| Rules from free text | LLM | Kind enum, exact fields, course codes from an enum | Keyword parser |
| Unknown course code | Code guard before any model call | Regex against the catalogue; code not echoed | Same |
| Tags to skills (offline) | LLM picks from embedding shortlist | Picks must be in the shortlist; cached by hash; manual wins | Keyword overlap |
| Mastery from evidence | Code | Unit tests | Same |
| Pruning candidates | Code | Planner tests | Same |
| Choosing courses and terms | CP-SAT | Independent validator | Same |
| Same input, same plan | CP-SAT settings, canonical JSON | Byte-identical tests across processes | Same |
| Why no plan | QuickXPlain | Minimality property test; repairs re-solved | Same |
| Checking a plan | Independent validator | Perturbation and property tests | Same |
| Re-planning | Code | Replan and diff tests | Same |
| Plan and infeasibility narrative | LLM | Facts-only; every code and number must appear in the facts; template fallback | Template |
| Closed world on output | Code | Raises before a result leaves the pipeline | Same |

From D009 section 5, beyond what is built: grading an open answer is proposed by the LLM against a rubric (EXP M1) with a stability check and a low-confidence no-update rule, and the student can contest it; choosing a teaching approach is code (EXP A5); facts about the student are extracted by the LLM (EXP P2), validated by code, and constraints are read back for confirmation; "why" text is written by the LLM with every fact filled from the record (EXP P3).

---

## 6. Mastery: evidence to belief to proof

Two systems exist side by side. They are being compared in T010 A1.

### 6.1 Baseline (BUILT, `app/student_state.py`)

Described in 4.3: a deterministic threshold. Claims capped at 0.3, mastered at 0.7, a `max` ratchet over evidence. Explainable and reproducible; it cannot forget, cannot represent uncertainty, and cannot move down.

### 6.2 The knowledge-tracing engine (PROTOTYPE, `experiments/prototype_1_3/kt_engine.py`)

Each skill holds `SkillKTState`: Beta buckets (alpha earned, beta missed), P(L) mastery probability, N assessments taken, consecutive misses, `module_completed`, last timestamp, `lcb_25`, a 90% conformal interval, and two gates. Pure standard-library maths (`stats.py`: logit, sigmoid, Beta pdf, regularised incomplete beta by Lentz, `beta_ppf` by bisection).

**Cold start (`init_skill`).**

| Case | tau | m0 | alpha, beta | P(L) |
| --- | --- | --- | --- | --- |
| Unseen skill | 2.0 | cohort mean (0.75 until 20 scores) | tau*m0, tau*(1-m0) | 0.55 |
| Self-declared | 2.0 | the declared level | same | 0.55 |
| Verified earlier course grade | 3.0 | 0.5*grade + 0.5*cohort mean | same | clip(grade, 0.30, 0.80) |

Onboarding claims and prior grades seed the priors **once** and never enter the event log (counting them twice would double their weight and let a weak claim resist real failures).

**Single-event update.** Given effective score `y_eff`, weight `w`, item `i`, days since last event:

- A. Difficulty: `y_adj = sigmoid(logit(y_eff) - d_i)`, with smoothed item difficulty `d_i = n_i/(n_i+20) * (zbar_i - zbar_global)`.
- B. Forgetting: `P_F = 1 - exp(-0.002 * max(0, dt))`, `g = max(0.90, 1 - P_F)`.
- C. Buckets: `alpha' = g*alpha + w*y_adj + 0.05`, `beta' = g*beta + w*(1-y_adj)`.
- D. HMM mastery: decay `L- = P(L)*(1-P_F)`; tempering `kappa = clip(w/3, 0.25, 1.5)`; likelihoods `f1 = Beta(y_adj; 8.0, 1.8)^kappa` (mastered) and `f0 = Beta(y_adj; 2.2, 4.2)^kappa` (unmastered); posterior `L- f1 / (L- f1 + (1-L-) f0)`; then learning transition `P(L') = post + (1-post)*0.15`.
- E. Outputs: mean `alpha'/(alpha'+beta')`; `lcb_25 = beta_ppf(0.25, alpha', beta')`; conformal interval `[mean - q_d, mean + q_d]` with q for STEM 0.18 and Humanities 0.22,. The width is the frozen calibration value; the online update the notes describe (`q += 0.02*(1[|y-yhat|>q] - 0.10)`) is not built.

**The two gates.**

- `routine_unlocked = P(L) >= 0.85 and N >= 3`
- `proficiency_demonstrated = routine_unlocked and lcb_25 >= 0.70`

**Gates under the other presets (6.2a).** `baseline` is the gate above. `d017` and `i502` replace the proof rule (`proficiency_demonstrated`) with a bar: at least 3 assessments, two different items answered at 0.70 or better, no miss streak, and an Elo ability of at least 0.85. Elo is online per topic, K = 0.4 on the logit scale, starting at 0, so a topic needs many straight passes (16 in the unit test). A proven topic is then re-checked on a ladder of 1, 3, 7, 14, 30, 60 and 120 days. Under `d017` any later miss un-proves it; under `i502` only a failed due review does, and it goes back to Practising with Elo reset. The routine gate (P(L) >= 0.85 and N >= 3) is still what opens T3 holds under every preset. Detail and formulas: `ADAPTIVITY_ARCHITECTURE.md` sections 5.6 and 9.3.

**Frozen calibration (change 1 of 2026-11-12).** Cohort mean, item difficulty and conformal widths are frozen at seed calibration in a `Calibration` object. Single-student updates and replays never change them, so replaying one student's log cannot drift the globals and a no-op admin edit plus replay is byte-identical. `calibrate()` exists but the pipeline never calls it: there is no seed cohort yet, so widths are the notes' constants.

### 6.3 The signal normaliser (`normalizer.py`)

Turns every signal into `(y_eff, w, completion_only)`:

- Base instrument weights: diagnostic quiz 1.2, active exercise 1.8, project 3.3, final exam 5.0 (self-declared 2.0 and prior grade 3.0 exist as priors only). Weight is `base * (1 + assessment_weight/100)`.
- `y_raw` clipped to [0.01, 0.99].
- Attempts penalty `exp(-0.15 * (attempts-1))`; time penalty `exp(-0.10 * max(0, time_ratio - 1.5))`.
- **Rapid-guess filter:** time under 15% of expected and score under 50% cuts the weight to 30%. (Down-weighted but not yet logged as a warning.)
- Module completion without an assessment returns `None`: it marks `module_completed` and **grants no mastery**.

### 6.4 Why the constants are suspect

Tau, instrument weights, HMM likelihoods, `P_T = 0.15` and the forgetting rate 0.002 are the research notes' values, unfitted. Fitting them on sim-1 is A1. The prototype's audit and measurements:

- **One weak quiz after good practice changes almost nothing** (two 88% exercises then a 35% quiz: P(L) 0.99 to 0.87). T2 does not fire. The state is N=3, P(L) at least 0.85, so `routine_unlocked` turns on **with a failed quiz as the latest result**. Cause: tempering and the 15% learning step. On a cold start the same quiz does fire T2.
- **The dual gate can never be met by a student steady at the goal's own level.** A goal at 0.70 and a student at 70% per check: lcb_25 stays under 0.70 after 200 checks; at 75% it takes 15. A1 must set the lcb bar and goal level together.
- **Four weak results cost about 7 strong ones to undo** (from 0.48, about 7 results at 90% to reach 0.75, about 11 once two more weak results land). Option A of T4 states this number to the student.
- Closed-loop on real data (14 Nov, earlier rules: 21 planned students, 6 weeks, 3 seeds; newer runs are in `PROTOTYPE_FULL.md` sections 12 and 19): belief error 0.142 to 0.155 against a no-update baseline of 0.191 to 0.200, so evidence moves belief toward the truth. **Proof is the weak part:** about 8% of "proven" topics have true mastery under the goal's 0.70, and about 35% fall under the harness bar of 0.8. That is the first number for A1's false-Proven rate. An earlier smooth-score run showed zero false-proven, which was an artefact of the easy answer rule.

### 6.5 Alternative updates for A1 and A2 (PROTOTYPE, `kt_variants.py`, `kt_bench.py`)

One generic update switched by a `Config`, so each is a named variant: V0 baseline (proved equal to `kt_engine` by a test); V1 power-law forgetting with stability, pulling (alpha, beta) and P(L) toward a weak prior together (fixes the proportional scaling that cannot lower the mean, the 0.90 cap at 53 days, and bucket-vs-P(L) disagreement); V2 V1 plus read-time projection of an idle student's state; V3 `P_TRANSIT` scaled by score and weight (fixes P(L) never falling below 0.15); V4 coverage-weighted mean of course grades instead of the best grade (a weak grade is no longer masked); V5 symmetric, no +0.05 on every event (fixes upward drift on a miss); V6 all of them; **V7 floor decay**, which forgetting lowers the mean toward a retained floor of 0.30 with a 60-day half-life, at every update and at plan time (its floor and half-life are the simulator's own numbers, so its error is flattering). `full_run.py` uses V7; `real_run.py` and `Buddy` default to V0. With V2, V6 or V7 and a planner clock, an idle student's topics decay at read time. `app/student_state.py` stays untouched as the T010 baseline.

### 6.6 Roll-up to cards (BUILT on samples, `engine/cards.py`, D010 PROPOSED)

`card_state(card, evidence, review_due)`:

- Only evidence on the card's own leaves counts. The latest assessed record per leaf decides pass or fail.
- No evidence: **Not started**. Only claims or weak evidence: **You said so** (never Proven). A grade with nothing else: **Practising**, with a test-out offered.
- Bar met and **no leaf whose latest assessed result is a fail**: **Proven** (or **Review due** once the date passes). Otherwise **Practising**.
- Default bar: at least 2 distinct strong passes, one unseen and done alone.
- Struggling: 2 of the last 3 assessed attempts on the card failed. A placeholder for EXP A6.

The failing-leaf rule is stream 5's addition beyond the PRD: two strong passes would prove a 16-leaf card even if a third leaf just failed. Cost: a card may need one more check to prove. **Awaiting the product lead's yes or no.**

`readiness(cmap, journey, states)`: weighted share of a journey. States score 0, 0.1, 0.4, 1.0 and 0.7 (Not started, You said so, Practising, Proven, Review due); core cards weigh 3, support 2, stretch 0.

Known gap: the two-failed-reviews rule (PRD 8.1) needs review history on Evidence; `kind="review"` exists but nothing counts it. That belongs to A1 and A2.

### 6.7 Diagnosis and test-out (`engine/diagnose.py`, EXP A3)

`diagnose(card, answers, bank, mode, prior)` does one adaptive step; the caller loops (ask `next_item`, record, call again). Elo per leaf (K = 0.4, hint credit 0.5). Limits from PRD 8.1 and 8.6: test-out is 3 items of rising difficulty that stops at the first miss; placement asks 3 at most; find-my-gaps stops by 12. It stops on `proven`, `clear`, `limit` or `bank_empty`. `proven=True` tells the caller to record strong evidence; **the engine never writes.** Item difficulty on the real graph is stream 4's `difficulty_weight` moved onto the Elo scale by a spread of 4.0 (this test file's choice).

Finding from tech-pm (M-07): on a one-leaf card the gaps stop rule ("every leaf seen twice and 4 questions asked") always fires at 4, so the diagnosis is within 0.15 of the truth in 37% of runs. Input for A3, not a verdict. The prototype's mock has one quiz item per topic, so a three-item check repeats it; a real item bank is needed.

---

## 7. Choosing the next step (`engine/next_step.py`)

`next_step(student, minutes, cards)` returns one `Step`: `kind` (review, unblock, learn, test_out, practise, outside, none), `support` (guided or free, PRD 8.3), minutes, the leaves to target, and a **reason code plus facts**. The Professor writes the sentence from those and the claim check verifies it.

Order (D009, fixed): under 5 minutes is `none`; a review that is due (capped at 10 minutes); the lead journey's next core card; a struggling card among the target and its ancestors; otherwise the deepest unstarted prerequisite. A core card is never offered before an unstarted prerequisite card. With no lead journey (Meher), it takes the first journey listed (open: rotate, or take the one with the most shared cards, PRD 5.4). **Unreconciled:** the PRD's HOME-09 puts a sprint deadline first; D009's order does not. Open question for both PS leads.

It never waits on a model (HOME-07).

---

## 8. Adaptation (PROTOTYPE, `experiments/prototype_1_3/`)

An experiment that supplies candidates and baselines for T010 (A1, A4, A6, R1). It is not the product engine and does not use the D010 signatures.

### 8.1 The loop

```
EvidenceEvent ─► normalizer ─► evidence_log (source of truth)
                     │
                     ▼
              kt_engine.update_skill ─► student_skill_state (cache)
                     │
                     ▼
        triggers T1–T4 (from state change)     commands T5, T6, T7
                     │                                │
        micro (T1,T2,T3)                      macro (T4,T5,T6,T7)
        RA4KT or baseline, bundles,           CP-SAT over remaining semesters,
        T3 holds, the week                    minimal conflicts for impossible requests
                     └────────────► compose ONE plan ◄────────┘
                                         │
                                  verify_plan (independent)
                                   fail │      │ pass
                           PlanInvalid  │      ▼
                          (never saved) │   PlanDelta ─► plan_versions ─► narrate
```

`orchestrator.Buddy` is the single entry: `initial_plan`, `process_event`, `choose_option`, `reject_course`, `request_placement`, `change_goal`, and admin edit, rule change, add course and reset (`reset_all`). **One compose step builds every plan**, so a live event, an admin edit and a replay give the same plan, and tests check it. Carried from the previous version: the semester plan (a micro trigger leaves it alone), T2's remediation paths, and the student's decisions. A plan is saved only when it changes; an event that changes state but not the plan returns `changed: False`. With `replan: block` (`d017`, `i502`) `Buddy.process_events` takes the answers of one sitting on one topic, updates and triggers per answer, and composes, verifies and saves once at the end (about three times fewer versions and run time). Due reviews need the planner clock (`Store.now_days`). Every field of a plan shows in the PlanDelta, including a course that only moves semester; if two plans differ and nothing else shows it, the delta names the differing keys.

### 8.2 The seven triggers (`triggers.py`)

Priority order: T7, T6, T5, T2, T3, T1, T4.

| Code | Fires when | Layer |
| --- | --- | --- |
| T1 `FAST_FORWARD_SKIP` | `proficiency_demonstrated` goes false to true | micro |
| T2 `MICRO_STRUGGLE` | `baseline`: 2 consecutive misses, or `y_eff < 0.50` while `P(L) < 0.60`. `d017`: wheel-spin, 10 or more assessments on the topic and never 3 right in a row. `i502`: the same, summed over the topics of the current-semester course that teaches it | micro |
| T3 `COMPLETED_UNVERIFIED` | a passed course or completed module is not yet proven | micro |
| T4 `INTEREST_EVIDENCE_DIVERGENCE` | the goal skill has 4 or more assessed results and the chance of reaching the goal level is under 20% (`1 - betainc(G, alpha, beta) < 0.20`) | macro |
| T5 `STUDENT_OVERRIDE` | the student rejects a course, or asks for a placement or a credit preference | macro |
| T6 `GOAL_SWITCH` | the goal changes | macro |
| T7 `ADMIN_EDIT` | an admin edits an earlier event or catalogue item; state is replayed | macro |

On real data the 14 Nov baseline rule fired on about 40% of events (about 850 of 2,100 per run). Wheel-spin fires far less (it needs 10 tries), and counting it per course cut T2 from 72 to 37 on 3 students over 14 weeks (commit `9942153`). None of these thresholds is fitted.

### 8.3 Micro adaptation (`micro.py`)

**T1 fast-forward.** Remove uncompleted passive modules and basic exercises for the proven topic and pull the next unlocked dependents (the outer fringe) into the freed hours.

**T2 remediation: RA4KT (spec A) versus a plain baseline.**

- Baseline (TSPP): unmastered prerequisites, foundations first. It stays as fallback and as the T010 comparator.
- RA4KT builds an actionability mask `m_t = 1[r_orig,t < 0.70]` (only unmastered ancestors may change), starts counterfactual readiness `r_cf` at 0.50 on masked positions, and runs 25 fixed gradient steps (eta 0.25, projected to [0,1] and the mask, no randomness) on `f_KT(R_cf) = sigmoid(logit(P(L_target)) + beta_link * sum w_t (r_cf,t - r_orig,t))`, with influence `w_t = exp(-0.7 * hop_distance)`. Consistency and coherence terms (lambda_cons 0.1, lambda_coh 0.001) are in the full gradient.
- **Selection** ranks masked topics by `w_t * (r_cf,t - r_orig,t)` and keeps the smallest prefix that lifts `f_KT` to at least 0.80 (all of them if none does). The notes' original rule selected every failed ancestor and matched the baseline, so this is a prototype choice. `beta_link = 2.0` is a default picked here because the spec gave none; "current level" is `lcb_25`, so a prior from a passed course is not treated as mastered.
- **Path order:** nearest-first greedy walk over the node set (target plus selected prerequisites), reversed so foundations come first. `prereqs_first` fixes the order afterwards (a regression where a weak prerequisite was scheduled after its dependent in the same week was caught by the verifier).
- **Exit.** A repair path is kept at each re-plan only while its target is not `routine_unlocked` and still has a miss streak above 0 (`_prune_remediation`). Under wheel-spin the streak is usually 0, so a path often lasts one version unless the same topic gets another answer.
- **Finding:** RA4KT picks the same prerequisites as the baseline unless the target is already close (P(L) about 0.75). After two failed Recursion quizzes P(L) is about 0.19, and even with every prerequisite flipped to 1.0, `f_KT` reaches only 0.31. This rests on one scenario and one `beta_link`; A4 should sweep both.

**The week (real data, with current courses).** Time goes in this order: due reviews first (`d017`, `i502`, at most 8 a week); repairs that serve a current course (at most half of that side); each current course's equal slice of 60% of the week (`academic_share`), the course's topics in its own order, each after its unproven prerequisites; the rest of that 60%; goal repairs; goal lessons (unproven targets and their unproven ancestors, foundations first); leftover time. **Lesson** (`bundle`): the note (preferred modality first), one worked exercise, and questions added until the lesson is at least 65% active by minutes (the verifier requires 60% for the whole week); without enough questions the note is dropped. Each lesson also lists up to three recommended resources (read, video, practise) from the external material; they take no time and give no evidence. A goal's external skills have no questions, so they appear as a self-study list of at most five, not as blocks. Without current courses (the mock seed) the old order stands: checks, repairs, goal topics.

**T3: completed but not proven.** A topic from a passed course, or a module marked complete, is flagged until proficiency is shown. While flagged it gets a **check** in place of a lesson (up to three separate quick questions, MCQ or short, with minutes from the question's marks, shrinking as they are done and rotating so a new check asks questions not yet asked; a failed check brings the lesson back). Lessons that depend on it are **held**, each naming the nearest check it waits on, and the hold follows the flag, so a failed check never releases anything. Checks get the week's time first so nothing waits on an unscheduled check. T2 and T4 paths are prescribed sequences and are not held. **Planned courses stay in the semester plan**: eligibility for CS201 is the institute's rule (CS101 passed), and T3 is a micro-level trigger.

The `t3_unlock` rule, admin-changeable, decides when dependents open. **The default `routine` is tech-2's proposal, awaiting the tech lead.**

| Rule | Dependents open when | Riya: call-stack checks before Recursion |
| --- | --- | --- |
| `routine` (default) | `P(L) >= 0.85`, `N >= 3` and the latest result is not a miss | 3 checks (15 min) at 75% or above |
| `proven` | proficiency demonstrated (adds `lcb_25 >= 0.70`) | 3 at 95%; 4 at 80%; 15 at 75%; never at 70% (not in 200) |
| `bridge_pass` | the latest result is a clear pass (0.70 or more) | 1 check (5 min) |

Cost measured: Riya's first week drops from 480 planned minutes to 115 (three checks, one lesson, six topics waiting). In week order she needs 9 passed checks, 45 minutes, before Recursion opens (3 if she takes the call-stack checks first). Meher, who never took the course, still gets Recursion in week one with no gate, because only a claimed-but-unchecked topic gates. The notes' model would gate every topic on its prerequisites (the outer fringe); that changes what a week means and is a decision for the leads, not built.

### 8.4 Macro adaptation (`macro.py`)

CP-SAT over the remaining semesters, every rule a named group.

- Excludes completed courses, topics with `proficiency_demonstrated`, and courses the student rejected (T5), except that a compulsory course can never be rejected out of the plan (the command raises, the solver ignores such a rejection, and the verifier refuses a plan that drops one).
- **Programme rules (a CSE student only, from the current semester).** Every compulsory course still ahead is planned in its own programme semester; every elective slot still ahead (DE-I to DE-VI, HSS, IDE) holds exactly one course, chosen by goal fit, else the first option; a course runs only in its programme semester, and a backlog may be retaken in a later semester of the same parity. Backlog courses and missed slots are reported, not forced. If the rules cannot all be met, programme requirements are added back one at a time and the ones that do not fit are named; then a minimal conflict set (deletion filter) drops student requests one at a time; institute rules are never dropped. Students of other branches are planned against the CSE catalogue (wrong; `full_run` skips them).
- Hard rules: credits per semester at most the headroom (and `max_credits_per_sem`, default 8 in the mock; the real data uses the ordinance caps below); open electives at most the remaining slots; a course only in a semester its offering allows and at or above its `min_cgpa`; prerequisite courses in strictly earlier semesters; mutex pairs never in one semester.
- The solver considers the prerequisites of every course it might plan, and an impossible request names why (for example `CS302: CGPA_BELOW_MIN`).
- **Overflow:** a goal skill not covered by any selected course (for instance, because of the elective cap) is handed to the micro layer as self-paced bundles.
- **Impossible requests (T5):** the solver detects INFEASIBLE, finds the exact violated rule (`MUTEX_RULE`, `CREDIT_CAP_6`) by deletion filter, and returns the closest valid schedule so the buddy can explain and offer the best valid option.
- **Ordinance caps (`ordinance.py`, updated 2026-11-14 to the current regulations).** Credits are 1 per lecture period, 1 per tutorial period and 0.5 per lab hour (7.1), which is exactly the graph's credit on every course, so there is no scale factor. Enforced: at most 28 credits per semester (8.4(b); an earlier copy of the regulations had capped at 50 on a doubled scale, now superseded), at most 32 contact hours a week, and all first-year courses passed before registering for third-year courses (8.4(a)). The 16-credit minimum is reported, not enforced. **CPI warning (12.1(a), 19.1(c)):** every plan carries a `standing` (ok, watch, below, may_not_continue, unknown), re-derived by the verifier and written in code, never by the model. `watch` is a CPI from 5.0 up to 5.5 (the 0.5 margin is this experiment's own choice); `below` is under 5.0 and says the student may stay only if the department and institute committees approve; `may_not_continue` is a second low semester in a row. The warning never makes a plan invalid: the decision is the committees'. An undisclosed CPI says nothing. The ordinance has no per-course CGPA cut-offs, mutex pairs, substitutes, course prerequisites or elective slot counts; those come from the curriculum document.
- A core course moved to another term is no longer double-counted (last commit, `bad35ab`).
- Half credits had broken the solver for 10 of 63 students; fixed in `macro.py` with a test. T014 asks stream 7 to let the plan schema carry half credits.
- The elective cap never bound because the solver capped only `Open_Elective` while the catalogue's electives are `DE`; `DE` now maps to `Open_Elective` and a test checks every real plan.

### 8.5 T4: interest and evidence disagree (`divergence.py`)

An **offer** exists for each goal topic with at least 4 assessed results where the chance of reaching the goal level is under 20%. It is derived from state, keyed by topic, and reaches the plan, the PlanDelta and the explanation.

- **Option A, close the gap:** the unproven weak prerequisites, then the topic, until the estimate reaches 0.75. Its own exit (T2 ends on the first pass; this does not). Cost stated two ways: minutes of material, and how many strong results the engine needs (found by replaying at 90% per result).
- **Option B, change goal:** the other goal the evidence fits best, with a preview of the courses it adds and drops and its coverage level. Fit is the mean `lcb_25` over the goal's topics, and the sentence says how many of them have assessed results, so a goal with no evidence is not passed off as a strong fit (a prior-only 0.75 fit was a bug, fixed). A goal that also needs the diverging topic ranks last and says so.
- **Nothing changes until the student chooses** (`Buddy.choose_option`). A keeps the gap work in the week under `CLOSE_GAP` and holds the topic's dependents. B switches goal exactly as previewed, keeping every skill state. The decision is stored and the offer is not repeated while A runs. The offer is withdrawn, with an explanation, when the evidence recovers or the goal changes.
- The plan stores only an offer's stable shape (path, goal). The numbers drift with every result, so they go in the PlanDelta when an offer appears or changes and in `Buddy.options()`, so an open offer does not create a version on every result (a bug found and fixed).

### 8.6 The coverage boundary (`coverage.py`)

Every plan carries a coverage statement computed from data, and the explanation states it whenever it is new or changed.

| Level | Meaning |
| --- | --- |
| `full` | Someone reviewed the goal and declared nothing missing (`outside_catalogue: []`) and every listed topic has a course or material |
| `unreviewed` | The catalogue has what it lists, but nobody recorded whether the goal needs more |
| `partial` | The goal declares areas the catalogue lacks, or a listed topic has no course and no material, or the goal has no topic-by-topic map |
| `none` | Nothing in the catalogue for the goal |

The boundary is data (unset is `unreviewed`, never `full`). Eligibility limits are kept apart from it: CS302 needing CGPA 7.5 is a limit on Riya, not a hole in the catalogue, so her coverage stays `full` and the sentence names the CGPA that would unlock it. A topic with no course and no material is listed in the week (`no_material`) and the boundary. The verifier re-derives the boundary and rejects a plan that overstates its level or drops a declared gap; it cannot catch a goal whose curator forgot to declare a gap. The coverage and T4 sentences are written in code and **never sent to the model**.

### 8.7 Storage and replay (`event_store.py`)

SQLite tables: `students`, `evidence_log`, `student_skill_state`, `plan_versions` (version, trigger, trigger event id, plan JSON, delta JSON), `admin_log`. The catalogue is read-only to students. **The evidence log is the source of truth**; `student_skill_state` is a cache that `replay()` rebuilds with the frozen `Calibration`. Two admin bugs were found in review: an admin score edit used a different struggle rule from a live event, and reset kept admin-added courses and changed rules; both fixed with tests. Gaps: JSON blobs not columns; no migrations (target is Postgres with one Alembic chain, stream 7); forgetting is applied when an event arrives and, under V2, V6 and V7 with a clock, again when the planner reads the state (not stored).

### 8.8 Verifier (`verify.py`) and narration (`narrate.py`)

`verify_plan` is independent of the solver (an import test keeps OR-Tools and the solvers out). It asserts zero invented course codes, zero credit, prerequisite, CGPA or mutex violations, zero already-proven skills re-assigned, the 60% active-practice ratio, the ordinance caps, and the coverage boundary. A plan that fails raises `PlanInvalid` and is never saved. Narration is a template by default; an LLM through `app/llm` only when passed in and only for the prose (`RUN_LIVE_LLM=1`); invented codes fall back to the template. The narration call times out after 10 seconds, is capped per run (25 calls unless raised), and falls back to the template on any error. The text check catches course codes, topic ids and numbers that are not in the facts (whole numbers up to 10 pass as wording); it does not judge tone. In the live run on three students, 210 of 218 explanations passed and 8 fell back.

### 8.9 Measured behaviour

| Measured (this laptop, p50) | Notes claimed | Actual |
| --- | --- | --- |
| `beta_ppf` | about 8 us | 114 us |
| `update_skill`, one event | none | 107 us |
| Replay 400 events from SQLite | under 50 us | 43 ms |
| Admin edit and replay, 400 events | under 1 ms | 43 ms |
| `process_event` end to end | under 15 ms | 1.0 ms |
| CP-SAT macro re-solve | none | 1.4 ms |

Fast enough for the next turn, but 15 to 800 times slower than the notes claimed. Wall-clock asserts are not in tests because they flake under load.

**Test strength.** `tests/test_random_walk.py` runs 27 seeded walks mixing evidence events and every command for all three personas and all three unlock rules: no plan fails verification, every version shows a change, the same seed gives the same history. A one-off sweep of 360 walks saved 6,393 plan versions with no failure. The verifier also caught a real RA4KT ordering bug (section 8.3).

---

## 9. The real-data run (PROTOTYPE, `realdata.py`, `real_run.py`)

Nothing is copied. The graph comes from `experiments/kg` (pulled from stream 4), students and `cards.yaml` from `pull_students.sh` (git-ignored `data/real/`), card topics from `engine/data/cards.sample.json`.

```bash
experiments/kg/pull.sh && python -m experiments.kg.build identity
experiments/prototype_1_3/pull_students.sh
python -m experiments.prototype_1_3.real_run --n 63 --weeks 6 --seed 0
```

| Piece | From | Result |
| --- | --- | --- |
| Topics and prerequisites | stream 4 graph `fa769de`, CSE | 1,583 leaf topics; validates (0 errors) |
| Courses | same graph, with `program.json` | 129, with credits, semester, type, elective slot and hours from `ltpc`; 61 have content |
| Resources | notes and past-question tags | 3,918 quiz items in the 14 Nov seed; one note, one exercise and the quiz items per tagged topic |
| Goals | the graph's `needs` edges (14 Nov onwards; earlier the card map) | `GOAL_SDE` 1,019 CSE topics and 232 external skills, `GOAL_AI` 1,001 and 264; no map for founder, designer, higher studies, finance, civil services in the prototype |
| Students | stream 2 | 63 of 63 pass the verifier, but only 21 have anything planned (12 SDE, 9 AI); the other 42 get valid empty plans because their goals have no topic map, and the coverage statement says so |

The 14 Nov figures in the rows above and in the findings that follow were measured on the older, smaller graph and on the card-map goals; the current counts are in section 0 and in `PROTOTYPE_FULL.md`. Findings: 14 of 21 planned students are not CSE (mechanical, chemical, EE, EP, economics) and were planned against a CSE-only catalogue (a branch-aware catalogue is for streams 3 and 4). `prereqs()` was 10 times too slow on 1,586 topics (a topological sort per call) and now uses one stored order. Choices that are the prototype's own, not the data's, are constants at the top of `realdata.py`: goal level 0.70, a support card counts half, claim levels 0.25/0.55/0.85, a completed course with no grade is a bare pass (0.5), undisclosed CGPA becomes 0.0, last semester fixed at 8, resource minutes and item difficulty. Unused profile fields: `diagnostic` scores (the only strong skill evidence a profile holds), `not_same_semester`, `eligibility` rules, the fallback goal, preferences.

`experiments/kg/` builds seeded **graph variants** for robustness tests: `identity` (control), `no_prereqs` (drop `requires` edges at a rate), `noisy_tags` (retarget `tests` edges at a rate). `python -m experiments.kg.build <variant> [--program cse|aids] [--seed N] [--set k=v]` writes a graph and manifest and exits 1 if the variant adds validation errors.

---

## 10. The `engine/` contracts on real data

`engine/tests/test_real_graph.py` (since 2026-11-13) runs the D010 functions on stream 4's real CSE graph with two of stream 2's students (N01 and S004, both Software engineer). Claims become weak evidence on the card's leaves; a passed course becomes grade evidence on the leaves it teaches (pass is grade point 4, ordinance 13.2: DD is the lowest pass); item difficulty is `difficulty_weight` on the Elo scale. It skips unless the graph and students are pulled. The `check` function delegates to `app.validator.check.validate`, so `engine` imports `app` (and SQLAlchemy) for it; that is a design question for tech-2.

---

## 11. The evaluation side (stream 2)

- **Harness:** `python -m evals` on `wbs/2.2-harness`. It imports `engine/` through `ENGINE_PATH` and loads only `engine.types` and `engine.diagnose` (to avoid the DB libraries `engine/__init__.py` pulls in). It does not touch `app/` or `prototype_1_3` yet.
- **sim-1** has no prerequisite links between cards and no leaf-level truth, so graph-backed cards and the graph-aware A3 strategy cannot be scored. It freezes 17 Nov; tech-pm asked whether it needs card prerequisites or leaf truth, and the answer is drafted, not sent.
- **Students:** 63 with hidden truth. Gold sets (T012) and trail findings (T013) are open.
- **T010** (strategy experiments, due 15 Nov 23:00) asks for reports R1, A1, A2, A3, A4 and A6 in `ops/insights/`. It settles D009's EXP slots on 17 Nov. None are started.
- **What blocks a merge** (D009): dropping plan validity, rerun stability, or same-answer-same-grade below target.

---

## 12. Build order (PRD 10.2, D009 section 7)

| Slice | Date | Backend needed |
| --- | --- | --- |
| 1. One card, proven | 17 Nov | KG for one journey; question bank for one card; turn (guard, route, context); `record_evidence`, `update_mastery`, `next_step`; gateway |
| 2. One week, adapted | 23 Nov | events and workers; `adapt` for the 11 events; `check`; change cards; memory |
| 3. One semester, converged | 29 Nov | `plan` with the solver; calendar; sprints; `forecast`; the Fork; reviews |
| 4. Three students, one admin | 4 Dec | admin edit to `kb_changed` to re-check; time machine; Docker under 5 GB; egress test |

Submission deadline 6 Dec 2026. Phase is `explore`: every task is a small research piece or spike that ends in a written finding.

---

## 13. Hard constraints that bound the design (PS section 5)

- The only outbound network call is the LLM provider through LiteLLM. LiteLLM's price-map fetch is disabled (`LITELLM_LOCAL_MODEL_COST_MAP=True`, set in `app/config.py` and the Dockerfile). A CI egress test (stream 7, T017) will enforce it; run with tracing off.
- Open item: in-process fastembed embeddings download weights and may not fit section 5 (blueprint 5.3, proposal only), and LiteLLM makes other outbound calls not all switched off (blueprint 5.4).
- The 5 GB image limit counts every image. D013 dropping AGE shrinks Postgres from about 3.2 GB to about 0.6 GB. D003 (database outside the cap) is still open against the organisers' written answer.
- Anonymity (`docs/anonymity.md`): no institute name, member names, roll numbers or paths in anything that ships. This file cites ordinance clause numbers only.

---

## 14. Known gaps and risks, in one list

1. Nothing above the engine is wired: no Postgres, HTTP API, Professor turn, event bus or frontend on this branch.
2. Two belief models (`app/student_state.py` max-ratchet and `kt_engine`) coexist until A1 picks one.
3. `update_mastery` and `adapt` signatures from D010 are not built.
4. KT constants are unfitted; under the `baseline` gate the routine gate can open on a failed quiz, the dual gate is unreachable for a student steady at the goal's level, and about 35% of "proven" topics fall under the harness bar. The `d017` bar and Elo proves far less (Elo is per topic, not per card) and its false-proven rate is not yet judged.
5. RA4KT adds nothing over the baseline except near the target (one scenario, default `beta_link`); not checked against its paper; no frontier check run.
6. 934 of 1,583 topics have no question and 1,281 have fewer than 3 quick ones, so they cannot be checked or proven, or their checks repeat a question. The question bank is stream 4's.
7. Card ids differ between harness and engine; 17 of 37 harness cards have no engine card; goals exist only for SDE and AI; no branch-aware catalogue.
8. Milestones loaded, never planned. Strengths not mapped to electives. SIMILAR_SUBSTITUTE edges loaded, unused. Conformal widths are constants.
9. `replan()` in `app/` has no caller outside tests; `question` and `question_skill` are seeded but unread; `llm_pick` keeps picks alphabetically.
10. Board answers: the prototype grades them in browser TypeScript, which grading and the leak check cannot trust. Default: grade on the server, the browser only draws (T008 note, ProfessorTurn_v1 Q10).
11. `scripts/anonymity-check.sh` fails on five old commits carrying `Co-Authored-By` lines on main; clearing them means rewriting main's history before a submission push (T003).
12. Live LLM runs: explanations were run live on three students (section 8.8). R1's two LLM arms still need a key, a model and a call budget from the user.
13. Under `i502` with V7, the planner's read-time projection re-runs the proof rule and can show a topic as not proven that the store keeps as proven (checked 15 Nov). Not fixed.
14. T3 holds, the repair prune and `t3_unlock` still read the baseline routine gate under `d017` and `i502`, so a topic can open its dependents under one rule and be proven under another.
15. I-502 recommendation 2 says keep the V7 gate as the proof rule until the question bank grows; the `i502` preset uses the Elo bar. That is the leads' call.
16. The simulator fixes each week's items at the start of the week and never sends a `module_completion` event, so mid-week re-plans and newly due reviews wait a week, and T3 comes only from a passed course in the prior.
17. Other branches are planned with CSE rules, and the three-level view (D018) is not used by the prototype.

---

## 15. Decisions and proposals waiting on someone

| Item | Who |
| --- | --- |
| D009 and D010 (cards and engine interfaces; T007) still `proposed`; D010 and the T007 note are on this branch only, not main | tech-2 to move; product lead and tech lead to say yes |
| Failing-leaf blocks Proven | product lead |
| `next_step` order: D009 against HOME-09 | both PS leads |
| Which T3 unlock rule is the default (`routine`, `proven`, `bridge_pass`) | tech-2 proposes `routine`; tech lead |
| Gate every topic on its prerequisites, not only completed-but-unproven ones | product lead and tech lead |
| Does sim-1 need prerequisite links between cards, or leaf-level truth? | tech-2 answers tech-pm; sim-1 freezes 17 Nov |
| Which CP-SAT is "R1's planner": `app/planner` or `prototype_1_3/macro.py` | T010 R1 |
| Medium evidence earns half points; mock rounds in the MVP; cut-offs for strong and medium grades; card list; AI engineer as own journey | product lead and tech lead (`ops/status.md`) |
| Half credits in the plan schema | tech-3 (T014) |
| D016 (goal graphs) and D018 (three levels for the student, proposed 15 Nov by tech-2, taken by tech-1) need the product lead's yes on what the student sees | product lead |
| D017 picks (Elo proof bar, wheel-spin, review ladder) and the `i502` additions: the cost is about 4 more checks per card, and I-502 #2 argues against switching the proof rule yet | tech-2, then tech lead |
| ME graph: goal nodes, Datalab OCR override | product lead and tech lead (T015, D014) |

---

## 16. How to run and check everything

```bash
# tests (repo root; the app, engine and kg counts below are from 14 Nov and were not rerun)
.venv/bin/python -m pytest -q tests                              # app/: 83 passed, 1 skipped
.venv/bin/python -m pytest -q engine/tests                       # 23 passed (8 need the pulled graph and students)
.venv/bin/python -m pytest -q experiments/prototype_1_3/tests      # 247 passed (15 Nov), about 4 minutes
.venv/bin/python -m pytest -q experiments/kg/tests               # 23 passed

# pull other streams' data
experiments/kg/pull.sh [ref]                                     # default origin/wbs/4.1-knowledge-graphs, into git-ignored base/ (now fa769de)
experiments/prototype_1_3/pull_students.sh

# demos and runs
.venv/bin/python -m experiments.prototype_1_3.demo                 # strong vs weak quiz; T5-T7; T3; T4; coverage
.venv/bin/python -m experiments.prototype_1_3.demo --method baseline
.venv/bin/python -m experiments.prototype_1_3.bench                # timings
.venv/bin/python -m experiments.prototype_1_3.real_run --n 63 --weeks 6 --seed 0
.venv/bin/python -m experiments.prototype_1_3.full_run --students S028 --weeks 4 --preset d017   # presets: baseline, d017, i502
RUN_LIVE_LLM=1 LLM_MODEL=... .venv/bin/python -m experiments.prototype_1_3.demo
```

Repo checks: `scripts/overlap-check.sh`, `scripts/decisions-index.sh --check`, `scripts/context-budget.sh`, `scripts/anonymity-check.sh`. Brain: `entire brain recall "<question>" --json`.

---

## 17. File map and sources

| Area | Where |
| --- | --- |
| Baseline pipeline | `app/pipeline.py`, `app/service.py`, `app/planner/{problem,model,solve,conflicts}.py`, `app/validator/check.py`, `app/llm/{client,parse,schemas,explain}.py`, `app/student_state.py`, `app/tagging.py`, `app/graph/store.py`, `app/models.py`, `app/seed.py`, `alembic/versions/0001_*` |
| Engine contracts | `engine/{cards,diagnose,next_step,check,types}.py`, `engine/data/{cards,graph}.sample.json`, `engine/tests/` |
| Adaptation prototype | `experiments/prototype_1_3/` (`orchestrator`, `kt_engine`, `kt_variants`, `kt_bench`, `normalizer`, `triggers`, `micro`, `macro`, `divergence`, `coverage`, `rules`, `ordinance`, `verify`, `narrate`, `event_store`, `graph`, `realdata`, `real_run`, `full_run`, `settings`, `viewer_build`, `course_alias`, `stats`, `schemas`) |
| Graph variants | `experiments/kg/` |
| Decisions | `ops/decisions/` D009, D010, D011, D013, D014, D015, D016, D017, D018; `ops/insights/I-502-tier12-recommendations.md`; `docs/DECISIONS.md` (planner build decisions 1 to 34); `docs/LLM_VS_DETERMINISTIC.md` |
| Research notes | `docs/reading/adaptation.md`, `docs/reading/adaptation_implementation.md` (include the six changes of 2026-11-12 and spec A for RA4KT) |
| Prototype's own notes | `experiments/prototype_1_3/README.md` (T3, T4, coverage, findings, real data, not built); `ADAPTIVITY_ARCHITECTURE.md` (the adaptation loop, checked against the code); `PROTOTYPE_FULL.md` (data counts, runs, D017 pilots); `KG_THREE_LEVELS.md`, `KG_L3_AUDIT.md`, `KG_SPLIT_PLAN.md`, `EXTERNAL_DATA_NEEDS.md` (for stream 4) |
| Short tracked map | `docs/reading/implemented_architecture.md` |
| Architecture drafts (proposals) | `docs/architecture/` on `wbs/2.3-architecture-v1`: `architecture_overview_v1.md`, `architecture_deep_v1.md`, `deep/1` to `deep/4`, `ProfessorTurn_v1.md`, `ProfessorTurn_integration_v1.md`, `ProfessorTurn_v1_wiring.md` |
| AI-native blueprint (proposal, untracked on tech-pm's laptop) | `docs/blueprint/ai-native-blueprint.md` |
| Product definition | `docs/product.md` and `docs/product/` (cards, journeys, surfaces, students) |

Not verified in this write-up: LiteLLM 1.108.1 against the 2026 security advisories; the exact current fields of the Professor-turn drafts, which are proposals still changing.
