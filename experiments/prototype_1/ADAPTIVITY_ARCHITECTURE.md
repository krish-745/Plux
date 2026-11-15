# The adaptivity architecture of prototype 1, end to end

Stream 5 (tech-2), written 2026-11-15 on `wbs/5.1-research`, from the code at `9942153` (which includes the `i502` preset and its per-course wheel-spin), on knowledge graph `fa769de`. Updated the same day for the new graph, the graph structure (section 4.1) and the per-course wheel-spin. The tests last ran green on the graph at 247, after `realdata.load_external` was changed to accept `x_l1_*.json` skill files; they were not rerun after the `9942153` commit by this edit.

This file covers how the prototype adapts to a student, from the first belief to the re-planned week. It gives every algorithm, its formula, its constants and its exit rule, each with the file and function it lives in. It describes mechanism only. Data counts (measured on the older graph `4de3343` there; the figures in this file are on `fa769de`), run results and the history of changes are in `PROTOTYPE_FULL.md` (14 Nov), linked rather than copied. Where the two files differ, this one was checked against the code a day later.

It is an experiment. Nothing here is in `app/` or `engine/` yet, and T020 decides what moves.

---

## Contents

0. [What "current" means: the switches](#0-what-current-means-the-switches)
1. [The loop on one page](#1-the-loop-on-one-page)
2. [One answer, step by step](#2-one-answer-step-by-step)
3. [The life of one topic (state machine)](#3-the-life-of-one-topic)
4. [Layer 1: data in (graph, programme, student)](#4-layer-1-data-in)
5. [Layer 2: the belief per topic](#5-layer-2-the-belief-per-topic)
6. [Layer 3: triggers](#6-layer-3-triggers)
7. [Layer 4a: the semester plan (CP-SAT)](#7-layer-4a-the-semester-plan)
8. [Layer 4b: the weekly plan](#8-layer-4b-the-weekly-plan)
9. [Layer 4c: repairs, holds, reviews and options](#9-layer-4c-repairs-holds-reviews-and-options)
10. [Layer 5: verify, save, explain](#10-layer-5-verify-save-explain)
11. [What is carried between versions and what is derived](#11-what-is-carried-and-what-is-derived)
12. [Commands that re-solve the semester plan](#12-commands-that-re-solve-the-semester-plan)
13. [The simulator that closes the loop](#13-the-simulator-that-closes-the-loop)
14. [Every constant, and which ones are guesses](#14-every-constant)
15. [Known gaps and drift](#15-known-gaps-and-drift)
16. [File map](#16-file-map)

---

## 0. What "current" means: the switches

The prototype has five switches that change how it adapts. They are independent, and the defaults differ by entry point. Every rule below says which switch it belongs to.

| Switch | Values | Default | Where it is set |
| --- | --- | --- | --- |
| **Preset** (`settings.ACTIVE`) | `baseline`, `d017`, `i502` | `baseline` everywhere | `settings.use(name)`, `--preset` |
| **Belief engine** (`kt_variants`) | `V0_baseline` to `V7_floor_decay` | V0 in `Buddy` and `real_run.py`; **V7 in `full_run.py`** | `kt_variants.installed(cfg)`, `--engine` |
| **Repair method** | `ra4kt`, `baseline` | `ra4kt` | `Buddy(method=...)` |
| **T3 unlock** (`rules.t3_unlock`) | `routine`, `proven`, `bridge_pass` | `routine` | `Buddy(rules=...)`, `admin_change_rule` |
| **Planner clock** (`Store.now_days`) | `None` or a day number | `None`; the simulator sets it each week | `real_run.run_student` |

A preset is a bundle of six rule choices:

| Rule | `baseline` | `d017` (committed, opt-in) | `i502` (committed, opt-in) |
| --- | --- | --- | --- |
| `proof_rule` (when a topic is proven) | `baseline`: P(mastered) and a lower bound | `bar_elo` | `bar_elo` |
| `struggle_rule` (when T2 fires) | `two_of_three` | `wheel_spin` | `wheel_spin_course` (I-502 #7) |
| `review_ladder` (re-checks of a proven topic) | none | 1, 3, 7, 14, 30, 60, 120 days | same ladder |
| `review_fail` (what a failed review does) | `gates` | `gates` | `practising` |
| `review_pick` (which question a review asks) | `rotate` | `rotate` | `fresh` |
| `replan` (when the week is rebuilt) | `answer` | `block` | `block` |

`i502` lives in `settings.py`, `kt_engine.finish` and `micro.bridge`, with tests in `tests/test_i502.py`. It is committed but unmeasured on this code. Read it as a candidate.

**The demo configuration** is the one `full_run.py` runs: belief V7, repair RA4KT, T3 `routine`, the clock set every week, with the preset chosen on the command line (`baseline` by default, `d017` for the D017 pilot).

---

## 1. The loop on one page

```mermaid
flowchart TD
    subgraph L1[Layer 1: data in]
        KG[Knowledge graph<br/>courses, leaf topics, requires,<br/>questions, notes, goals] --> SEED[realdata.build_seed]
        PROG[program.json<br/>semesters, elective slots] --> SEED
        EXT[External resources<br/>and skills, D016] --> SEED
        STU[Student file] --> PROF[realdata.profile_dict]
    end
    subgraph L2[Layer 2: belief]
        PRI[Priors per topic<br/>Store.priors + init_skill]
        UPD[Belief update<br/>normalize_signal + update_skill + finish]
        PROJ[Plan-time projection<br/>project_state_at]
    end
    subgraph L3[Layer 3: triggers]
        TRIG[detect_triggers<br/>T1 T2 T3 T4]
    end
    subgraph L4[Layer 4: plan]
        MACRO[Semester plan<br/>macro.solve_macro, CP-SAT]
        COMPOSE[Buddy._compose]
        WEEK[Week<br/>micro.build_week]
        REP[T2 repair path<br/>RA4KT + TSPP]
        T4O[T4 offers<br/>divergence.offers]
        COV[Coverage + standing]
    end
    subgraph L5[Layer 5: verify, save, explain]
        VER{verify_plan}
        SAVE[save_plan + PlanDelta]
        NAR[narrate]
    end
    SEED --> KGOBJ[KnowledgeGraph]
    PROF --> PRI
    KGOBJ --> MACRO
    PRI --> PROJ
    PROJ --> MACRO
    PROJ --> COMPOSE
    MACRO --> COMPOSE
    REP --> COMPOSE
    COMPOSE --> WEEK
    COMPOSE --> T4O
    COMPOSE --> COV
    WEEK --> VER
    T4O --> VER
    COV --> VER
    VER -- valid --> SAVE --> NAR
    VER -- violation --> X[PlanInvalid: nothing saved]
    SAVE --> ST((Student works<br/>through the week))
    ST -- answers --> UPD
    UPD --> TRIG
    TRIG -- T2 --> REP
    TRIG -- T1 T3 T4: nothing stored,<br/>re-derived in compose --> COMPOSE
    CMD[Commands: reject course,<br/>place course, change goal,<br/>option B, admin edits] --> MACRO
```

The design rests on four ideas.

1. **One compose step builds every plan.** A live answer, a batch of answers, a command, an admin edit and a replay all go through `Buddy._compose`. The week, the T3 holds, the T4 offers, coverage and standing are all computed there from the current belief, so every path gives the same plan for the same state.
2. **The evidence log is the truth; the belief is a cache.** Replaying the log with the frozen calibration rebuilds the same belief exactly.
3. **Two time scales.** Answers change the week. Only commands (T5, T6, T7, and option B of T4) re-solve the semester plan.
4. **Nothing is saved unchecked.** An independent verifier re-derives every rule. A plan that breaks one raises `PlanInvalid` and is never stored.

---

## 2. One answer, step by step

```mermaid
sequenceDiagram
    participant S as Student (or simulator)
    participant B as Buddy (orchestrator.py)
    participant St as Store (event_store.py)
    participant N as normalizer
    participant K as kt_engine / kt_variants
    participant T as triggers
    participant M as micro / divergence / coverage
    participant V as verify
    participant X as narrate
    S->>B: EvidenceEvent (topic, item, score, attempts, time)
    B->>St: append_event
    St->>N: normalize_signal -> (y_eff, w)
    St->>K: update_skill(prev, y_eff, w, item, day)
    K->>K: finish(): Elo, passes, run, gates, review ladder
    St-->>B: (event, prev, new)
    B->>T: detect_triggers(prev, new, event, y_eff, goal)
    B->>B: prune old repair paths, then add a path for each T2
    B->>St: planning_states (projected to today if a clock is set)
    B->>M: _compose(kept semester plan, repairs, decisions)
    M-->>B: plan (week, options, coverage, standing)
    B->>V: verify_plan
    alt any violation
        V-->>B: list of violations
        B-->>S: PlanInvalid, nothing saved
    else valid and different from the last version
        B->>B: diff(old, new) -> PlanDelta
        B->>St: save_plan(version + 1, plan, delta)
        B->>X: narrate(delta, llm)
        B-->>S: version, delta, explanation
    else valid and identical
        B-->>S: changed = false, no new version
    end
```

With `replan: block` (`d017`, `i502`), `Buddy.process_events` takes every answer on one topic from one sitting. Each answer is logged, updates the belief and fires its triggers as above. Pruning, composing, verifying and saving then happen once at the end. One difference: in the batch path a T2 adds a repair path only if the topic is not proven at the end of the batch; the single-answer path has no such check.

---

## 3. The life of one topic

Every leaf topic (micro-topic) carries one `SkillKTState` (`schemas.py`). Its flags put it in one of these states. The planner reads these states; no field stores the state name. The states can overlap: a Flagged topic can also be Repairing, and Flagged is Practising with one extra flag.

```mermaid
stateDiagram-v2
    [*] --> Unassessed: prior from nothing or a skill claim
    [*] --> Flagged: prior from a passed course
    Unassessed --> Practising: first answer
    Flagged --> Flagged: answers, not yet proven
    Practising --> Repairing: T2 fires
    Repairing --> Practising: path pruned
    Practising --> Proven: proof rule holds, T1
    Flagged --> Proven: proof rule holds, T1
    Proven --> ReviewDue: ladder day reached, d017 or i502
    ReviewDue --> Proven: review passed, climb one step
    ReviewDue --> Practising: review failed
    Proven --> Practising: gates fail again (see below)
    Proven --> Flagged: gates fail again on a completed topic
```

Notes on the diagram:

- **Flagged lasts until Proven.** `module_completed` never clears, so a completed topic stays flagged (and keeps holding its dependents) through every answer until the proof rule holds. If it is un-proven later, it is Flagged again, not Practising.
- **How a proven topic stops being proven.** Under `baseline` and `d017` the gates re-run on every answer, so a later answer can un-prove it. Under the `baseline` proof rule, projected forgetting (V2, V6, V7 with a clock) can also un-prove it at plan time, because the lower bound falls. `bar_elo` reads nothing that forgetting changes, so under `d017` forgetting alone never un-proves a topic. Under `i502` only a failed review should un-prove it, but see gap 1 in section 15.
- The diagrams in this file were written by hand and have not been rendered.

| State | Condition in code | What the week does with it |
| --- | --- | --- |
| Unassessed | `assessments_taken == 0`, not `module_completed` | a lesson when a course or the goal needs it |
| Flagged (T3) | `module_completed and not proficiency_demonstrated` (`micro.flagged`); starts from a passed course, or from a `module_completion` event | a check (`BRIDGE_VERIFY`) when `consecutive_misses == 0` (`bridge_due`), else a lesson; its dependents are held until its gate opens |
| Practising | assessed, not proven | a lesson (`COURSE_PATH` or `GOAL_PATH`) |
| Repairing | has an entry in `plan["remediation"]` | its path's blocks (`REMEDIATE:<topic>`); its dependents are deferred |
| Proven | `proficiency_demonstrated` | left out of the week; the verifier rejects any non-check block for it |
| Review due | proven, `next_review_day <= today` | one short check at the head of the week (at most 8 a week) |

A passed course never makes a topic proven. It starts the topic as Flagged, so the student has to show it.

---

## 4. Layer 1: data in

### 4.1 Where the data lives, and the graph's structure

Courses, programme files and questions live on `origin/wbs/4.1-knowledge-graphs` (stream 4), under `kg/`. `experiments/kg/pull.sh` copies that branch into `experiments/kg/base/` (git-ignored); `SOURCE.json` there records the commit (`fa769de` now). The institute's rules live on this branch, in `ordinance.py` and `rules.py` (the ordinance document itself stays outside git). `origin/main` holds neither. So a run needs both branches.

| Part of `kg/` | Holds |
| --- | --- |
| `cs/common/courses` | first-year compulsory courses and IKS (12), the same in every B.Tech |
| `cs/cse/courses`, `cs/aids/courses` | the programme's own compulsory courses and DEs (57, 5) |
| `cs/ide/courses` | HSS and IDE electives (63), mostly stubs with no topics |
| `cs/cse/program.json` | per semester the compulsory courses; the elective slots DE-I to DE-VI, HSS-I/II, IDE-I to III with their options |
| `cs/<programme>/questions`, `notes` | questions and note chunks linked to leaf skills |
| `cs/<programme>/out/graph.json` | the built graph: courses, nodes, edges (what the prototype reads) |
| `cs/<programme>/out/levels.json` | the three-level view (D018, proposed): L1 course, L2 topic, L3 micro-topic. Not read by the prototype |
| `cs/ext`, `cs/goals.json` | 448 external skills (`courses/x_l1_*.json`), 8,183 resources in 156 sources, goal links for software engineer and AI engineer |
| `founder/`, `design/`, `me/` | standalone graphs the prototype does not read |

The model is a tree of free depth: course, then topics (any nesting), then leaf skills. Only leaf skills carry mastery, questions and prerequisites. Edges on the CSE graph: `part_of` 2,162, `requires` 1,937, `tests` 4,440 (question to skill), `covers` 2,137 (note to skill), `needs` 2,020 (goal to skill, weighted 1.0, 0.7, 0.4 or 0.2), `derived_from` 1,550 (generated question to its source). Nodes: 1,583 leaf skills, 490 topics, 3,254 questions, 1,586 notes, 129 courses (33 compulsory, 33 DE, 63 IDE; 61 with content). Everything a model tagged is `proposed`; no person has checked it.

The prototype keeps the leaf skills and their `requires` as its topic graph and treats each course as one level above. The three-level view (390 L2 topics) is not used yet, so adaptation, proof and review all run on leaf skills (L3), which is what D018 also proposes.

### 4.2 What adaptation reads from it

The detail and the counts are in `PROTOTYPE_FULL.md` sections 2 and 3. What matters for adaptivity:

**The topic graph** (`graph.KnowledgeGraph`). Leaf topics with `requires` edges form a DAG `G_kc` (prerequisite to dependent). `rebuild()` computes:

- one deterministic topological order (`lexicographical_topological_sort`), used by `prereqs()` to return every ancestor foundations first;
- the hop distance between every pair of topics on the undirected graph (`all_pairs_shortest_path_length`). `distance(a, b)` returns 99 when there is no path. RA4KT and TSPP use it.

**Courses** (`graph.Course`) carry credits, programme semester, type, elective slot, weekly L+T+P hours, course prerequisites and `teaches: {topic: depth}` (1.0 from the syllabus, 0.8 otherwise).

**Study material** per topic (`graph.Resource`): one note (passive, 20 minutes), at most one worked exercise, and quiz items with minutes from marks (`marks x 1.8`, else the format's median marks x 1.8, at least 2). Each question keeps its `format` and `time_basis`.

**External material** (`graph.LearningResource`, `ext_skills`, `ext_goal_targets`): recommended reading, video and practice per topic, and goal skills that only the external areas define. None of it carries minutes or produces evidence.

**Goals** (`graph.Goal`): `targets: {topic: required level}` (0.70 each on real data) and `weights: {topic: weight}` from the graph's `needs` edges. Only software engineer and AI engineer have topic maps.

**The student** (`schemas.StudentProfile`): completed courses with grade / 10 (an F is not completed; no grade shown is 0.5), skill claims (beginner 0.25, intermediate 0.55, advanced 0.85 on every leaf of the card), hours a week, current and last semester, CGPA, open-elective and credit headroom, preferred modality, rejected courses (`locked_out_nodes`).

---

## 5. Layer 2: the belief per topic

### 5.1 Calibration, frozen at seed time (`kt_engine.calibrate`)

Built once from cohort observations `(item, score)` and never moved by a student's answers or a replay.

- `cohort_mean`: the mean score if there are 20 or more observations, else 0.75.
- Item difficulty, shrunk toward 0 for items with few answers:

  `d_i = n_i / (n_i + 20) x (mean of logit(y) on item i - mean of logit(y) over all items)`

  `d_i > 0` means the cohort scores high on the item, so the item is easy.
- Conformal half-width per domain: the 90th percentile of absolute residuals. Defaults: STEM 0.18, Humanities 0.22.

On the real-data runs no cohort data exists: `real_run.py` and `full_run.py` build the store with `Calibration()`, so every `d_i` is 0 and `cohort_mean` is 0.75.

### 5.2 Priors (`event_store.Store.priors`, `kt_engine.init_skill`)

One state per leaf topic, in this order of trust:

| Source | Strength `tau` | Start mean `m0` | Start P(mastered) | Flag |
| --- | --- | --- | --- | --- |
| A completed course teaching the topic at depth >= 0.5 | 3.0 | `0.5 x grade + 0.5 x cohort_mean` | `clip(grade, 0.30, 0.80)` | `module_completed = True` |
| A skill claim | 2.0 | the claimed level | 0.55 | none |
| Nothing | 2.0 | `cohort_mean` | 0.55 | none |

The belief over the student's grade on the topic is `Beta(alpha, beta)` with `alpha = tau x m0`, `beta = tau x (1 - m0)`. Several courses teaching one topic are combined by `combine_grades`: the best grade (V0 to V3, V5, V7) or the coverage-weighted mean (V4, V6). Claims and grades seed the prior once and never enter the evidence log.

### 5.3 From an answer to a signal (`normalizer.normalize_signal`)

An `EvidenceEvent` has a signal type, a raw score 0 to 100, attempts, time spent, expected time and an assessment weight.

- `module_completion` returns no score. It sets `module_completed` (`kt_engine.mark_completed`) and never grants mastery.
- Weight: `w = base x (1 + assessment_weight / 100)`. Bases: quiz 1.2, exercise 1.8, project 3.3, final exam 5.0.
- Effective score:

  `y_eff = clip(score / 100 x exp(-0.15 x (attempts - 1)) x exp(-0.10 x max(0, time_ratio - 1.5)))`

  where `time_ratio = time_spent / max(1, expected)`.
- Rapid guess: `time_ratio < 0.15` and score under 50 multiplies `w` by 0.30.

`clip` keeps values in [0.01, 0.99] throughout.

### 5.4 The update (`kt_engine.update_skill`, V0)

Given state `(alpha, beta, P)`, signal `(y_eff, w)`, item `i` and day `t`:

1. **Difficulty adjustment.** `y_adj = sigmoid(logit(y_eff) - d_i)`. A right answer on an easy item counts for less.
2. **Forgetting since the last event.** `dt = t - last_day`, `p_f = 1 - exp(-0.002 x dt)`, `g = max(0.90, 1 - p_f)`.
3. **Grade buckets.** `alpha = g x alpha + w x y_adj + 0.05`, `beta = g x beta + w x (1 - y_adj)`.
4. **Mastery, a tempered HMM step.** Prior `L = P x (1 - p_f)`. Likelihoods of `y_adj` are `Beta(8.0, 1.8)` if mastered and `Beta(2.2, 4.2)` if not, each raised to `kappa = clip(w / 3, 0.25, 1.5)`:

   `post = sigmoid(log L + kappa x logpdf_M(y_adj) - log(1 - L) - kappa x logpdf_U(y_adj))`

   then a learning transit: `P = post + (1 - post) x 0.15`.
5. **Miss streak.** `y_eff < 0.50` adds one miss; `y_eff >= 0.70` resets it to 0; in between leaves it.
6. `assessments_taken += 1`, store `last_y_eff`, move `last_timestamp_days` forward.
7. **`finish()`** (section 5.6): the D017 trackers, the gates, the review ladder.

Every update is a pure function: the same state and event always give the same new state.

### 5.5 The belief variants (`kt_variants.py`)

One generic update switched by a `Config`. `installed(cfg)` swaps `init_skill`, `update_skill`, `combine_grades` and `project_state_at` in `kt_engine` for the whole run, so the store, the triggers and the T4 cost estimate all use the variant.

| Variant | Forgetting | Projection at plan time | Transit | Prior | +0.05 on alpha |
| --- | --- | --- | --- | --- | --- |
| V0 baseline | exponential, capped at 0.90 retained | no | constant 0.15 | best grade | yes |
| V1 powerlaw | FSRS power law, pulled toward a weak prior | no | constant | best | yes |
| V2 powerlaw_project | as V1 | yes | constant | best | yes |
| V3 scaled_transit | as V0 | no | `0.15 x y_adj x clip(w/2, 0.5, 1)`, P clipped to [0.01, 0.99] | best | yes |
| V4 weighted_prior | as V0 | no | constant | coverage-weighted mean | yes |
| V5 symmetric | as V0 | no | constant | best | **no** |
| V6 all | power law | yes | scaled | weighted | no |
| **V7 floor_decay** | toward a floor of 0.30, half-life 60 days | **yes** | constant | best | yes |

**V1, V2 and V6, power law.** Retrievability `r = (1 + (19/81) x dt / S)^-0.5` with stability `S` starting at 30 days. Idle time pulls `(alpha, beta, P)` toward a weak prior: `alpha -> r x alpha + (1 - r) x 2 x m_p`, `beta -> r x beta + (1 - r) x 2 x (1 - m_p)`, `P -> r x P + (1 - r) x 0.20`, where `m_p = min(start mean, 0.50)`. A pass (`y_adj >= 0.70`) multiplies `S` by `1 + 0.5 x y_adj` (at most 365); a fail (`< 0.50`) halves it (at least 14).

**V7, floor decay** (the one `full_run.py` uses). Over `dt` idle days, with `r = 0.5^(dt / 60)`, strength `n = alpha + beta` and mean `m = alpha / n`:

- `m -> 0.30 + (m - 0.30) x r` if `m > 0.30`, else unchanged;
- `n -> r x n + (1 - r) x 2.0`;
- `P -> r x P + (1 - r) x 0.20`;
- then `alpha = m x n`, `beta = (1 - m) x n`.

It runs before each update (in place of step 2) and at plan time.

**Plan-time projection** (`Store.planning_states`). When the clock `now_days` is set, every state the planner reads is passed through `project_state_at(state, now_days)`. For V2, V6 and V7 this applies the idle decay up to today and re-runs the gates, without changing the stored state. For the others it returns the state as stored. So under V7 an idle student's topics drift down week by week, and a proven topic can stop being proven through forgetting alone (under the `baseline` proof rule, which reads the lower bound).

### 5.6 Gates and the D017 trackers (`kt_engine._gates`, `kt_engine.finish`)

`finish()` runs at the end of every update, for every variant and every preset.

**Trackers** (always updated, so a stored log can be replayed under any preset):

- Elo on the logit scale: `theta = theta_prev + 0.4 x (y_eff - sigmoid(theta_prev + d_i))`, starting at 0.
- `passed_items`: distinct items answered at 0.70 or better.
- `run`: right answers in a row now (`y_eff >= 0.70`); `ever_run` turns true once `run` reaches 3.

**Gates** (`_gates`), derived from the Beta:

- `predicted_mean = alpha / (alpha + beta)`
- `lcb_25` = the 25th percentile of the Beta (a cautious lower bound)
- `conformal_ci_90 = predicted_mean +/- q_domain`
- `routine_unlocked = P >= 0.85 and assessments_taken >= 3`
- **Proven** (`proficiency_demonstrated`):
  - `baseline`: `routine_unlocked and lcb_25 >= 0.70`
  - `bar_elo`: `assessments_taken >= 3`, at least 2 distinct passed items, `consecutive_misses == 0`, and `sigmoid(theta) >= 0.85`

`bar_elo` is per topic and Elo starts at 0, so a topic needs many straight passes to reach 0.85 (16 in the unit test). See `PROTOTYPE_FULL.md` section 17 for what that does to a short run.

**Review ladder** (presets `d017` and `i502`; ladder 1, 3, 7, 14, 30, 60, 120 days):

- `review_fail: gates` (`d017`). The proof rule re-runs on every answer, so any miss un-proves the topic (the bar needs no miss streak) and leaves the ladder. When a topic first becomes proven, it is due a review one day later. An answer on or after the due day is the review: a pass climbs one step, a non-pass resets to step 0.
- `review_fail: practising` (`i502`). Only a due review changes a proven topic. An answer before the due day keeps it proven, whatever the gates say. A passed review climbs one step, even if Elo dipped. A failed review sends it back to Practising with Elo at 0, passed items cleared and the run at 0, so it has to meet the full proof rule again. Old questions may count again, because 1,281 of 1,583 topics have fewer than 3 quick questions.

---

## 6. Layer 3: triggers

`triggers.detect_triggers(prev, new, event, y_eff, goal)` compares the belief before and after one event. Several can fire; they are sorted by priority T7, T6, T5, T2, T3, T1, T4 and the first names the version.

| Code | Fires when | What it changes |
| --- | --- | --- |
| **T1** fast-forward | the topic was not proven and now is | nothing stored; compose drops the topic from the week and its dependents can start |
| **T2** struggle | `two_of_three` (baseline): `consecutive_misses >= 2`, or `y_eff < 0.50` while `P < 0.60`. `wheel_spin` (d017): `assessments_taken >= 10` and never 3 right in a row, on that topic. `wheel_spin_course` (i502): the same test over every topic of the current-semester course that teaches the topic, together: the course's `assessments_taken` add up to 10 or more and none of its topics has ever had 3 right in a row (`Buddy._unit` collects the states). A topic no current course teaches is its own unit | a repair path is computed and stored in `plan["remediation"]` (section 9.1) |
| **T3** completed, unverified | a `module_completion` event on a topic that is not proven | nothing stored; the flag is on the state, and compose schedules the check and the holds |
| **T4** interest vs evidence | a goal target with `assessments_taken >= 4` and `P(grade >= required) < 0.20` | nothing stored; compose re-derives the offer every time (section 9.4) |
| **T5** student override | `reject_course`, `request_placement` | the semester plan is solved again |
| **T6** goal switch | `change_goal`, or option B of T4 | solved again; every belief carries over |
| **T7** admin edit | a score edit (then replay), a new course, a rule change | solved again for the students named |

`P(grade >= g) = 1 - I_g(alpha, beta)`, the regularised incomplete beta (`kt_engine.p_grade_at_least`, `stats.betainc`).

T4 is listed with the macro triggers, but an answer that fires it never re-solves the semester plan. Only the student's choice of option B does.

---

## 7. Layer 4a: the semester plan

`macro.solve_macro(profile, goal, kg, states, requests, rules)`. Called for the first plan and for every command. Answers keep the plan as it is (`Buddy._kept_macro`).

### 7.1 Programme requirements (`macro.requirements`)

Only for a student whose programme is the catalogue's (`KnowledgeGraph.follows_programme`), from the current semester to the last:

- `cores`: compulsory courses not completed whose programme semester is still ahead;
- `slots`: elective slots still ahead that no completed course fills, with their options;
- `backlog_cores` and `missed_slots`: the same for semesters already passed. These are reported, not forced.

`blocked(code)` checks each requirement before solving: if a prerequisite is neither completed nor able to run in an earlier semester (recursively), the requirement is reported with that reason instead of being forced.

### 7.2 Candidates (`macro.candidates`)

Start from the student's requests, the goal's courses, every course teaching an unmet goal target (not proven, not rejected) and every programme requirement. Add their course prerequisites, transitively. Then drop completed courses, and exclude with a reason:

- `REJECTED_BY_STUDENT`, except a compulsory course (ahead or backlog), which a rejection never removes;
- `CGPA_BELOW_MIN`;
- `PREREQ_UNKNOWN`;
- `PREREQ_NOT_PLANNABLE`, repeated until nothing changes.

### 7.3 The model (CP-SAT, `macro._Model`)

One boolean `x[c, s]` per candidate and remaining semester. Every rule is a named group switched on by an assumption literal, so a conflict can be named.

| Group | Constraint |
| --- | --- |
| (always) | `sum_s x[c, s] <= 1` |
| `OFFERED_<c>` | `x[c, s] = 0` unless `allowed_in(c, s)`: its programme semester only; a backlog in a later semester of the same parity |
| `PREREQ_<p>_BEFORE_<c>` | `x[c, s] => sum_{t < s} x[p, t] >= 1` |
| `CREDIT_CAP_S<s>` | extra credits (not the programme's own courses) `<= next_sem_credit_headroom` this semester, `max_credits_per_sem` after (unset on real data) |
| `TOTAL_CREDIT_CAP_S<s>` | all credits, fixed load included, `<= 28` (ordinance 8.4(b)) |
| `CONTACT_HOURS_CAP_S<s>` | L+T+P hours, fixed load included, `<= 32` |
| `OPEN_ELECTIVE_SLOTS` | open electives outside the programme's slots `<= remaining_open_electives` |
| `ONE_PER_SLOT_<slot>` | at most `1 - (slot courses already completed)` per slot |
| `PROGRAMME_CORE_<c>` | `sum_s x[c, s] = 1` |
| `PROGRAMME_SLOT_<slot>` | exactly one option of the slot placed |
| `MUTEX_<a>_<b>` | `x[a, s] + x[b, s] <= 1` |
| `USER_PLACE_<c>_S<s>` | `x[c, s] = 1`, or an empty clause if impossible on its own |

Credits and hours are scaled by 10 to keep half credits integral. A compulsory course of semester `s` that the solver leaves out still counts in semester `s`'s load (`left[c] = 1 - sum_t x[c, t]`), and `graph.fixed_load` adds compulsory courses that are not candidates.

**Objective.** A course's value is

`value(c) = 100 x (sum over unmet targets k it teaches of weight_k x depth_c,k + [c is a goal course])`

and the solver maximises

`sum over c, s of (value(c) x (n + 1) x 10 - (s - s_0) x 10 - index(c)) x x[c, s]`

with `n` remaining semesters. In words: most goal coverage first, then earlier semesters, then course-code order. In an elective slot the option that serves the goal best wins; when none does, the first in code order wins.

Solver settings: one worker, seed 0, at most 5 deterministic time units. The same input always gives the same plan.

### 7.4 When the rules cannot all be met (relaxation)

1. **Programme requirements.** If the full model is infeasible, solve without the `PROGRAMME_*` groups. If that works, add them back one at a time in name order, keeping each that still fits (feasibility checks stop at the first solution). The dropped ones are named.
2. **Student requests.** While still infeasible, find a minimal unsatisfiable subset of the active groups by a **deletion filter** (`macro.mus`): for each group, drop it; if the rest stays infeasible, it was not needed, so leave it out. Then drop one `USER_*` group in that subset (or, if none, a `PROGRAMME_*` one) and solve again.
3. **Institute rules are never dropped.** If only they conflict, `RuntimeError("rules alone are infeasible")`.

The result carries the plan by semester, the exclusions with reasons, `self_paced` (unmet goal targets no planned course teaches), the conflict set, the dropped requests and a `programme` record: each slot's pick with `goal fit` or `no goal signal: first option`, and `not_placed` with a reason for each requirement left out.

### 7.5 Coverage and standing (in compose)

- `coverage.coverage`: each goal target is `via_course` (a completed or planned course teaches it), `self_paced` (material but no course) or `no_material`. Level: `none`, `partial` (a gap), `unreviewed` (nobody declared the goal complete) or `full`. Eligibility limits (a CGPA cut-off, a rejection) never lower the level.
- `ordinance.standing`: the CPI against 12.1(a): `ok`, `watch` (within 0.5 of 5.0), `below`, `may_not_continue`, `unknown`. Advice only; it never blocks a plan.

---

## 8. Layer 4b: the weekly plan

`micro.build_week(profile, goal, kg, states, remediation, gap_paths, t3_unlock, current_courses, academic_share, today)`. It is computed from the current state alone, every time.

### 8.1 Inputs it derives

- `budget = weekly_hours_available x 60` minutes.
- `goal_needed` (`needed_micro`): goal targets not proven and not rejected, plus their unproven ancestors, in topological order.
- `own`: the semester plan's courses for the current semester that have a programme semester.
- `per_course` (`course_topics`): each own course's topics in the course's order, each after its unproven prerequisites. A topic shared by two courses goes to the first. An earlier semester's topic enters only as such a prerequisite.
- `academic`: the per-course lists interleaved.
- `waiting` (`t3_holds`): for each needed topic, the flagged prerequisites whose gate is still closed (section 9.2).
- `behind_a_fix`: needed topics that descend from a topic being repaired (T2) or gap-closed (T4 option A).

### 8.2 The fill order (with current courses, the real-data path)

`add(k, block)` accepts a block only if the topic is not already in the week and the minutes fit the budget.

| Step | What | Cap |
| --- | --- | --- |
| 0 | **Due reviews** (d017, i502, and only when `today` is set): proven topics with `next_review_day <= today`, earliest first, one check each | 8 a week |
| 1 | **Academic repairs**: T2 and T4-A paths whose target is in a current course or leads to one | `0.5 x share` |
| 2 | **Each current course's slice** of what is left of `share = 0.60 x budget`, split equally, so every course moves each week | `slice` per course |
| 3 | The rest of the academic share, over the interleaved list | `share - used` |
| 4 | **Goal repairs** | half of what is left |
| 5 | **Goal lessons** (`GOAL_PATH`) | what is left |
| 6 | Leftover repairs, then current courses again | what is left |

Without current courses (the mock seed): reviews, then every due check on the goal path, then all repair paths, then goal lessons.

Inside steps 2, 3, 5 and 6 (`lessons()`), each topic is:

- skipped if already chosen, if it has no material, or if already held;
- `deferred` if it is behind a repair;
- `held` if it waits on a check and is not itself due a check;
- otherwise a **check** if `bridge_due`, else a **lesson**; `deferred` if it does not fit the cap.

Repair paths (`repair()`) skip proven topics, are exempt from T3 holds (they are prescribed sequences), and stop when the cap is reached. A path cut short continues next week.

### 8.3 Blocks

**Lesson** (`bundle`): the note (the preferred modality if one matches), the exercise, and the topic's questions added one by one until the lesson is at least 65% active by minutes. If it cannot reach 65% even with every question, the note is dropped. Each lesson also carries up to three `recommended` external resources (one to read, one video, one to practise, best cover weight first; video first if the student prefers it). They take no time and produce no evidence.

**Check** (`bridge`): `left = min(3, max(1, 3 - assessments_taken))` separate questions, quick formats only (MCQ, MSQ, short) with a fallback to any question. The start point rotates by `assessments_taken`, so a new check asks questions not asked before while there are any. With `review_pick: fresh` (i502), questions not yet passed on this topic come first. A topic with 2 or more assessments gets a one-question check, and a proven topic always has at least 3, so every review is one question.

Block reasons: `BRIDGE_VERIFY`, `COURSE_PATH` (with `course`), `GOAL_PATH`, `REMEDIATE:<topic>`, `CLOSE_GAP:<topic>`.

### 8.4 Order and the rest of the week

The shown order is reviews, then repair paths as given, then the rest in study order. `prereqs_first` then moves any block up to just before the first block that needs it, until no block comes before one of its ancestors.

The week also lists `deferred`, `held` (with `waiting_on`), `unverified` (flagged topics in view), `no_material`, `no_check_material` (due a check but no question exists), `reviews_due` (only under a ladder) and `self_study`: up to 5 external goal skills whose CSE prerequisites have a predicted mean of at least 0.50, foundations first, then by weight. External skills have no questions, so they never enter the blocks.

---

## 9. Layer 4c: repairs, holds, reviews and options

### 9.1 T2 repair paths (`micro.remediation_path`)

**Baseline method.** Every ancestor of the target that is not proven and has `lcb_25 < 0.70`, foundations first, then the target.

**RA4KT + TSPP (the default).** It picks which prerequisites to repair by a small optimisation, then orders them as a short tour.

*Selection (`ra4kt_select`).* For the target's ancestors `H` (`T = |H|`):

- the current level `r0_k = lcb_25(k)`;
- masked: `r0_k < 0.70` and not proven;
- weight by distance: `w_k = exp(-0.7 x distance(k, target))`;
- the chance of passing the target if prerequisites rise to `r`:

  `f(r) = sigmoid(logit(P_target) + 2.0 x sum over masked k of w_k x (r_k - r0_k))`

- start `r_k = 0.5` for masked prerequisites; then 25 projected gradient steps of size 0.25 on

  `grad_k = -(1 - f) x 2.0 x w_k + (2 x 0.1 / T) x (r_k - r0_k) + (2 x 0.001 / T) x (r_k - r0_k) x distance_k`

  with `r_k` clipped to [0, 1]. The first term pushes toward a pass; the second keeps changes small; the third prefers close prerequisites.
- Rank masked prerequisites by contribution `w_k x (r_k - r0_k)` (then by distance, then id), keep those that rose, and add them one by one until `f >= 0.80`.

*Order (`tspp_order`).* A greedy nearest-neighbour walk from the target over the chosen topics by hop distance, then reversed so foundations come first. If that order puts a topic before one of its prerequisites, fall back to topological order (`tspp_repaired = true`).

*Exit (`orchestrator._prune_remediation`).* At every re-plan a path is kept only while its target is not `routine_unlocked` and still has `consecutive_misses > 0`. So a baseline T2 path ends at the first pass (the streak resets at 0.70). Under `wheel_spin` or `wheel_spin_course` the path is dropped at the next re-plan whenever the miss streak is 0. It is rebuilt only by a new answer on that same topic, for as long as the topic has never had 3 right in a row. With `replan: block`, the next batch is usually another topic, so a wheel-spin path often lasts one version. Within a path, proven topics are skipped.

An admin score edit re-runs the T2 predicate on every changed topic's latest result and adds or removes its path.

### 9.2 T3 holds (`micro.t3_holds`, `micro.gate_open`)

A flagged topic (completed, not proven) holds its dependents until its gate opens:

| `t3_unlock` | Gate opens when |
| --- | --- |
| `routine` (default) | `routine_unlocked` and `consecutive_misses == 0` |
| `proven` | never while flagged; only proof opens it |
| `bridge_pass` | the latest result is `>= 0.70` |

Holds are computed in topological order. For each needed topic, for each direct prerequisite: a proven one is skipped; a flagged one with a closed gate is added; an ordinary unproven one passes on whatever it waits on. The hold is keyed on the flag, not on what is scheduled, so a failed check never releases dependents. These gates read `routine_unlocked` under every preset, including `bar_elo`.

### 9.3 Reviews (presets `d017`, `i502`)

Reviews need the clock (`Store.now_days`), so they appear only in simulator runs or wherever a caller sets it. A due review is step 0 of the week, before any repair or lesson, and asks one question. The ladder logic itself is in `kt_engine.finish` (section 5.6).

### 9.4 T4 options (`divergence.py`)

Re-derived in every compose from the current state; only the student's choice is stored, under `decisions["<goal>:<topic>"]`.

- **Offer** for each goal target where `diverging()` holds (section 6), unless option A is already running for it.
- **Option A, close the gap**: `baseline_path(topic)` (never RA4KT), scheduled as `CLOSE_GAP:<topic>` blocks. It has its own exit: the gap is closed when the topic is proven or its predicted mean reaches 0.75, and the decision becomes `A_DONE` (`settle`).
- **Option B, pivot**: the other goal with a topic map that minimises `(still needs this topic, -fit, id)`, where `fit` is the mean `lcb_25` over the goal's targets. A goal that also needs the diverging topic is ranked last.

The cost shown with each offer (`divergence.details`, in the delta and in `Buddy.options`):

- A: the path's minutes and `est_strong_results`, how many more results at 0.90 on an exercise weight the engine needs to reach 0.75 (simulated with `update_skill`, at most 30), and the planned courses downstream of the topic;
- B: the other goal's fit, the courses a fresh `solve_macro` would add and remove, and its coverage level.

Choosing A keeps the semester plan and re-composes. Choosing B changes the goal and re-solves the semester plan (T6), with every belief carried over.

---

## 10. Layer 5: verify, save, explain

### 10.1 The verifier (`verify.verify_plan`)

It imports neither OR-Tools nor the planner. It re-derives every rule from the catalogue, the profile and the planning states. Any violation raises `PlanInvalid` and the plan is not saved.

**Semester plan.** Semesters in range; known courses; none twice; each in its programme semester (backlogs by parity); CGPA cut-offs; not already completed; not rejected (unless compulsory); the extra-credit cap; total credits and contact hours per semester with fixed load; prerequisites earlier; the open-elective cap; one course per slot, counting completed ones; mutex pairs; every compulsory course ahead planned or named in `not_placed`, and never dropped as `REJECTED_BY_STUDENT`; every slot ahead filled or named, and `ALL_OPTIONS_REJECTED` only if true.

**Week.** Known topics and items; a proven topic only as a check; minutes within the budget; at least 60% active minutes; no topic before a direct prerequisite; recommended resources real and linked; self-study skills real and at most 5.

**Derived parts.** T3 re-derived with its own recursive code: no lesson waits on a closed gate, and every `held` entry names exactly the right checks. Coverage not overstated (no `full` without review, no `full` or `unreviewed` with gaps, every no-material topic and declared gap listed). Standing equal to the ordinance's. T4 options name real topics and goals.

### 10.2 Storage and replay (`event_store.Store`)

SQLite with five tables: `students`, `evidence_log` (the truth), `student_skill_state` (a cache), `plan_versions` (full plan JSON and delta JSON per version, with the trigger and event id) and `admin_log`.

- `append_event` assigns the event id, logs it, applies it to the cached state and returns `(event, prev, new)`.
- `replay` rebuilds a student's state from the priors and the log in event order, with the frozen calibration, so two replays give identical state.
- `admin_edit_and_replay` rewrites one event's score, logs the edit, and replays.
- `save_plan` stores a version. The check that the plan differs from the last one is in `Buddy._finish`, which skips the save when they are equal.

### 10.3 The delta (`orchestrator.diff`, `schemas.PlanDelta`)

Every saved version records the trigger and its reason; belief changes on the topics touched (mean, `lcb_25`, P before and after, the 90% interval); courses added, removed and moved; week blocks inserted, pruned and resized (with checks left); holds added and released (released only when the lesson actually opened); T4 offers new, changed or withdrawn, with their costs; decisions; coverage and standing when they change; and any other changed field. If none of those lists shows the change, a structural fallback names every key that differs, so no version is saved with nothing to show.

### 10.4 The explanation (`narrate.py`)

A template written in code by default. With an LLM (`--llm`, `llm_openrouter.py`, a subclass of `app.llm.client.LiteLLMClient`, so it goes through LiteLLM), the model gets the delta's facts without the options, coverage and standing, which are always written in code. Its text is checked (`narrate.check`): any course code, topic id or number not in the facts sends it back to the template. Numbers are matched in their usual spellings (0.81, 81%, and so on); whole numbers up to 10 pass as wording; `LCB25` matches the field `lcb_25`. A timeout or provider error also falls back. Each run counts explanations by source (llm, template, rejected, llm_error).

---

## 11. What is carried and what is derived

| Thing | Carried from the last version | Re-derived in every compose |
| --- | --- | --- |
| Semester plan | yes, on answers and option A | re-solved on T5, T6, T7, option B |
| T2 repair paths | yes, then pruned (section 9.1) | the path for a new T2 |
| T4 decisions | yes, then settled (`A` to `A_DONE`) | |
| Week (blocks, held, deferred, reviews) | | yes |
| T3 holds | | yes |
| T4 offers and option A paths | | yes |
| Coverage, standing | | yes |
| Belief | the cache, rebuilt by replay | projected to today at read time (V2, V6, V7) |

Because so little is carried, a live event, an admin edit and a replay of the log give the same plan for the same state.

---

## 12. Commands that re-solve the semester plan

| Command (`Buddy`) | Trigger | What happens |
| --- | --- | --- |
| `initial_plan(sid)` | `INIT` | solve, compose, verify, save version 1 |
| `reject_course(sid, code)` | T5 | raises if the course is compulsory (ahead or backlog); else adds it to `locked_out_nodes` and re-solves. A rejected slot option is replaced by another option of the same slot |
| `request_placement(sid, [Request])` | T5 | re-solves with `USER_PLACE_*` groups; an impossible request is dropped by the relaxation and named in `mus_conflicts` |
| `change_goal(sid, goal)` | T6 | re-solves; beliefs carry over |
| `choose_option(sid, "A" or "B", topic)` | T4 or T6 | A: re-compose with the gap path; B: change goal and re-solve |
| `admin_edit_score(sid, event, score)` | T7 | rewrite, replay, recompute T2 for changed topics, re-solve |
| `admin_add_course(course, sids)` | T7 | add, rebuild the graph, re-solve each student |
| `admin_change_rule(key, value, sids)` | T7 | validate, set, re-solve each student |
| `reset_all(students)` | | back to the seed: catalogue, rules, students, evidence, plans |

A compulsory course cannot leave the plan by any path: the command raises, `candidates` ignores a rejection of one written straight into the profile, and the verifier refuses a plan that drops one as rejected (`tests/test_real_data.py::test_no_path_removes_a_compulsory_course`).

---

## 13. The simulator that closes the loop

`real_run.run_student` plays a student against the pipeline. The hidden truth is read only to answer and to score.

- **Truth per topic** (`realdata.leaf_truth`): a card's mastery for its leaves, the student's general ability otherwise, plus noise (sd 0.05).
- **Each week `w`**: set the clock to `7w` days; decay the truth toward 0.30 with the `--forget-h` half-life (optional); skip the week with probability `--skip-p`; read the latest plan's week.
- **Each assessed item** (quiz items and exercises; notes are not answered): right with probability `0.2 + 0.75 x Phi((truth - difficulty) / 0.15)`, where the item's difficulty is fixed in [0.3, 0.7] from a hash of its id. The score is 100 or 0, with one attempt and time equal to expected, so no penalty applies. The truth learns: it moves 10% of the way to 1.0 on a right answer, 4% on a wrong one.
- **Re-plan**: after every answer (`answer`), or once per run of answers on the same topic (`block`).
- **Timing.** The week's items are fixed once at the start of the week, from the plan in force then. Re-plans during the week are saved, but the student does not see them until the next week starts. A review that falls due mid-week waits for the next week too.
- **No completions.** The simulator never sends a `module_completion` event, so in these runs a topic is Flagged only because of a passed course in the prior.
- **Score** (`score`): on the topics the run assessed, the mean absolute error of the final belief against the final truth, beside the start belief's error; how many topics are proven; how many proven topics are truly under 0.6 and 0.8.

`full_run.py` wraps this for chosen students: the closed loop for `--weeks`, then a reject of a planned DE and a switch between the two mapped goals, writing every version and readable reports. Results are in `PROTOTYPE_FULL.md` sections 12 and 19.

---

## 14. Every constant

Values the code uses for adaptation. The ones marked **guess** are listed in `settings.ASSUMED` (checked against the code by `tests/test_settings.py`) or are otherwise unmeasured. "Notes default" means the value comes from `docs/reading/adaptation_implementation.md`, which says these constants have no source or fit yet (T010 A1 is to fit or sweep them). So they are guesses too, just older ones.

| Area | Constant | Value | Status |
| --- | --- | --- | --- |
| Normaliser | base weights quiz, exercise, project, exam | 1.2, 1.8, 3.3, 5.0 | notes default |
| | attempt and time penalties | 0.15, 0.10 (slow from ratio 1.5) | **guess** |
| | rapid guess | ratio < 0.15 and score < 50: weight x 0.30 | notes default |
| Priors | `tau` grade, default | 3.0, 2.0 | notes default |
| | P(mastered) default; grade clip | 0.55; [0.30, 0.80] | notes default |
| | cohort mean fallback | 0.75 | notes default |
| Update | forgetting rate, retain floor (V0) | 0.002 a day, 0.90 | notes default |
| | alpha floor | +0.05 an event | notes default; V5 removes it |
| | mastered / unmastered likelihoods | Beta(8.0, 1.8), Beta(2.2, 4.2) | notes default |
| | transit | 0.15 | notes default |
| | difficulty shrink | 20 answers | notes default |
| V7 | floor, half-life | 0.30, 60 days | **guess** (the simulator's own numbers) |
| Gates | P, N, lower bound | 0.85, 3, 0.70 | notes default |
| | miss below, reset at | 0.50, 0.70 | notes default |
| D017 | Elo K, proof level | 0.4, 0.85 | **guess** (D017) |
| | wheel-spin | 10 tries, 3 in a row; per topic (d017) or summed over a current course (i502) | Beck and Gong 2013 |
| | ladder | 1, 3, 7, 14, 30, 60, 120 days | D017 |
| | review cap | 8 a week | **guess** |
| Triggers | T2 streak, y, P | 2, 0.50, 0.60 | notes default |
| | T4 results, chance | 4, 0.20 | notes default |
| RA4KT | mask, link, distance decay | 0.70, 2.0, 0.7 | notes default |
| | steps, step size, penalties | 25, 0.25, 0.1 and 0.001 | notes default |
| | ready | 0.80 | notes default |
| T4 | gap target, assumed score, max results | 0.75, 0.90, 30 | notes default |
| Week | academic share | 0.60 | **guess** (product choice) |
| | repair share | 0.50 | **guess** |
| | lesson active share; week active share | 0.65; 0.60 | **guess**; the verifier's rule |
| | checks per topic | up to 3 | `GATE_N` |
| | self-study list; prerequisite mean | 5; 0.50 | **guess** |
| Material | minutes per mark; note | 1.8; 20 | **guess** |
| Semester | total credits, contact hours | 28, 32 | ordinance 8.4(b) |
| | solver | 1 worker, seed 0, 5.0 units | fixed for determinism |

---

## 15. Known gaps and drift

**Gaps in the mechanism (found while writing this, not fixed):**

1. **V7 projection undoes `i502`'s "proven until the review".** `project_state_at` re-runs `_gates`, which recomputes proven from `bar_elo`. So when a proven topic gets an early near-pass that drops Elo under 0.85, the stored state stays proven but the state the planner reads is not. Checked on 15 Nov: stored `True`, projected `False`. Any `i502` run on V7 with a clock (every `full_run`) is affected; V0 is not (no projection).
2. **Holds, the T2 prune and `routine` gates still read the baseline gate** (`routine_unlocked`, P >= 0.85 and 3 results) under `bar_elo`. A topic can open its dependents under one rule and be proven under another.
3. **Wheel-spin repair paths are short-lived.** The prune keeps a path only while the miss streak is above 0, but wheel-spin fires on "never 3 right in a row". A path is dropped at the next re-plan for any other topic when the streak is 0, and comes back only with a new answer on its own topic.
4. **Per topic, not per card.** Elo counts per leaf topic; T020 measured it per card. Wheel-spin is per topic under `d017` and per current course under `i502` (an approximation: T020's e4 counted one interleaved sequence, this adds per-topic counts and checks `ever_run` per topic; `Buddy._unit` picks the first current course by code that teaches the topic). See `PROTOTYPE_FULL.md` section 17.
5. **Topics with no question** (934 of 1,583, on graph `fa769de`) can be taught but never checked or proven, so the loop keeps them unconfirmed. Topics with 1 or 2 quick questions repeat them.
6. **Single answer and batch differ** on T2 for a topic that ends the batch proven (section 2).
7. **Other branches** are planned with CSE rules; `full_run` skips them unless `--all-branches`.
8. **No real calibration.** With no cohort answers, every item difficulty is 0 and the conformal widths are the defaults.

**Drift between files (flagged, not resolved):**

- I-502 recommendation 2 says keep the V7 gate as the proof rule until the question bank grows. The `i502` preset uses `bar_elo`. That is the leads' call (it changes D017).
- `settings.py`'s docstring says "two presets"; there are three.
- Test counts in older docs: 163 (`README.md`) and 236 (`PROTOTYPE_FULL.md` section 21). The current suite has 247 passing.
- `PROTOTYPE_FULL.md` section 9.1 says a repair path "is pruned once its topics are proven". In code the target's path is dropped on a reset streak or the routine gate (section 9.1 above); proven topics are only skipped inside a path.
- D018 (course, topic, micro-topic as three levels) is `proposed`. The pipeline still works on two levels: course and leaf topic.

---

## 16. File map

| File | Role in adaptation |
| --- | --- |
| `settings.py` | presets and switches; the list of guessed numbers |
| `rules.py`, `ordinance.py` | run-time rules (`t3_unlock`, `academic_share`, caps); institute rules with their clause; CPI standing |
| `schemas.py` | `EvidenceEvent`, `SkillKTState`, `StudentProfile`, `Calibration`, `PlanDelta` |
| `graph.py` | `KnowledgeGraph`: topic DAG, ancestors, hop distance, slots, material, external resources |
| `realdata.py` | graph, programme and student files to a seed and a profile; question minutes |
| `normalizer.py` | an event to `(y_eff, w)` |
| `kt_engine.py` | calibration, priors, the V0 update, `finish` (Elo, gates, ladder), `P(grade >= g)` |
| `kt_variants.py` | V0 to V7, plan-time projection, `installed()` |
| `event_store.py` | SQLite log, state cache, planning states, replay, admin edit, plan versions |
| `triggers.py` | T1 to T7 and their predicates |
| `macro.py` | requirements, candidates, the CP-SAT model, relaxation and MUS, programme report |
| `micro.py` | RA4KT + TSPP, baseline paths, T3 holds, checks, lessons, self-study, the week |
| `divergence.py` | T4 offers, option A and B, costs |
| `coverage.py` | the coverage boundary |
| `verify.py` | the independent verifier |
| `orchestrator.py` | `Buddy`: compose, events, batches, commands, admin, the delta |
| `narrate.py`, `llm_openrouter.py` | template and checked LLM explanations |
| `real_run.py`, `full_run.py` | the simulator, cohort runs, full runs with reports |
| `tests/` | 247 tests, including `test_settings.py` (presets, guessed numbers) and `test_i502.py` |
