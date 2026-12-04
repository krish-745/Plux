# Prototype 2: state, mastery and onboarding engine (tech-2, 2026-11-23)

Replaces prototype 1's hard-coded belief buckets, Elo proof number and review ladder with one Bayesian IRT ability per topic, coupled with FSRS-6 memory. Adds a full onboarding pipeline: a precision-weighted starting guess from grades, prerequisites, the student's own level, and onboarding spreading; an adaptive diagnostic; a skill map; and three nightly batch jobs that learn from the answer log. Status: built. Every input and all state live in Postgres.

FSRS-6 starts on its stock weights and is tuned later on real answers. Prototype 2 is its own core loop and imports nothing from prototype 1.

Read together with `ONBOARDING.md` (the onboarding design and evaluation) and `README.md` (how to run it).

---

## 1. What it replaces

| Today (prototype 1) | Prototype 2 |
| --- | --- |
| `normalizer.py`: signal-type weights, `exp()` penalties, scores as 0 to 1 | Evidence step: each answer becomes right/wrong plus a weight |
| Beta belief buckets plus the HMM `p_mastery` | One ability per topic: a mean θ and an uncertainty σ² |
| Elo `elo_theta` plus the V7 gate or bar + Elo | One Proven rule on the cautious ability, plus CARD-09 |
| `calibrate()` item difficulty (0 for everything) | Question difficulty from Postgres (`kg_questions.difficulty`), frozen seeds, and nightly batch calibration |
| `FORGET_RATE` 0.002/day and the 1, 3, 7 … ladder | FSRS-6 memory per topic (D, S, R), which sets review dates and widens σ² as you forget |
| Hard-coded prior (one grade, else prerequisites' mean θ, else nothing) | Precision-weighted combiner: grades, programme rule, one-way prerequisites, the student's own level, onboarding spreading, and claims |

---

## 2. State per (student, skill)

```
mastery:  theta, var                     # how good you are, and how unsure we are
memory:   fsrs_S, fsrs_D, last_review_at # FSRS-6 stability, difficulty, last review day
proof:    passed_items[], last_was_miss, n_answers
status:   new | practising | proven | due
prior_source, b_ref, due_at, updated_at, engine_version
```

---

## 3. Data in Postgres

Read (stream 4's KG):
- `kg_questions`: `difficulty` (1 to 10) and `format` (MCQ, multi-select, numeric, open).
- `kg_answers`: MCQ options, so the guessing floor can be 1/n_options.
- `tests` edges, question to topic, with weights.
- `requires` edges, for prerequisites.
- Topics, mapped to their courses through `part_of` edges and the recursive `kg_node_courses` view.
- `kg_skill_canonical`: canonical skill ids, so duplicates share one state.
- `kg_goals` and `needs` edges: goal → target skills with weights.
- `kg_courses`: course type (Core), semester, programmes.

Written (new tables, stream 5):

| Table | Holds |
| --- | --- |
| `p2_config` | Versioned constants (section 8), one row active. The defaults are inserted as version 1 |
| `p2_fsrs_params` | Versioned sets of the 21 FSRS-6 weights; one is marked active. Starts with the stock defaults |
| `p2_student` | One row per student, with `fsrs_scale` (the tuner's per-student stability multiplier, default 1.0) |
| `p2_course_grade` | One row per course attempt, keyed by student, course and completion time. Stores grade 0–1, the term when known, source (`record` or `you_said`), and when the grade was recorded. |
| `p2_student_profile` | Append-only: programme, year, semester, not_passed courses, hours_per_week, session_minutes, constraints. The latest row recorded by a moment is the profile at that moment |
| `p2_goal` | Append-only: the latest row per (student, goal, recorded_at) says whether a goal is active then, and whether it is the leading goal |
| `p2_claim` | Append-only: the latest row per (student, target, recorded_at) is a self-report level (`confident`, `rusty`, `never`, or `withdrawn`) |
| `p2_topic_state` | The block in section 2, one row per student and skill |
| `p2_answer_log` | Append-only, one row per (event, skill): question, topic, right/wrong, hints, time, attempt, weight; θ and σ² before and after; R at that moment; the FSRS grade; due date before and after; config version, FSRS version, student scale, item version, context (`practice` or `onboarding`), and `fsrs_from_course` |
| `p2_item_seed` | One row per question: the starting difficulty from stream 4's rank, written once and never changed |
| `p2_item_version` | Versioned sets of calibrated question difficulties; one active. Version 1 is empty: every question at its seed |
| `p2_item_param` | Per (version, question): the calibrated b, its uncertainty, and answer count |

No foreign keys into `kg_*` tables. A graph reload must never delete student state. The engine checks ids itself.

---

## 4. Modules (`experiments/prototype_2/`)

| File | Does |
| --- | --- |
| `config.py` | Every constant the engine uses, as a frozen dataclass `Config`. Versioned in `p2_config` |
| `item_params.py` | Question → (a, b, c); a skill's reference difficulty `b_ref`; the versioned `ItemBank` |
| `evidence.py` | One event → list of observations (skill, y, weight), for answers and aggregate scores |
| `prior.py` | Where a skill's ability starts: the typical-student start plus precision-weighted pulls (`ONBOARDING.md` 4) |
| `belief.py` | The weighted 3PL ability update (one Laplace step per observation) |
| `memory.py` | FSRS-6, one review at a time, with the forgetting-to-fog coupling |
| `mastery.py` | The `SkillState` dataclass and the status transition rules |
| `engine.py` | `Core` (the pure per-event logic), `Engine` (the live Postgres wrapper), `replay`, `View` |
| `store.py` | All Postgres reads and writes. The only module that talks to the database |
| `calibrate.py` | Nightly question calibration: versioned difficulties, anchored (section 13) |
| `tuner.py` | Batch FSRS-6 weight re-fit behind an adopt-if-better guard (section 6.7) |
| `onboarding.py` | Stage A facts, onboarding answers, the skill map and the reveal (`ONBOARDING.md`) |
| `diagnostic.py` | The onboarding check: which question next, and when to stop (`ONBOARDING.md` 5) |
| `prior_fit.py` | Nightly re-fit of the starting-guess settings behind a held-out guard (`ONBOARDING.md` 4.6) |
| `eval_onboarding.py` | The onboarding evaluation on made-up students (`ONBOARDING.md` 9, 13) |
| `schema.sql` | The `p2_*` table definitions. Re-runnable (CREATE IF NOT EXISTS, ALTER ADD IF NOT EXISTS) |

---

## 5. Event types

### 5.1 `AnswerEvent`

One question answered. Fields include the result, a timezone-aware answer time, the attempt number, time spent, expected time, and context. When available, also send `session_id`, timestamped `hint_events` of kind `nudge` or `step`, and `revealed_at`. Timed help applies only to answers submitted at or after it. The older `hints` count still works when timed receipts are absent. The sender starts attempt numbering at one for each new question opportunity, including a later review.

- **"I haven't covered this"** (`not_covered = True`): a miss at full weight, guessing floor c set to 0, FSRS grade Again. Time and hints are ignored. Never a rapid guess.
- **Context tag**: `onboarding` answers are tagged so reports, the evaluation and the nightly fits can tell them apart. Onboarding answers also spread along prerequisites (section 11). It does not change the maths.
- A retry earns partial IRT weight, starting at 0.25 for a numeric question and 0.125 for a choice question. Each further retry halves that weight. A revealed answer is logged as practice without ability evidence.

### 5.2 `AggregateEvent`

A total score on a paper (exam, assignment, project): a share right, the paper's weight, the paper's skills and their shares, and an optional median difficulty. The share right counts as one observation per skill at the paper's difficulty, weighted by the paper's weight times the skill's share.

Total scores never count as FSRS reviews and never prove a skill. They move ability only. Proof needs passes on real questions (CARD-09).

---

## 6. How each part works

### 6.1 Question parameters (`item_params.py`)

- **Difficulty b**: the question's calibrated value from the active `p2_item_version`, or its frozen seed from `p2_item_seed`. The seed is `b = (difficulty − 5.5) / 1.5`, mapping ranks 1 to 10 onto about −3 to +3.
- **Guessing floor c** by format: MCQ `1 / n_options` (or 0.25 when options aren't stored), multi-select 0.10, numeric/short/long/proof/code 0.02.
- **Discrimination a**: 1.0 for all to start.
- **Topic reference difficulty `b_ref`**: the median b of the skill's questions under the active question version; with none, the course median, then the overall median (0).
- **`ItemBank`**: reads the active version's calibrated difficulties and the frozen seeds; calls an `on_missing` callback for a question with no seed yet (the live engine writes it to the database; replay just computes it).

### 6.2 Evidence (`evidence.py`)

- Each answer becomes y = 1 (right) or 0 (wrong). No in-between scores.
- Weight w = retry factor × hint factors × time factor × tag weight. Nudges multiply weight by 0.7 each and worked steps by 0.4 each. The time factor is 1, dropping gently when the answer took much longer than expected (`exp(-γ × (ratio − slow_ratio))`). The tag weight is the question-to-skill weight from the KG.
- Rapid guess (time/expected < 0.15, and wrong): w = 0, dropped.
- Unassisted first submissions can count toward proof and FSRS recall. Assisted successes can schedule a short follow-up. They do not lengthen the FSRS interval. The skill view exposes distinct independently missed questions since the last independent pass.
- A question tagged to three skills gives three observations, one per skill.
- Total scores (exam, assignment, project): the share right becomes one observation per skill at the paper's median difficulty, each weighted by `paper_weight × skill_share`.
- Module completion is never evidence.
- Hints lower the weight w, never a. Lowering a would flatten the curve, so a strong student's hinted right answer would move θ more than an unhinted one.

### 6.3 Starting point (`prior.py`)

The starting guess is worked out when a skill first needs a state and written only at that moment. It is never stored separately: replay recomputes it from the raw facts recorded by the event's time.

**The rule (ONBOARDING.md 4):** work on relative ability r = θ − b_ref. Every skill starts from the typical student, r ~ N(μ_pop, σ_pop²). Each source gives what r would be from that source alone (a mean m_i and a fog v_i); the sources are combined as independent precision-weighted pulls:

```
P    = 1/σ_pop² + Σᵢ (1/vᵢ − 1/σ_pop²)
r₀   = ( μ_pop/σ_pop² + Σᵢ (mᵢ/vᵢ − μ_pop/σ_pop²) ) / P
var₀ = max(1/P, var_floor_prior)
```

Then θ₀ = b_ref + r₀ and var₀ = min(var₀, var_max).

**Sources** (all numbers in `p2_config`, all refit by the nightly prior fit):

| Source | Pull (mean m, fog v) |
| --- | --- |
| **Course grade** g in a course that teaches the skill | m = μ_pop + ρ·σ_pop·z(g), v = σ_pop²·(1 − ρ²); ρ = ρ_grade × depth; z = (g − ḡ)/s_g |
| **Programme rule**: earlier compulsory course, grade unknown | The grade pull at z = z̄_pass (the mean z of passers), widened by the passers' spread, scaled by π_taken |
| **Tested prerequisite** (one-way) | m = μ_pop + ρ·(r_p − μ_pop); ρ = ρ_pre_down when weak, ρ_pre_up when strong. A weak basic says a lot, a strong one little |
| **The student's own level** (per area or overall) | A precision-weighted mean of their tested relative abilities, shrunk toward μ_pop by a pseudo-count n₀. Per-area first (ρ_self_area), overall as fallback (ρ_self_all) |
| **Onboarding spreading** (section 11) | Down-weighted answers from related tested skills, applied as belief updates at the untested skill's scale |
| **Self-report claim** (only after the product lead's yes; `claims_pull = False` by default) | Per level: confident (+0.5, wide), rusty (0, wide), never (−1.0, narrow) |

A source no surer than the population start (v ≥ σ_pop²) adds nothing.

**Course memory event (ONBOARDING.md 4.5):** Finishing a course starts the FSRS card at the latest course end date. A good grade (≥ 0.85) starts at Easy, middling (≥ 0.60) at Good, weak at Hard. The card's stability is multiplied by `course_memory_mult`. From then on, forgetting before the first answer is counted through FSRS only (the old 0.002/day goes).

**`prior_mode`**: `combined` (live; all sources), `strongest` (the single surest source only), `legacy` (the old if-else rule; the evaluation's baseline arm).

### 6.4 Ability update (`belief.py`)

For one observation (y, w) on a question (a, b, c):

```
var  = min(var_max, var_eff + process_noise)                 # process noise: you may have learned
L    = sigmoid(a (theta - b));  P = c + (1 - c) L            # chance of a right answer
grad = w a (y - P) (1 - c) L (1 - L) / (P (1 - P))
info = w a² (1 - c)² L² (1 - L)² / (P (1 - P))
```

Then 2–3 Newton steps on the log posterior (a Gaussian prior around the old theta times the weighted 3PL likelihood), clamped by `max_step` (2.0). The final var = 1 / (1/var + info) read at the posterior mode (Laplace). With one step, theta matches the textbook update exactly.

`var_eff` is the uncertainty with forgetting added in (6.5). Forgetting is counted once, through FSRS; there is no separate per-day noise term.

### 6.5 Memory (`memory.py`, FSRS-6)

- The card starts at the skill's first assessed answer (or at a finished course, section 6.3).
- The first answer each UTC day on a skill is an FSRS review; later answers that day only update ability.
- **Recall grade:** wrong → Again; right but slow → Hard; right → Good; right, fast, on a question harder than θ → Easy. A correct retry or assisted answer requests a short follow-up instead of an FSRS grade. A later independent recall can settle that follow-up.
- **Recall:** R(t) = (1 + factor · t / S)^(−w₂₀), the FSRS-6 curve with its learned decay. `factor` is `0.9^(1/decay) − 1`. The per-student `scale` stretches stability (fitted by the tuner; 1.0 until then).
- **Coupling (worked out when read, never stored):** var_eff = min(var_max, var + κ × (1 − R(t))). Forgetting makes us less sure; it does not lower θ.
- **Next review:** the FSRS interval at desired retention 0.90 sets `due_at`.

**MemoryState:** `(s: float, d: float, last_review_at: datetime)` — stability in days, difficulty 1 to 10, and the last review time.

**Fsrs class:** takes the 21 weights and a per-student `scale`. Methods: `start(grade, at)`, `review(m, grade, at)`, `recall(s, days)`, `recall_at(m, now)`, `interval_days(m, retention)`, `due_at(m, retention)`.

### 6.6 Status (`mastery.py`)

```
new  -> practising        first observation that counts (w > 0)
practising -> proven      sigmoid(a_ref (theta - 0.674 sqrt(var_eff) - b_ref)) >= 0.80
                          AND >= 2 different questions passed AND latest answer not a miss
proven -> due             now >= due_at (worked out when read; the stored status stays "proven")
due -> proven             the due review passed: FSRS sets a new due_at
due -> practising         the due review failed: passed_items cleared, proof starts again
```

Proven stays Proven until a due review fails. Time alone never removes Proven; it only makes the topic due. Total scores never prove a skill or settle a due review: only single-question answers do (CARD-09).

**SkillState dataclass:** `(student_id, skill_id, theta, var, b_ref, memory, passed_items, last_was_miss, n_answers, status, due_at, prior_source, updated_at)`.

### 6.7 Tuning (`tuner.py`)

- A batch job (for example nightly) once `p2_answer_log` has ≥ `tune_min_reviews` (1000) reviews; never on each answer.
- Groups reviews by (student, skill) into cards. Cards a finished course started are dropped (their first logged review is not the card's real start).
- Students are split by a stable hash: most fit, the rest held out (`tune_held_out_share` = 0.25).
- Starts from the active 21-weight FSRS-6 vector and refits nine weights on the fit group (`engine/fsrs.py` `fit_pooled`). The other twelve retain their active values.
- A new set goes live only if held-out log loss improves on both the active weights and the fixed ladder by more than 0.002 nats (`engine/fsrs.py` `adopt_if_better`). It becomes a new active row in `p2_fsrs_params`.
- Then each student's stability scale (`engine/personal.py` `student_scale`) is fitted against the now-active weights and written to `p2_student.fsrs_scale`.

---

## 7. One answer, start to finish

1. **Load** the topic states for the question's skills and the question's (a, b, c) from Postgres.
2. **Canonicalise** the question's skill tags through `kg_skill_canonical`.
3. **Turn the event into observations** (y, w per skill).
4. For each skill:
   a. If the skill has no state, work out the **starting guess** from the student's raw facts recorded by this moment (grades, profile, tested prerequisites, own level, spreading, claims).
   b. Work out **var_eff** from FSRS recall.
   c. Add **process noise**, run the **ability update** (Newton steps).
   d. If this is the first answer today and w > 0, apply the **FSRS review** (start or update the card).
   e. Apply the **status rules** (Proven / due / practising transitions).
5. **Write** the new state and one log row per skill, in one transaction.
6. **Return** the new states and status changes to the orchestrator.

An event id already in the log is ignored (safe to resend). Events must arrive in time order per skill.

Reading a topic without a new answer (screen, planner) works out var_eff, cautious mastery and whether it is due from the stored state and today's date. Nothing is written.

---

## 8. The `View` (what the screen reads)

```python
View(student_id, skill_id, status, theta, var, mastery, cautious, recall, due_at,
     n_answers, passed_items, prior_source, state)
```

- **status**: `new`, `practising`, `proven` or `due` (due is computed from stored proven + due_at ≤ now).
- **mastery**: chance of passing a typical question (sigmoid(a_ref × (θ − b_ref))), no guessing.
- **cautious**: the same at the lower edge of the 75% band (what Proven is judged on).
- **recall**: FSRS recall now (1.0 before the first answer).

`Engine.read(student, skill, now)` returns one `View`. `Engine.read_many(student, skills, now)` reads the student's facts and states once and returns many. `Engine.read_all(student, now)` returns every skill the student has a state for.

---

## 9. Constants (all in `p2_config`, all versioned)

| Constant | Value | Why |
| --- | --- | --- |
| `diff_mid`, `diff_scale` | 5.5, 1.5 | Maps ranks 1 to 10 onto about ±3 |
| `a_default` | 1.0 | No data to fit it |
| `c_mcq_default` / `c_msq` / `c_open` | 0.25 / 0.10 / 0.02 | Chance of guessing right, by format |
| `hint_factor` / `step_hint_factor` | 0.7 / 0.4 | IRT weight per nudge or worked step |
| `retry_weight` / `retry_decay` / `choice_retry_factor` | 0.25 / 0.5 / 0.5 | Partial IRT weight for successive retries and the additional choice-format discount |
| `assisted_follow_up_hours` | 24 | Short check after a correct aided response |
| `slow_ratio` / `slow_gamma` / `time_factor_floor` | 1.5 / 0.10 / 0.3 | A slow answer's weight drops gently |
| `rapid_ratio` | 0.15 | Below this and wrong: a random click, w = 0 |
| `fast_ratio` | 0.5 | Right, this fast, on a hard question: FSRS grade Easy |
| `process_noise` | 0.045 per answer | Lets it follow a learning student |
| `newton_steps` / `max_step` | 3 / 2.0 | Fixed Newton steps, clamped |
| `forget_kappa` | 1.0 | Full forgetting brings var back near the cap |
| `desired_retention` | 0.90 | FSRS default |
| `a_ref` / `lcb_z` / `proven_bar` / `proven_min_items` | 1.0 / 0.674 / 0.80 / 2 | The Proven rule's threshold and requirements |
| `var_max` | 1.0 (= σ_pop²) | The fog ceiling everywhere |
| `mu_pop` / `sigma_pop` | 0.0 / 1.0 | Typical student; how much students differ |
| `var_floor_prior` | 0.35 | No mix of sources is surer than about one strong test |
| `rho_grade` / `depth_default` | 0.5 / 1.0 | How well a grade predicts a skill; depth (the graph has none yet) |
| `grade_mean` / `grade_sd` | 0.70 / 0.15 | Grade spread when a course's own spread is unknown |
| `z_max` / `z_pass` / `z_pass_var` | 2.5 / 0.2 / 0.8 | Grade z-score cap; passers' mean z and spread |
| `pi_taken` | 0.9 | Chance an earlier compulsory course was really passed |
| `rho_pre_down` / `rho_pre_up` | 0.6 / 0.2 | Prerequisite pulls: weak down firm, strong up gently |
| `rho_spread_up` / `rho_spread_down` | 0.4 / 0.4 | Onboarding spreading (section 11) |
| `spread_fade` / `spread_hops` | 0.5 / 3 | Spreading fades per hop, stops at 3 |
| `self_n0` / `rho_self_area` / `rho_self_all` | 5.0 / 0.5 / 0.3 | The student's own level (section 6.3) |
| `claims_pull` | False | Claims order the diagnostic only, until the product lead agrees |
| `course_memory_mult` | 1.0 | A course counts like this many reviews |
| `grade_easy` / `grade_good` | 0.85 / 0.60 | FSRS grade the course card starts at |
| `item_var0` / `item_newton_steps` / `item_max_shift` | 1.0 / 5 / 1.5 | Question calibration (section 13) |
| `tune_min_reviews` / `tune_held_out_share` | 1000 / 0.25 | Tuner guard |
| `prior_fit_min_first` / `prior_fit_held_out_share` / `prior_fit_min_gain` | 200 / 0.25 / 0.002 | Prior fit guard |
| `diag_max_questions` / `diag_max_seconds` / `diag_per_area` | 12 / 600 / 2 | Diagnostic caps (section 10) |
| `diag_stop_var` / `diag_formats` | 0.65 / `mcq,msq,short,numeric` | Diagnostic stop bar and allowed formats |
| `diag_prereq_hops` / `diag_prereq_weight` | 2 / 0.5 | Diagnostic pool: prerequisites added with goal weight × 0.5^hops |
| `known_cautious` | 0.70 | Probably known: cautious mastery at or above, not Proven |

---

## 10. Onboarding: the diagnostic (`diagnostic.py`)

The diagnostic asks 12 quick questions (or 10 minutes, whichever comes first) to map a student's starting position against their goals.

### 10.1 The pool

The goal's target skills (through `needs` edges) plus their prerequisites up to `diag_prereq_hops` (2). For several goals, the leading goal comes first; with none leading, goals take turns question by question. For a goal with no `needs` edges, the pool is the skills of the current and next semester's compulsory courses.

### 10.2 The pick

1. **Skill:** the pool skill with the largest goal-weighted fog: `w_goal × var_eff`. Ties go to claimed skills first (to catch overclaimers early), then by a fixed hash. At most `diag_per_area` (2) questions per skill area (a course), so the whole goal is covered.
2. **Question:** on that skill, a quick format only (mcq, msq, short, numeric), not asked before. The one with the most information at the current θ (3PL Fisher information from `belief.grad_info`). Ties are broken by a hash of (student, question).
3. **"I haven't covered this"** is always offered.

### 10.3 When to stop

The first of these ends the check:
- every pool skill's fog is under `diag_stop_var` (0.65);
- the question cap is reached;
- the time cap is reached;
- no question is left.

### 10.4 `Status` and `Pick`

```python
Status(asked: int, seconds: float, done: bool, why: str | None)   # why: cap | time | clear | empty | None
Pick(skill_id: str, question_id: str, format: str, goal_id: str, reason: str)
```

---

## 11. Onboarding: spreading answers along prerequisites

During onboarding, right answers on skill k pull up k's **untested** prerequisites; wrong answers or "haven't covered" pull down **untested** skills built on k.

Each such answer reaches the untested skill as a **down-weighted answer on that skill's own scale**: the same right or wrong, at the question's difficulty relative to its own skill (b − b_ref of the answering skill), with weight `w × ρ_spread × fade^(hops−1)`, stopping at `spread_hops` (3), and no learning noise. They are applied to the combined start (section 6.3) after the precision-weighted pull, and the fog floor is applied again.

Only answers tagged `onboarding` spread. Spreading stops once a skill has its own answer. Spreading can never make a skill Proven: only the skill's own answers count toward Proven. The reverse directions do not pull.

---

## 12. Onboarding: Stage A, skill map and reveal (`onboarding.py`)

### 12.1 Stage A facts

`Onboarding.save_facts(student, at, ...)` saves the raw facts the student enters (programme, year, semester, goals, claims, grades, hours, constraints), each stamped with `at` and its source. Fields left `None` are not touched. Stage B (later) adds more facts; because starting guesses are worked out from raw facts when needed, a skill with no answer yet picks up the new facts at once.

### 12.2 Onboarding answers

`Onboarding.answer(student, question_id, correct, at, ...)` sends the answer through the normal `Engine.on_event` path with `context="onboarding"`. There is no separate onboarding belief and no double counting.

### 12.3 The skill map

`Onboarding.skill_maps(student, now)` returns one `SkillMap` per active goal (leading first). Each goal skill is sorted into a group:

| Group | Rule | In the plan |
| --- | --- | --- |
| **Proven** | status `proven` or `due` | Skipped; reviews when FSRS says due |
| **Probably known** | cautious ≥ `known_cautious` (0.70), not proven | A short placement check when the student reaches it |
| **Ready** (the frontier) | not known, and every prerequisite Proven or Probably known | Week 1 starts here |
| **Locked** | a prerequisite still Ready or Locked | Later, in prerequisite order |

Each `Entry` holds: skill_id, group, goal weight, `View`, and (for Locked) the prerequisites not yet known.

### 12.4 The reveal

`Onboarding.reveal(maps)` → one line per goal: `"You're N skills from {goal}."`, where N = Ready + Locked. A goal with no skill map in the graph says so.

---

## 13. Question calibration (`calibrate.py`, nightly batch)

Every question needs a difficulty b. Two jobs: a starting guess, and slow correction from real answers.

**Starting guess (seed).** Stream 4's model rating (`kg_questions.difficulty`, 1 to 10) becomes b = (rank − 5.5) / 1.5 the first time the engine sees a question, and is written to `p2_item_seed`. It never changes after that: the rank is relative and shifts whenever stream 4 adds questions, and a graph reload must not undo calibration.

**Slow correction (`calibrate.py`).** Each answer is a match between a student and a question:

1. A question starts from its difficulty in the active version (or its seed) with uncertainty `item_var0` (1.0).
2. Every answer logged since the last run counts, with the student's logged ability and uncertainty. The student's uncertainty lowers what the answer says about the question: a_eff = a / √(1 + π a² var / 8).
3. Fixed Newton steps on b: the 3PL likelihood times a Gaussian prior around the old b. Unsure questions move a lot, sure ones barely; never more than `item_max_shift` (1.5) per run. No time noise: a question does not change, only our knowledge of it.
4. **Anchor**: shift every question by the same amount so the bank's mean (b − seed) is zero. Questions move against each other, never all together, so mastery keeps its meaning.
5. The result is a new numbered `p2_item_version` and becomes active. The engine reads the active version when it starts; each log row records `item_version`, so replay stays exact.

**Why the speed limit `item_max_shift` = 1.5:** a quarter of the −3 to +3 scale. If a question really is that far off, the evidence keeps coming over a few nights; if it was a fluke, the damage is capped.

---

## 14. The nightly prior fit (`prior_fit.py`)

A coordinate search over the starting-guess settings, replaying every student's first counted answer on each skill (the first answer while the skill was still `new`) and scoring by weighted log loss.

1. Students are split by a stable hash: most fit, the rest held out.
2. 10 parameters are searched: `mu_pop`, `sigma_pop`, `rho_grade`, `rho_pre_down`, `rho_pre_up`, `rho_self_area`, `rho_self_all`, `rho_spread_up`, `rho_spread_down`, `course_memory_mult`.
3. The fit goes live (a new active `p2_config` version, never an edit) only if it beats the active settings on the held-out group by at least `prior_fit_min_gain` (0.002).
4. Below `prior_fit_min_first` (200) first answers it does nothing.
5. `var_max` is tied to `sigma_pop²` throughout the fit, so they never disagree.

---

## 15. Replay

`replay(conn, student_id)` rebuilds a student's states from `p2_answer_log` and the recorded facts alone, each event with the config version, FSRS weights, student scale and question difficulties it was originally applied with. Writes nothing.

**Replay invariant:** same answers, same result, always. Each log row records its `config_version`, `fsrs_version`, `fsrs_scale`, `item_version` and `context`, so the replay uses the same settings even after a nightly job changes them.

`ReplayCache` shares the graph, configs, FSRS weights and question versions across replays.

---

## 16. The `Engine` and `Core`

**`Core`** holds the per-event logic with no database access: observations, prior inputs, new state, one-step update, and the view. It takes a `KG`, `Config`, FSRS weights, and an `ItemBank`. The live engine and replay share it exactly.

**`Engine`** wraps `Core` with Postgres: `Engine.__init__(conn)` runs migrations, reads the active config, FSRS weights, seeds items, and builds a `Core`. Methods:

- `on_event(e)`: one event in one transaction. States are locked (`FOR UPDATE`), updated, and logged. An event id already in the log is ignored.
- `set_grades(student, grades, source, recorded_at)`: insert or update course grades.
- `read(student, skill, now)`: one `View`, nothing written.
- `read_many(student, skills, now)`: several `View`s, one database round-trip for facts and states.
- `read_all(student, now)`: every skill the student has a state for.

**`StudentContext`**: the facts, a state getter, all tested states, and the onboarding spreading rows, all at one moment. The live engine reads from Postgres with optional locking; replay builds it from its own dictionary.

---

## 17. Tests

All tests run on Postgres (no skipping without it):

- **Behaviour tests** (`test_engine.py`): hints and retries update ability separately from independent recall; a later recall settles a short follow-up; a pure guesser never reaches Proven; forgetting leaves proof due for review; replay reconstructs the stored state.
- **Math tests** (`test_math.py`): ability update correctness, FSRS agreement with engine/fsrs.py, 3PL properties.
- **Calibration tests** (`test_calibrate.py`): the nightly calibration on synthetic data.
- **Tuner tests** (`test_tuner.py`): the FSRS re-fit path.
- **Prior tests** (`test_prior.py`): the combiner, each source in isolation, spreading, the student's own level, the fog floor.
- **Onboarding tests** (`test_onboarding.py`): Stage A facts round-trip, the diagnostic picker, the skill map groups.
- **Prior fit tests** (`test_prior_fit.py`): the nightly prior fit path, the held-out guard.
- **Replay** (`test_engine.py`): rebuilding every state from `p2_answer_log` alone matches the stored states.

---

## 18. What the build settled

- **A "topic" is a canonical leaf skill.** Mastery is tracked on skills (`kg/SCHEMA.md`). Duplicate skills share one state through `kg_skill_canonical`.
- **Total scores never count as FSRS reviews and never prove a skill.** They move ability only. Proof needs passes on real questions (CARD-09).
- **The new var is read at the new ability.** The Newton steps end with var = 1 / (1/var + info) at the posterior mode (Laplace). With one step, theta matches the textbook update exactly.
- **MCQ guessing floor is 1 / number of options** when the options are stored, else 0.25.
- **No foreign keys into kg_* tables.** A graph reload must never delete student state. The engine checks ids itself.
- **Each log row records the config version, FSRS version, student scale and item version it ran with,** so replay rebuilds every state exactly, even after a nightly job changes the weights.
- **Events must arrive in time order** per skill, and an event id already logged is ignored.
- **Raw facts are stored, never computed guesses,** each with `recorded_at`. A starting guess uses only facts recorded by the event's time, so replay stays exact when Stage B adds facts later.
- **var_max = σ_pop²** everywhere. The nightly fit keeps them tied. A student with an old grade can no longer look foggier than one with nothing.
- **Course depth** defaults to 1.0 for every course. The graph has no teaching depth yet.
- **y, weight, a, b, c in the log are `double precision`.** Spreading reads them back, and replay must match live to the last bit.
- **`prior_mode`**: `combined` (live), `strongest` and `legacy` (evaluation arms only).
- **Cards a finished course started are dropped from the FSRS fit.** Their first logged review is not the card's real start.

---

## 19. Needs a yes from others

- The new Proven rule and FSRS replacing the ladder change D017 and settle D019: the tech lead and tech-pm.
- Stage A size (12 questions / 10 minutes), claims pulling, "haven't covered" outside onboarding: the product lead.
- What the screen shows (one mastery number and how sure we are): the product lead.
- The reveal (the goal may have 1,900+ `needs` skills; a weight threshold or per-topic count may be needed): product lead and tech-1 (graph).
