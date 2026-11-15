# Adaptation in prototype 1: architecture and algorithms

Stream 5 (tech-2), written 2026-11-15 on `wbs/5.1-research`, from the code at `cb85a1b`. The prototype's tests ran green that day (251 passed). Every behaviour marked "checked today" was run on that commit with the mock seed, the `baseline` preset and the default belief engine unless it says otherwise. Figures marked "carried" come from an older file and were not re-run.

**What this file is.** The engine work is split three ways: personalisation, mastery and adaptation. This file covers adaptation only: every mechanism that decides whether, when and how a saved plan changes after the first one. It is the working reference for T025. It is not the T025 report.

**What it leaves out, and where that lives.**

| Left out | Why | Where to read it |
| --- | --- | --- |
| How a belief is updated, the proof rule, belief variants, priors, calibration, the review ladder's schedule | Mastery | `ADAPTIVITY_ARCHITECTURE.md` section 5 |
| How the first plan is built: programme rules, the CP-SAT model and objective, lesson composition, recommended resources, self-study, coverage | Personalisation | `ADAPTIVITY_ARCHITECTURE.md` sections 7 and 8.3, `PERSONALISATION_PIPELINE.md` |

Adaptation uses both through a narrow contract, given in section 1. Nothing else from them is described here.

**Where this file differs from `ADAPTIVITY_ARCHITECTURE.md`** (same day, code at `9942153`): the suite is now 251 tests, not 247; the single-answer and batch paths differ in more cases than its gap 6 names (5.2 here); and gaps 1 to 9, 13, 15, 17 and 22 in section 15 are new. Where the two disagree on adaptation, this one was checked against the code later.

It is an experiment. Nothing here is in `app/` or `engine/` yet.

---

## Contents

1. [Boundaries: what adaptation reads and calls](#1-boundaries)
2. [The rubric row, clause by clause](#2-the-rubric-row-clause-by-clause)
3. [The loop on one page](#3-the-loop-on-one-page)
4. [What starts a change: T1 to T7](#4-what-starts-a-change)
5. [The orchestrator: one compose step for every change](#5-the-orchestrator)
6. [Micro adaptation: how the week changes](#6-micro-adaptation)
7. [T4: interest and evidence disagree](#7-t4-interest-and-evidence-disagree)
8. [Macro adaptation: commands that re-solve the semesters](#8-macro-adaptation)
9. [Impossible requests: relaxation and the minimal conflict set](#9-impossible-requests)
10. [Admin edits and replay (T7)](#10-admin-edits-and-replay)
11. [After the change: verify, save, delta, explanation](#11-after-the-change)
12. [Time: the clock, weeks, and what does not exist](#12-time)
13. [Showing adaptation: the demo and the simulator](#13-showing-adaptation)
14. [Constants](#14-constants)
15. [Known gaps](#15-known-gaps)
16. [Tests and files](#16-tests-and-files)

---

## 1. Boundaries

### 1.1 What counts as adaptation

A piece of code is in scope when it answers one of these:

- **Whether** the plan should change (the triggers and their predicates).
- **When** it changes (per answer or per block, on a command, on an admin edit).
- **How** it changes (repair paths, holds, checks, reviews in the week, options, the re-solve, the conflict search).
- **How the change is recorded and explained** (the delta, the version, the explanation).

### 1.2 What adaptation reads from mastery

Adaptation never updates a belief. It reads these fields of `SkillKTState` (one per student per topic) and nothing else.

| Field | Meaning (owned by mastery) | Which adaptation decision reads it |
| --- | --- | --- |
| `proficiency_demonstrated` | the topic is proven | T1 (false to true); leaves the week; skipped inside repair paths; ends a T3 hold; drops out of the solver's unmet targets; due reviews; closes a T4 gap |
| `assessments_taken` | scored results so far | wheel-spin T2; T4 needs 4; how many check questions are left |
| `consecutive_misses` | misses in a row (a miss is a result under 0.50; a result of 0.70 or more resets it) | baseline T2; whether a flagged topic gets a check or a lesson; the `routine` gate; when a repair path ends |
| `ever_run` | ever had 3 right in a row | wheel-spin T2 |
| `p_mastery` | P(mastered) | baseline T2 (under 0.60); the starting point of RA4KT |
| `last_y_eff` | the latest scored result | the `bridge_pass` gate; T2 after an admin edit |
| `alpha`, `beta` | the grade distribution | T4: `P(grade >= required)` |
| `lcb_25` | 25th-percentile level | "current level" in repair paths; evidence fit of a goal (option B) |
| `predicted_mean` | the estimate | option A's exit at 0.75 and its cost |
| `module_completed` | completed, by a passed course or a completion event | the T3 flag |
| `routine_unlocked` | P >= 0.85 and 3 or more results | the `routine` gate; when a repair path ends |
| `next_review_day` | when a proven topic is due a check | reviews in the week |
| `passed_items` | questions already passed | which question a `fresh` review asks |
| `conformal_ci_90` | the 90% range | shown in the delta and the T4 sentence |

Two read paths exist (`event_store.Store`):

- `append_event` returns the stored state before and after one event. Triggers compare these two.
- `planning_states` returns every topic's state "as of today". With no clock, or a belief engine that does not project, it is the stored state. Compose, the solver and the verifier read this one.

### 1.3 What adaptation calls from personalisation

| Call | What adaptation relies on |
| --- | --- |
| `macro.solve_macro(profile, goal, kg, states, requests, rules)` | Returns a valid plan for the semesters from the current one to the last. Every hard rule is a named group that can be switched off (section 9). Same inputs give the same plan (one worker, seed 0, fixed deterministic time). |
| `micro.bundle(topic, ...)` | A lesson for one topic, with its minutes. Adaptation decides which topics get one and in what order, not what is in it. |
| `coverage.coverage(...)`, `ordinance.standing(...)` | Recomputed in every compose and shown in the delta when they change. |

---

## 2. The rubric row, clause by clause

The Adaptation row (`docs/PS.md` section 7, 15%) is split below into its clauses, plus the PS's strong-versus-weak quiz example. Each maps to code and to a test.

| Clause | Mechanism | Code | A test that shows it | Gap (section 15) |
| --- | --- | --- | --- | --- |
| Changes the plan on **behaviour** | T1, T2, T3 and due reviews; the week is rebuilt from the state on every answer or block | `triggers.detect_triggers`, `Buddy.process_event`, `micro.build_week` | `test_two_misses_fire_t2`, `test_t1_prunes_a_proven_topic`, `test_t3_fires_on_a_completion_and_the_delta_says_what_it_did` | 1, 4 |
| ... on **goal changes** | T6: the goal changes, the semesters are solved again, every belief is kept | `Buddy.change_goal` | `test_t6_goal_switch_keeps_skill_states` | |
| ... on **interest-evidence mismatch** | T4: an offer with two costed options; nothing changes until the student picks | `divergence.py`, `Buddy.choose_option` | `test_t4_offer_reaches_the_plan_the_delta_and_the_explanation`, `test_choosing_b_switches_goal_exactly_as_previewed` | 9 |
| ... on **student overrides** | T5: reject a course, or ask for a course in a semester | `Buddy.reject_course`, `Buddy.request_placement` | `test_rejected_course_is_swapped` | 3 |
| **Explains the trade-offs** | Every version has a delta and an explanation; T4 states each option's cost | `orchestrator.diff`, `narrate.py`, `divergence.details` | `test_the_cost_of_option_a_comes_from_replaying_the_engine`, `test_options_and_coverage_are_written_in_code_even_when_an_llm_narrates` | 7, 8 |
| Says when a request is **not possible** and gives the **best valid option** | The solver drops only the requests in a minimal conflict set, names the rules, and returns the closest valid plan | `macro.solve_macro`, `macro.mus` | `test_impossible_request_returns_mus_and_closest_valid_plan`, `test_t5_impossible_request_is_explained`, `fuzz_macro.py` | 5, 6, 14 |
| **Efficient, no redundant content** | A proven topic leaves the week and the verifier refuses to plan it again; a completed topic gets a short check, not a lesson; RA4KT repairs fewer prerequisites when the target is close | `micro.needed_micro`, `verify.verify_plan`, `micro.bridge`, `micro.ra4kt_select` | `test_proven_prerequisites_are_locked`, `test_completed_course_topics_get_a_bridge_not_a_lesson`, `test_ra4kt_picks_fewer_than_baseline_when_target_is_close` | 4 |
| **Over multiple semesters** | Every re-solve covers all remaining semesters, and a course that only moves semester shows in the delta | `macro.semesters`, `orchestrator.diff` | `test_a_course_that_only_moves_semester_shows_in_the_delta` | 2 |
| Same persona, **strong vs weak quiz** | `demo.py` runs both branches | `demo.scenario` | `test_strong_vs_weak_quiz_cold_start`, `test_strong_vs_weak_quiz_after_practice` | 1 |

---

## 3. The loop on one page

```
   an answer or a completion                 a command
   (EvidenceEvent)                           (student or admin)
        |                                         |
        v                                         v
   log it, update one belief               change the profile, the rules,
   (mastery; returns prev, new)            the catalogue or one logged score
        |                                         |
        v                                         v
   triggers T1..T4                          trigger T5, T6 or T7
   from prev -> new                         named by the command
        |                                         |
        v                                         v
   keep the semester plan                   solve the semesters again
   add a repair path on T2                  (relax and name conflicts if needed)
        |                                         |
        +-------------------+---------------------+
                            v
                    COMPOSE one plan from the current state:
                    settle decisions, T4 gap paths, coverage, standing,
                    the week (reviews, checks, repairs, lessons, holds), T4 offers
                            |
                            v
                    VERIFY (independent)  -- fails --> PlanInvalid, nothing saved
                            |
                            v
                    same as the last version?  -- yes --> no new version
                            |
                            v
                    PlanDelta -> save version N+1 -> explanation
```

Three properties hold everywhere:

1. **One compose step builds every plan.** The week, the holds, the offers, coverage and standing are computed from the current state, whichever call got there. So the same events give the same history (`test_same_events_same_history`), and an admin edit gives the plan that submitting the edited score would have given (`test_admin_edit_matches_submitting_the_edited_score`). The limits: the three carried things in 5.5 are not derived, and an admin edit re-solves the semesters while an answer keeps them, so the two can differ after a placement request or a proof (gaps 3, 4 and 12).
2. **A version is saved only when the plan differs.** An answer that moves a belief but not the plan returns `changed: False` (`test_no_change_means_no_new_version`).
3. **A plan that fails the verifier is never saved.**

The single entry point is `orchestrator.Buddy`:

| Call | Trigger on the version | Re-solves the semesters? |
| --- | --- | --- |
| `initial_plan(sid)` | `INIT` | yes (the first solve) |
| `process_event(event)` | the top of T2, T3, T1, T4, or `NO_TRIGGER` | no |
| `process_events(events)` | the same, over a batch | no |
| `choose_option(sid, "A", topic)` | T4 | no |
| `choose_option(sid, "B", topic)` | T6 | yes |
| `reject_course(sid, code)` | T5 | yes |
| `request_placement(sid, [Request])` | T5 | yes |
| `change_goal(sid, goal_id)` | T6 | yes |
| `admin_edit_score(sid, event_id, score)` | T7 | yes |
| `admin_add_course(course, sids)` | T7 | yes, for each named student |
| `admin_change_rule(key, value, sids)` | T7 | yes, for each named student |
| `options(sid)` | none (read only) | previews option B with a solve, saves nothing |

---

## 4. What starts a change

`triggers.py` defines seven codes. Four come from a belief change, three from a command.

### 4.1 From an answer: `detect_triggers(prev, new, event, y_eff, goal, unit)`

`prev` and `new` are the topic's stored state before and after the event. `y_eff` is the scored result in [0, 1], or `None` for a completion.

| Code | Predicate | What is stored | What it does to the plan |
| --- | --- | --- | --- |
| **T1** `FAST_FORWARD_SKIP` | `prev` not proven and `new` proven | nothing | compose drops the topic from the week; topics that waited on it can start (6.1) |
| **T2** `MICRO_STRUGGLE` | `struggling(new, y_eff, unit)`, below | a repair path under `plan["remediation"][topic]` | repair blocks go into the week ahead of lessons; the topic's dependents wait (6.2) |
| **T3** `COMPLETED_UNVERIFIED` | the event is a `module_completion` and `new` is not proven | nothing (the flag is on the state) | the topic gets a short check; its dependents are held (6.3) |
| **T4** `INTEREST_EVIDENCE_DIVERGENCE` | the topic is a goal target and `diverging(new, required)` | nothing | compose adds an offer with two options (section 7) |

**The T2 predicate** has three forms, chosen by `settings.ACTIVE["struggle_rule"]`. A completion (`y_eff is None`) never fires it.

| Rule (preset) | Fires when |
| --- | --- |
| `two_of_three` (`baseline`) | `consecutive_misses >= 2`, **or** `y_eff < 0.50` while `p_mastery < 0.60`. The reason is "repeated miss" or "weak result". |
| `wheel_spin` (`d017`) | `assessments_taken >= 10` and `ever_run` is false: ten tries on the topic without ever getting three right in a row. |
| `wheel_spin_course` (`i502`) | The same test over a **unit**: every topic taught by the current-semester course that teaches this one. The unit's `assessments_taken` sum to 10 or more and none of its topics has `ever_run`. `Buddy._unit` builds the unit from the first current-semester course, by code, that teaches the topic. A topic no current course teaches is its own unit. |

**The T4 predicate** (`diverging`): `assessments_taken >= 4` and `P(grade >= required) < 0.20`, where `required` is the level the goal sets for that topic and

`P(grade >= g) = 1 - I_g(alpha, beta)` (the regularised incomplete beta; `kt_engine.p_grade_at_least`).

**T3 is a flag first and a trigger second.** The trigger fires only on a completion event. The behaviour (a check, and holds on dependents) follows the flag `module_completed and not proven`, which a passed course also sets in the starting state. So a student can have T3 behaviour in version 1 with no T3 trigger ever fired.

### 4.2 From a command

| Code | Set by |
| --- | --- |
| **T5** `STUDENT_OVERRIDE` | `reject_course`, `request_placement` |
| **T6** `GOAL_SWITCH` | `change_goal`, or option B of a T4 offer |
| **T7** `ADMIN_EDIT` | `admin_edit_score`, `admin_add_course`, `admin_change_rule` |

### 4.3 Priority, and which trigger names the version

`PRIORITY = [T7, T6, T5, T2, T3, T1, T4]`. One event can fire several triggers. They are sorted by this list and the first names the saved version; its reason becomes the delta's `trigger_reason`.

Two things to know:

- `detect_triggers` can only return T1 to T4, so for an answer the working order is **T2, T3, T1, T4**. T5 to T7 never compete with them: a command names its own trigger.
- The full list of triggers is in the call's return value (`out["triggers"]`) only. The `plan_versions` table stores the top one. Checked today: a fourth weak result on a goal topic fired T2 and T4 together; the version is named T2, and the T4 offer shows through the delta's `options` and the explanation.

`triggers.MICRO` and `triggers.MACRO` group the codes but no code reads them.

---

## 5. The orchestrator

### 5.1 One answer, step by step (`Buddy.process_event`)

1. Read the latest plan. Without one the call raises: `initial_plan` must come first.
2. `Store.append_event`: give the event an id, write it to `evidence_log`, apply it to the topic's stored state, return `(event, prev, new)`.
3. Normalise the event again to get `y_eff`.
4. `detect_triggers(prev, new, event, y_eff, goal, unit)`.
5. Read `planning_states`.
6. **Prune** the repair paths carried from the last version (`_prune_remediation`, 6.2).
7. For each T2 found, compute a repair path and store it under the topic.
8. **Compose** with the semester plan kept as it was (`_kept_macro`), the repair paths, and the stored decisions.
9. **Finish**: verify, compare with the last version, build the delta, save, explain (5.4).

T1, T3 and T4 need no step of their own. The week, the holds and the offers are computed in compose from the state.

### 5.2 A batch of answers (`Buddy.process_events`)

For several answers from one sitting. Each answer is logged, updates its belief and fires its triggers exactly as above. Prune, compose, verify and save happen **once**, at the end.

- The delta's belief change for a topic runs from its state before the first answer to its state after the last.
- A T2 found in the batch adds a repair path unless the topic ends the batch proven.
- The version is named by the highest-priority code found anywhere in the batch. With no trigger the reason is "N new results".

Who chooses: `Buddy` offers both calls and the caller picks. The simulator (`real_run.run_student`) reads `settings.ACTIVE["replan"]`: `answer` sends every answer on its own, `block` groups consecutive answers on the same topic within a week.

**The two paths are not always equal** (checked today, mock seed). When a topic fires T2 and then recovers inside one batch without becoming proven, the two end on different plans:

| Preset | Answers on one topic | Answer by answer | As one batch |
| --- | --- | --- | --- |
| `baseline` | 30, 30, 75, 75 | no repair path at the end (the third answer reset the miss streak, so the prune dropped it) | a repair path at the end (it is added after the prune) |
| `baseline` | 30, 30 | same plan | same plan |
| `baseline` | 30, 30, then six at 95 (ends proven) | same plan, 4 versions | same plan, 2 versions |
| `d017` | 30 and 95 alternating ten times, then three at 95 | no repair path | a repair path |

`ADAPTIVITY_ARCHITECTURE.md` gap 6 names one more case, not re-run here: a topic that ends the batch proven. The batch path skips its repair path; the single path can add one when T2 fires with a zero miss streak, which the wheel-spin rules allow.

### 5.3 Compose (`Buddy._compose`)

Inputs: the student, a semester result (kept or freshly solved), the repair paths, the decisions. It reads `planning_states` and builds, in this order:

1. `divergence.settle`: mark an option-A decision done once its gap is closed.
2. `divergence.gap_paths`: the path for each option-A decision still running.
3. `coverage` and `standing` (personalisation; recomputed here so the delta can show a change).
4. `micro.build_week`: the week, with the repair paths, the gap paths, the T3 unlock rule, the current semester's courses, the academic share and today's day (6.5).
5. `divergence.offers`: the open T4 offers.

The result is one dict: `goal_id`, `coverage`, `standing`, `semesters`, `programme`, `excluded`, `self_paced`, `remediation`, `week`, `options`, `decisions`, `method`.

### 5.4 Finish (`Buddy._finish`)

1. `verify_plan(plan, profile, kg, planning_states, rules)`. Any violation raises `PlanInvalid`. The plan is not saved. The event stays in the log and the belief stays updated.
2. If the plan equals the latest version, return `changed: False` with no delta and no explanation.
3. For each T4 offer that is new or changed, compute its evidence and costs (`divergence.details`). An option-B preview runs a full `solve_macro` for the other goal.
4. `diff(old, new)` builds the `PlanDelta` (11.2).
5. `Store.save_plan` writes version N+1 with the trigger, the event id, the plan and the delta.
6. `narrate(delta, llm)` writes the explanation (11.3).

It returns `{version, changed, triggers, delta, explanation}`.

### 5.5 What is carried and what is derived

Only three things pass from one version to the next. Everything else is recomputed from the state.

| Thing | Carried from the last version | Recomputed in every compose |
| --- | --- | --- |
| Semester plan | yes, on answers and on option A | solved again on T5, T6, T7 and option B |
| T2 repair paths | yes, then pruned | the path for a new T2 |
| T4 decisions (`"<goal>:<topic>"` to `A`, `A_DONE` or `B`) | yes, then settled | |
| The week: blocks, held, deferred, reviews | | yes |
| T3 holds | | yes |
| T4 offers and option-A paths | | yes |
| Coverage and standing | | yes |

Rejections are carried in the profile (`locked_out_nodes`), not in the plan. Placement requests are carried nowhere (gap 3).

### 5.6 The switches that change adaptation

| Switch | Values | Default | What it changes here |
| --- | --- | --- | --- |
| `struggle_rule` (preset) | `two_of_three`, `wheel_spin`, `wheel_spin_course` | `two_of_three` | when T2 fires (4.1) |
| `replan` (preset) | `answer`, `block` | `answer` | how the simulator groups answers (5.2) |
| `review_ladder` (preset) | none, or 1, 3, 7, 14, 30, 60, 120 days | none | whether due reviews enter the week (6.4) |
| `review_pick` (preset) | `rotate`, `fresh` | `rotate` | which question a review asks |
| Repair method (`Buddy(method=)`) | `ra4kt`, `baseline` | `ra4kt` | how a T2 path is chosen (6.2) |
| `t3_unlock` (rule, admin can change) | `routine`, `proven`, `bridge_pass` | `routine` | when a flagged topic lets its dependents start (6.3) |
| `academic_share` (rule) | 0 to 1 | 0.60 | the week's split between current courses and the goal (6.5) |
| Planner clock (`Store.now_days`) | none or a day | none | reviews and projected states (section 12) |

Presets are `baseline`, `d017` and `i502` in `settings.py`. `proof_rule` and `review_fail` are in the same presets but belong to mastery.

---

## 6. Micro adaptation

How the week changes. All of it is in `micro.py`.

### 6.1 T1: a proven topic leaves the plan

Nothing is stored for T1. The change comes from four filters that all read `proficiency_demonstrated`:

- `needed_micro`: the goal's unproven targets plus their unproven ancestors. A proven target, and any proven ancestor, is not in the list.
- `course_topics`: a current course's topics, each after its unproven prerequisites. Proven ones are skipped.
- `repair` (inside `build_week`): a proven topic on a repair path is skipped.
- `verify_plan`: a proven topic in any block that is not a check is a violation, so a plan that re-teaches it cannot be saved.

Dependents "open" only if they were held or deferred. There is no general gate: a topic whose prerequisites were never claimed as completed is scheduled foundations first with no hold.

The semester plan does not react to T1 (gap 4).

### 6.2 T2: the repair path

`remediation_path(target, kg, states, method)` returns the list of topics to work through, ending with the target. Two methods.

**Baseline** (`baseline_path`). Every ancestor of the target that is not proven and has `lcb_25 < 0.70`, foundations first, then the target.

**RA4KT then TSPP** (the default). RA4KT picks which prerequisites to repair; TSPP orders them. It follows the reading notes' spec A and has not been checked against the paper. It has no randomness.

*Selection* (`ra4kt_select`). Let `H` be the target's ancestors and `T = max(1, |H|)`.

| Symbol | Definition |
| --- | --- |
| `r0_k` | the prerequisite's current level, `lcb_25(k)` |
| masked | `r0_k < 0.70` and not proven: the only ones allowed to change |
| `d_k` | hop distance from `k` to the target on the prerequisite graph, ignoring direction |
| `w_k` | `exp(-0.7 x d_k)`: nearer prerequisites count more |
| `f(r)` | `sigmoid( logit(p_mastery of target) + 2.0 x sum over masked k of w_k x (r_k - r0_k) )`: the chance of passing the target if the prerequisites rose to `r` |

1. Start `r_k = 0.5` for masked prerequisites and `r_k = r0_k` for the rest.
2. Run 25 steps. In each, compute `f` once, then for every masked `k`:

   `grad_k = -(1 - f) x 2.0 x w_k + (2 x 0.1 / T) x (r_k - r0_k) + (2 x 0.001 / T) x (r_k - r0_k) x d_k`

   `r_k = clip(r_k - 0.25 x grad_k, 0, 1)`

   The first term pushes toward a pass. The second keeps the change small. The third prefers near prerequisites.
3. Rank masked prerequisites by contribution `w_k x (r_k - r0_k)`, largest first, then by distance, then by id. Keep those that rose (`r_k > r0_k`).
4. Add them one at a time until `f >= 0.80`. If it never gets there, all of them are chosen.

It returns the chosen list with `f_before`, `f_after`, the counterfactual levels and the weights. The orchestrator keeps only the path (gap 7).

*Order* (`tspp_order`). Start at the target. Repeatedly walk to the nearest unvisited chosen topic (by hop distance, then id). Reverse the walk so foundations come first. If any topic then sits before one of its own prerequisites, use the graph's topological order instead (`tspp_repaired = True`).

*In the week.* Each path topic that is not proven gets a full lesson block with the reason `REMEDIATE:<target>`. Repair blocks are prescribed sequences, so T3 never holds them. Every other needed topic that is a descendant of a topic being repaired is **deferred** until the repair is done.

*Exit* (`_prune_remediation`). At every re-plan a path is kept only while its target is **not** `routine_unlocked` **and** `consecutive_misses > 0`. So under `two_of_three` the path ends at the first result of 0.70 or more. Under the wheel-spin rules the miss streak is often 0 when the path is made, so the path is dropped at the next re-plan that is not a new T2 on the same topic (gap 10).

*Finding carried from 14 Nov* (`full_pipeline_detailed.md` 8.3, one scenario, one link weight): RA4KT picks the same prerequisites as the baseline unless the target is already close. After two failed quizzes the target's P is about 0.19 and even every prerequisite at 1.0 lifts `f` only to 0.31, so all are chosen.

### 6.3 T3: completed but not proven

| Term | Definition (`micro.py`) |
| --- | --- |
| flagged | `module_completed and not proficiency_demonstrated` |
| check due (`bridge_due`) | flagged and `consecutive_misses == 0` |
| gate open (`gate_open`) | the flagged topic lets its dependents start; depends on `t3_unlock` |

**A check instead of a lesson.** A topic with a check due gets a block with the reason `BRIDGE_VERIFY`. A flagged topic with a miss on record gets the lesson back.

`bridge(topic, kg, state, fresh)` sizes the check:

- `left = min(3, max(1, 3 - assessments_taken))`: up to three questions, fewer as they are answered.
- Mock seed (questions without a format): one item of `5 x left` minutes.
- Real data: quick formats first (`mcq`, `msq`, `short`), all formats only if there are none. Start at question number `assessments_taken mod (questions available)`, so a new check asks questions not asked before while any remain. Take `left` of them.
- `fresh=True` (reviews under `i502`): questions not yet passed come first.

**Holds** (`t3_holds`). For every needed topic, in topological order, look at each direct prerequisite:

```
waiting(k) = union over direct prerequisites p of k:
    p is proven                      -> nothing
    p is flagged and its gate shut   -> {p}
    p is flagged and its gate open   -> nothing
    p is an ordinary unproven topic  -> waiting(p)        (the hold passes through)
```

A topic with a non-empty set is listed in `week["held"]` as `{micro, waiting_on}` and gets no lesson. A held topic that itself has a check due still gets its check. The hold is keyed on the flag, not on what is scheduled, so a failed check never releases anything (`test_a_failed_or_middling_check_never_releases_dependents`).

**The gate**, by `t3_unlock`:

| Mode | Dependents start when | Checked today, mock seed |
| --- | --- | --- |
| `routine` (default) | `routine_unlocked` and `consecutive_misses == 0` | three checks at 75% opened four topics on the third |
| `proven` | never while flagged: only proof | not re-run |
| `bridge_pass` | the latest result is 0.70 or more | not re-run |

Planned courses stay in the semester plan while their topics wait. T3 changes the week only.

### 6.4 Reviews that fall due

With a clock and a `review_ladder`, step 0 of the week takes every topic that is proven, has `next_review_day <= today`, and is in the graph. They are sorted by due day then id, and at most 8 are placed (`REVIEW_CAP_PER_WEEK`). Each is a one-question check (`left` is 1 once three results exist), listed in `week["reviews_due"]`. Reviews come before everything else.

What a failed review does to the belief is mastery's rule. For adaptation the effect is simple: if the topic is no longer proven it is back in `needed_micro`, so its lesson (or its check, if flagged) returns in the next compose.

### 6.5 The week's fill order (`build_week`)

The week is rebuilt from scratch in every compose. `budget = weekly_hours_available x 60` minutes. A block is added only if it fits the budget and the topic has no block yet.

**Setup.**

- `goal_needed`: `needed_micro` (6.1).
- `own`: the plan's courses for the current semester that have a programme semester. Empty on the mock seed.
- `per_course`: each of those courses' topics in study order. `academic`: those lists interleaved.
- `waiting`: the T3 holds over all needed topics.
- `paths`: T2 paths (`REMEDIATE:<t>`) in topic order, then option-A paths (`CLOSE_GAP:<t>`).
- `behind_a_fix`: needed topics that descend from a topic being repaired.
- `no_material`: needed topics with nothing in the catalogue.

**Order, with current courses (the real-data path).** Let `share = budget x academic_share`.

| Step | What gets time | Limit |
| --- | --- | --- |
| 0 | due reviews | 8 topics |
| 1 | repair paths that serve a current course (the target, or a topic it leads to, belongs to one) | half of `share` |
| 2 | each current course's topics, an equal slice per course | `(share - used) / number of courses` each |
| 3 | current courses again, interleaved | what is left of `share` |
| 4 | repair paths that serve the goal | half of what is left of the week |
| 5 | goal topics (`GOAL_PATH`) | the rest of the week |
| 6 | any repair path cut short earlier | the rest of the week |
| 7 | current courses once more | the rest of the week |

**Order without current courses (the mock seed).** Reviews; checks for goal topics (so nothing waits on an unscheduled check); all repair paths; goal topics.

**Inside a lesson pass** (`lessons`), for each topic in order:

1. Skip it if it has a block, has no material, or is already held.
2. If it is behind a fix: **deferred**.
3. If it waits on a check and has no check of its own due: **held**, with what it waits on.
4. Otherwise build a check (if one is due) or a lesson. If it does not fit this pass's limit or the budget: **deferred**.

**Inside a repair pass** (`repair`), for each path in order and each topic on it: skip proven topics and topics that already have a block; if the next block would pass the limit, stop the whole pass. A path cut short continues next week.

**The order shown.** Reviews, then path blocks in path order, then the rest foundations first. `prereqs_first` then moves any block up to just before the first block that needs it, because a repair path may skip a weak prerequisite that a lesson still schedules later.

**Every topic left out says why.** `held` (waits on a check), `deferred` (waits on a repair, or no time), `no_material`, `no_check_material` (a check is due but the catalogue has no question), `unverified` (flagged topics).

---

## 7. T4: interest and evidence disagree

All in `divergence.py`. Offers are recomputed in every compose. The only thing stored is the student's decision.

### 7.1 The offer (`offers`)

For each goal target where `diverging` holds (4.1), unless the decision for `"<goal>:<topic>"` is `A`:

```
{ "A_close_gap": { "path": baseline_path(topic), "target_level": 0.75 },
  "B_pivot":     { "goal": <best other goal>, "still_needs_topic": bool } or None }
```

The plan keeps only this stable shape. The numbers move with every result, so they go in the delta when an offer appears or changes, and in `Buddy.options()`. That way an open offer does not create a version on every answer (`test_an_open_offer_does_not_create_a_version_on_every_result`).

### 7.2 Option B's goal (`pivot`, `evidence_fit`)

`fit(goal) = mean of lcb_25 over the goal's targets`. Using the lower bound means a goal with no scored results does not look strong on priors alone.

The best other goal minimises `(still needs this topic, -fit, id)` over every other goal that has targets. A goal that also needs the diverging topic ranks last and says so. With no other goal there is no option B.

### 7.3 The costs (`details`)

| Option | Cost shown | How it is computed |
| --- | --- | --- |
| A | `path_minutes` | the minutes of a lesson for every topic on the path |
| A | `est_strong_results` | replay `update_skill` with results of 0.90 at exercise weight, one a day, until the estimate reaches 0.75; at most 30, else `None` |
| A | `before_courses` | planned courses that teach the topic or anything downstream of it |
| B | `fit`, `current_fit` | evidence fit of the other goal and of the goal now, each with how many targets have scored results |
| B | `courses_added`, `courses_removed` | a fresh `solve_macro` for the other goal, compared with the current plan |
| B | `coverage_level` | the other goal's coverage |

The offer also carries the evidence: the required level, the number of results, the estimate, its 90% range and `P(reach)`.

### 7.4 The choice (`Buddy.choose_option`)

- With exactly one open offer the topic may be left out. Otherwise it must be named. A bad topic or choice raises `ValueError`.
- **A**: store `A`, keep the semester plan, compose. The version is T4. `gap_paths` then recomputes `baseline_path(topic)` in every compose and schedules it as `CLOSE_GAP:<topic>`. Needed topics downstream of it are deferred. The offer is not shown again while A runs.
- **When T2 and option A cover the same topic**, the T2 path is placed first and a topic gets one block only, so the blocks carry `REMEDIATE:<topic>` and no `CLOSE_GAP` label appears. Checked today: after four weak results and option A, the week held four `REMEDIATE` blocks.
- **B**: store `B`, set the profile's goal to the offer's goal, solve the semesters again. The version is T6. Every belief is kept.

### 7.5 Exit and withdrawal

- Option A ends when the topic is proven or `predicted_mean >= 0.75` (`gap_closed`). `settle` then turns the decision into `A_DONE`. This exit is separate from T2's, which ends on the first pass.
- An offer is withdrawn when the evidence recovers or the goal changes. The delta lists it under `options_withdrawn` and the explanation says so.
- Decisions are keyed by goal and topic. They survive a goal switch and only act under their own goal.

Checked today on the mock seed: four results of 30% on a goal topic opened the offer (`P(reach)` 12%); the cost quoted about 7 strong results at 90%; after choosing A, six results at 95% closed it at an estimate of 0.77.

---

## 8. Macro adaptation

A command changes one input of the solver and solves every remaining semester again (`Buddy._replan_macro`): solve, prune repair paths, compose with the new semesters, finish.

### 8.1 What each command changes

| Command | What it changes | Kept across later re-solves? | Effect on the solve |
| --- | --- | --- | --- |
| `reject_course` | adds the code to `profile.locked_out_nodes` | yes | the course is excluded as `REJECTED_BY_STUDENT`; a course that needs it becomes `PREREQ_NOT_PLANNABLE`; a rejected slot option is replaced by another option of the slot; the goal topics it taught move to self-paced study |
| `request_placement` | passes `Request(course, semester)` for this solve | **no** (gap 3) | adds a group `USER_PLACE_<course>_S<semester>` that forces the placement; if the course or the semester cannot be planned at all, the group is impossible on its own |
| `change_goal` | `profile.goal_id` | yes | the value of every course changes, so courses are added, removed or moved; the week's goal side changes; the old goal's offers go |
| `admin_change_rule` | one entry of `Buddy.rules` | yes | the rule's group gets a new limit |
| `admin_add_course` | adds a course and rebuilds the graph | yes | a new candidate |
| `admin_edit_score` | one logged score, then replay | yes | beliefs change, so unmet targets may change |

**Beliefs feed the solve too.** The solver values a course by the unmet goal topics it teaches, and a proven topic is not unmet. So proof can remove a course, but only at the next re-solve. Checked today: after proving all three topics a planned course teaches, no answer changed the semesters; the next command that re-solved dropped the course and pulled another one a semester earlier.

### 8.2 A compulsory course cannot be rejected

Three guards, each independent:

1. `reject_course` raises `ValueError` when the course is compulsory in the student's programme, ahead or as a backlog.
2. `macro.candidates` ignores a rejection of a compulsory course written straight into the profile.
3. `verify_plan` refuses a plan that leaves a compulsory course out as rejected.

Test: `test_no_path_removes_a_compulsory_course`.

### 8.3 A goal switch keeps everything learned

`change_goal` writes only `goal_id`. Skill states, the evidence log, rejections and decisions are untouched (`test_t6_goal_switch_keeps_skill_states`). An unknown goal raises `KeyError`.

Checked today: switching the mock student from the software goal to data analytics added two courses, removed one, added one topic to the week and restated coverage.

---

## 9. Impossible requests

This is the mechanism behind "say clearly when a request is not possible and offer the best valid option". It is in `macro.solve_macro` and `macro.mus`.

### 9.1 Named rule groups

Every hard rule in the model belongs to a named group. A group is enforced only while its assumption literal is on, so the solver can be asked "is this set of rules feasible?" for any subset.

| Group name | Rule |
| --- | --- |
| `PROGRAMME_CORE_<course>` | a compulsory course still ahead is planned |
| `PROGRAMME_SLOT_<slot>` | an elective slot still ahead holds exactly one course |
| `OFFERED_<course>` | a course runs only where its semester rule allows |
| `PREREQ_<a>_BEFORE_<b>` | a prerequisite in a strictly earlier semester |
| `CREDIT_CAP_S<n>`, `TOTAL_CREDIT_CAP_S<n>`, `CONTACT_HOURS_CAP_S<n>` | per-semester caps |
| `OPEN_ELECTIVE_SLOTS`, `ONE_PER_SLOT_<slot>` | elective limits |
| `MUTEX_<a>_<b>` | two courses never in one semester |
| `USER_PLACE_<course>_S<n>` | the student's request |

### 9.2 The relaxation

```
active = every group
ok = solve(active)

if not ok:                                   # stage 1: programme requirements
    prog = the PROGRAMME_* groups;  base = the rest
    if prog and feasible(base):
        keep = []
        for g in prog, in name order:
            if feasible(base + keep + [g]):  keep.append(g)
            else:                            dropped.append(g)
        active = base + keep;  conflict = dropped;  ok = solve(active)

while not ok:                                # stage 2: the student's requests
    core = mus(active)                       # a minimal set of groups that cannot all hold
    conflict = conflict + core
    drop = the USER_* groups in core, or else its PROGRAMME_* groups
    if drop is empty:  raise "rules alone are infeasible"
    remove drop[0] from active;  dropped.append(drop[0]);  ok = solve(active)

for each request whose course is not a candidate:
    conflict.add("<course>: <why it was excluded>")

status = "OK" if conflict is empty else "INFEASIBLE_RELAXED"
```

`feasible` stops at the first valid plan. `solve` optimises.

What this gives:

- **An institute rule is never dropped.** Caps, offerings, prerequisites, mutex pairs and elective limits stay on. Only `PROGRAMME_*` and `USER_*` groups can go, and every one that goes is named.
- **The order matters.** Stage 1 runs with the student's requests still on. So when a request and a programme requirement cannot both fit, the code as written drops the programme requirement and keeps the request. A request is dropped only in stage 2, when the plan is still infeasible without the programme requirements that did not fit. I read this from the code and could not reproduce it: the mock seed has no programme, and three requests tried on one real student were all met with no conflict (gap 22).
- **Only the requests in a conflict are dropped.** A request that can be met is met. Checked today: asked for two courses in semester 5 after rejecting one of them, the plan moved the first to semester 5 and named the second as `MA204: REJECTED_BY_STUDENT, USER_PLACE_MA204_S5`.
- **The plan returned is valid.** It goes through the verifier like any other.

### 9.3 The minimal conflict set (`mus`)

A deletion filter:

```
core = active
for g in active:
    trial = core without g
    if trial is still infeasible:  core = trial      # g was not needed for the conflict
return sorted(core)
```

Every group left in `core` is necessary: take any one out and the rest can be satisfied. That is what makes the list worth showing to a student. The cost is one feasibility call per group, and stage 2 runs it again after each dropped request.

### 9.4 How it reaches the student

`MacroResult.mus` becomes the delta's `mus_conflicts`. The template says: "Your request can't be met because these rules conflict: ... This is the closest valid plan." The names are the raw group ids (gap 6). `MacroResult.dropped_requests` lists the dropped `USER_*` groups but is not passed on.

A re-plan from an answer keeps the semesters through `_kept_macro`, whose conflict list is empty, so a conflict is reported once, in the version that hit it.

### 9.5 How well it is tested

Carried from `EVALUATION_CHECKLIST.md` (15 Nov, `fuzz_macro.py`, not re-run today):

- Mock catalogue: 5,000 cases at seeds 1 and 2, 0 plans rejected by the verifier, all 961 planted conflicts named, median 1 ms, max 40 ms.
- Real catalogue: 15 cases, 0 rule breaks, 4 of 4 planted conflicts named. **One infeasible case took 105 s** (about 755 groups, a core of 125, 3,772 solver calls).

Checked today on the mock seed: a re-solve averaged about 1 ms and `process_event` about 0.7 ms.

---

## 10. Admin edits and replay

The evidence log is the truth. The per-topic state is a cache that `Store.replay` rebuilds from the starting state and the log, in event order, with a frozen calibration. Two replays give the same state.

`Buddy.admin_edit_score(sid, event_id, new_score)`:

1. Read `planning_states` (before).
2. `Store.admin_edit_and_replay`: rewrite that event's `raw_score`, write the edit to `admin_log`, replay.
3. List the topics whose state changed, with before and after.
4. Prune the carried repair paths against the new states.
5. For each changed topic, run the **same T2 predicate a live answer uses**, on its latest result: struggling adds a repair path, not struggling removes one.
6. Solve the semesters again, compose, finish as T7.

Because compose derives the week, the holds and the offers, an edit gives the plan that submitting the edited score would have given (`test_admin_edit_matches_submitting_the_edited_score`, `test_admin_edit_that_makes_a_fourth_weak_result_matches_submitting_it`). Step 6 is the exception: the edit re-solves the semesters and a live answer does not, so the semester plans can differ where gaps 3 and 4 apply.

`admin_add_course` and `admin_change_rule` validate, log to `admin_log`, and re-solve for the students named. `admin_change_rule` rejects an unknown key or a bad value. `reset_all` restores the catalogue, the rules, the students, the evidence and the plans to the seed.

---

## 11. After the change

### 11.1 The verifier, as it guards adaptation (`verify.py`)

`verify_plan` imports neither the solver nor OR-Tools (`test_verifier_imports_no_solver`) and re-derives each rule from the catalogue, the profile and the planning states. The checks that matter for a re-plan:

| Check | Protects |
| --- | --- |
| a proven topic appears only as a check | no redundant content |
| no lesson is planned while it waits on a closed T3 gate; every `held` entry names exactly the right checks (its own recursive code, not the planner's) | T3 |
| a rejected course is not planned, unless compulsory | T5 |
| a compulsory course is never dropped as rejected; a slot is "all options rejected" only if true | T5 |
| every semester rule holds on the re-solved plan | T5, T6, T7 |
| the week fits the budget, is at least 60% active, and never puts a topic before a direct prerequisite | every re-plan |
| T4 options name real topics and goals | T4 |
| coverage and standing equal what the data gives | every re-plan |

### 11.2 The delta (`orchestrator.diff`, `schemas.PlanDelta`)

Every saved version records what changed against the one before.

| Field | Content |
| --- | --- |
| `version_from`, `version_to`, `trigger_code`, `trigger_reason` | which change, and why |
| `kt_changes` | per topic touched: estimate, lower bound and P before and after, and the 90% range |
| `added_courses`, `removed_courses`, `moved_courses` | the semester plan; a move is `{course, from, to}` |
| `inserted_micro_bundles`, `pruned_micro_bundles`, `updated_micro_bundles` | week blocks added, removed, resized (with `checks_left`); a block is keyed by topic and reason |
| `unverified`, `held`, `released` | T3: newly flagged, newly held, and released. "Released" means the lesson really opened, not that the topic moved to another queue |
| `options`, `options_withdrawn`, `decisions` | T4: offers new or changed with their costs, offers gone, choices new or changed |
| `mus_conflicts` | the rules behind a request that could not be met |
| `coverage`, `standing` | only when they changed |
| `other_changes` | any other plan field that differs |

No version is saved with nothing to show: if the plans differ and none of the lists says how, a fallback names every key that differs (`test_diff_names_differing_keys_when_nothing_else_shows`).

### 11.3 The explanation (`narrate.py`)

**The template** always works and is the default. It has two parts:

- `core`: the version line with the trigger and reason, each belief change, then one sentence per non-empty delta list (flagged, added this week, resized, removed or moved later, waiting, now open, courses added and removed, moved, the conflict sentence, decisions, withdrawn offers).
- `required`: the T4 option sentences with their evidence and costs, the coverage statement, the standing sentence.

**With an LLM** (only when one is passed to `Buddy`):

1. The model gets the delta as JSON **without** `options`, `coverage` and `standing`. Those three are always written in code and appended.
2. Its text is checked (`narrate.check`): every course code, topic id and number must be in the facts. Numbers match in their usual spellings (0.8123 as 0.81 or 81%); whole numbers up to 10 pass as wording.
3. Anything invented, an empty reply, a timeout or any provider error falls back to the template. The plan is already saved by then, so a failed call never blocks a change.

The check catches invented facts. It does not catch a wrong reason built from real facts (gap 8). Carried from `full_pipeline_detailed.md` 8.8: in one live run on three students, 210 of 218 explanations passed the check and 8 fell back.

---

## 12. Time

- **The clock** is `Store.now_days`, `None` by default. Only a caller sets it; the simulator sets it to `7 x week` at the start of each week.
- **What the clock changes.** `planning_states` projects each belief to that day (a no-op unless the belief engine projects; that rule is mastery's). `build_week` gets `today`, so due reviews enter the week.
- **There is no tick.** A plan is composed only when an answer or a command arrives. Time passing alone makes no version. A review that falls due is placed by the next compose after its day.
- **There is no semester end.** No code advances `current_semester` or adds to `completed_courses` after the profile is built. "Multiple semesters" today means every re-solve plans all remaining semesters; it does not mean the student moves through them (gap 2).

---

## 13. Showing adaptation

### 13.1 The demo (`demo.py`, mock seed)

`python -m experiments.prototype_1.demo` runs the PS's own example and each command. Output checked today (`baseline` preset, RA4KT):

| Case | Quiz 92% | Quiz 35% |
| --- | --- | --- |
| Cold start | no trigger, plan unchanged | T2: four repair blocks replace three checks |
| After two exercises at 88% | T1: three goal topics open | no trigger, plan unchanged |

Then, on the weak branch: a rejection removes a course and restates coverage; a double placement request meets one and names the conflict for the other; a goal switch adds two courses and removes one; an admin raising the quiz to 90 removes the repair blocks. Version history: `INIT, T2, T5, T5, T6, T7`.

It also shows T3 (three checks, then four topics open), T4 (the offer, then option A) and a goal with partial coverage.

### 13.2 The simulator (`real_run.py`, `full_run.py`)

`real_run.run_student` plays a student with a hidden true mastery per topic against the pipeline, week by week. For adaptation the points that matter:

- The week's questions are read **once**, at the start of the week, from the plan then in force. Re-plans during the week are saved, but the student sees them from the next week.
- Answers go in one at a time (`answer`) or per run of answers on the same topic (`block`).
- It never sends a completion event, so T3 comes only from passed courses.
- A `PlanInvalid` is counted (`invalid`) and the run continues.

`full_run.py` adds two commands after the weeks (reject a planned elective, switch between the two mapped goals) so the semesters are re-solved, and writes per student: every version (`*_plans.sqlite`), the semester plan at the start, at the end and at every version that changed it (`*_semester_plan.md`), the week the student faced each week (`*_weekly_plans.md`), one row per version (`*_versions.md`), and the explanations.

```
.venv/bin/python -m experiments.prototype_1.demo
.venv/bin/python -m experiments.prototype_1.full_run --weeks 6
.venv/bin/python -m experiments.prototype_1.fuzz_macro --n 500 --seed 0
```

The second needs the graph and the synthetic student files pulled first, and takes `--preset d017` or `--preset i502` (with `i502`, see gap 19). Only the first was run today.

Carried from `full_pipeline_detailed.md` 8.2 (not re-run): on real data the `two_of_three` rule fired T2 on about 40% of answers; counting wheel-spin per course cut T2 from 72 to 37 on 3 students over 14 weeks.

---

## 14. Constants

Only the numbers adaptation itself uses. None is fitted. "Notes" means the value came from the reading notes (`docs/reading/adaptation_implementation.md`), which give no source for it.

| Area | Constant | Value | Where | Status |
| --- | --- | --- | --- | --- |
| T2 `two_of_three` | miss streak; weak result; P under | 2; 0.50; 0.60 | `triggers.py` | notes |
| T2 wheel-spin | tries; run | 10; 3 | `settings.py` | Beck and Gong 2013 |
| T4 | results needed; chance under | 4; 0.20 | `triggers.py` | notes |
| Repair | mask below; link weight; distance decay | 0.70; 2.0; 0.7 | `micro.py` | notes; the link weight was picked here |
| | steps; step size; penalties | 25; 0.25; 0.1 and 0.001 | `micro.py` | notes |
| | ready at | 0.80 | `micro.py` | notes |
| T3 check | questions; minutes each on the mock seed | up to 3; 5 | `kt_engine.GATE_N`, `micro.py` | notes |
| T3 gate | `routine`; `bridge_pass` | P >= 0.85 with 3 results and no miss; latest >= 0.70 | `micro.gate_open` | the default awaits the tech lead |
| Reviews | cap a week | 8 | `settings.py` | guess |
| Week | academic share; repair share | 0.60; 0.50 | `rules.py`, `micro.py` | guess (a product choice) |
| T4 option A | gap target; assumed score; most results tried | 0.75; 0.90; 30 | `divergence.py` | notes |
| Solver | workers; seed; time limit | 1; 0; 5.0 deterministic units | `macro.py` | fixed for repeatable results |
| Explanation | timeout; calls a run | 10 s; 25 | `settings.py` | guess |

---

## 15. Known gaps

Found by reading the code and by the probes run today, unless marked carried. None is fixed here.

**Gaps a judge would meet first**

1. **The strong-versus-weak quiz changes little.** Checked today on one mock student, cold start. Under `baseline` the strong quiz changes nothing (one result cannot prove a topic) and the weak one adds a repair. After two good exercises the weak quiz changes nothing either. Under `d017` and `i502` **neither** quiz changes the plan, because wheel-spin needs ten tries. This is the PS's named example of adaptation.
2. **No semester ever ends.** Nothing advances `current_semester` or records a completed course, so the question "does a change in semester 2 carry into 3 and 4?" can only be answered by one re-solve, not by a journey.
3. **A placement request is forgotten.** Checked today: a course moved to semester 5 on request went back to semester 3 at the next unrelated re-solve. Rejections are kept; placements are not stored anywhere.
4. **Proof does not touch the semester plan until a command re-solves it.** A course whose topics are all proven stays planned in the meantime (checked today). T1 and a T4 answer never re-solve.
5. **A refusal is an exception, not an explained version.** Rejecting a compulsory course, an unknown goal, or option B with no other goal raises with a message. No version, delta or explanation is written, and no alternative is offered.
6. **Conflicts are named by internal ids** (`USER_PLACE_MA204_S5`, `MA204: REJECTED_BY_STUDENT`), not in sentences.
7. **The reason for a repair path is thrown away.** RA4KT returns `f_before`, `f_after` and the weights; only the path is stored, so the explanation can say what was added but not why those prerequisites.
8. **Trade-offs are costed for T4 only.** T5 and T6 list courses added and removed without saying what the student gains or loses. The narration check cannot tell a true reason from a wrong one built of real facts (carried, `EVALUATION_CHECKLIST.md`).
9. **Only the top trigger is stored on a version.** When T2 and T4 fire together the version says T2; T4 is visible only through the offer.

**Gaps in the mechanism**

10. **Wheel-spin repair paths are short-lived.** The prune keeps a path only while the miss streak is above 0, but wheel-spin fires on "never three in a row" (carried, `ADAPTIVITY_ARCHITECTURE.md` 15).
11. **Holds, the prune and the `routine` gate read the baseline gate** (`routine_unlocked`) under every proof rule, so a topic can open its dependents under one rule and be proven under another (carried).
12. **Answer-by-answer and batch re-plans can end on different plans** when a topic fires T2 and recovers mid-batch without being proven (5.2, checked today under `baseline` and `d017`).
13. **An invalid plan leaves the belief ahead of the plan.** The event is logged and the state updated before the verifier runs. On `PlanInvalid` nothing is saved, nothing retries, and plan history has no record of it.
14. **The conflict search can be slow.** One real-catalogue case took 105 s (carried, 9.5).
15. **`reject_course` accepts an unknown code** silently (checked today: no error, no change).
16. **Due reviews wait for the next answer or command**, because nothing composes on time alone (section 12).
17. **One repair path cut short stops every later path on that side** for the week (`repair` returns on the first block that does not fit).
18. **A check with no question can never be passed.** Such topics are listed in `no_check_material` and stay flagged, so their dependents stay held (carried: 934 of 1,583 topics had no question on graph `fa769de`).
19. **Projected beliefs can un-prove a topic the stored state calls proven** under `i502` with a projecting belief engine, which moves topics back into the week (carried; the cause is on the mastery side).
20. **The event priority is partly nominal** and `MICRO`/`MACRO` are unused (4.3).
21. **T5 has two forms only**: reject a course, and place a course in a semester. There is no "lighter semester" or credit preference.
22. **A placement request may be able to push out a compulsory course.** The relaxation drops programme requirements before it drops requests (9.2), and the verifier accepts a compulsory course left out when the plan names it as not placed. The `reject_course` guard does not cover this path. Read from the code, not reproduced on data.

---

## 16. Tests and files

### 16.1 Tests, by mechanism

All under `experiments/prototype_1/tests/`. Run with `.venv/bin/python -m pytest experiments/prototype_1/tests -q` (about four minutes).

| Mechanism | File | Tests |
| --- | --- | --- |
| T1 to T4 predicates | `test_sprint3.py` | `test_two_misses_fire_t2`, `test_strong_run_fires_t1_once`, `test_completion_without_proof_fires_t3`, `test_divergence_fires_t4_after_four_weak_results` |
| Wheel-spin per course | `test_i502.py` | `test_course_wheel_spin_counts_a_courses_topics_together`, `test_course_wheel_spin_is_quiet_once_any_topic_of_the_course_had_a_run_of_three` |
| Repair paths | `test_sprint3.py` | `test_remediation_is_foundations_first_and_deterministic`, `test_ra4kt_picks_fewer_than_baseline_when_target_is_close`, `test_tspp_repairs_a_bad_order`, `test_week_puts_remediation_first_and_defers_dependents` |
| T3 holds, checks, unlock modes | `test_sprint5.py` | `test_t3_holds_what_depends_on_a_completed_but_unproven_topic` through `test_t3_history_has_no_empty_delta`, `test_routine_rule_stays_shut_when_the_latest_result_is_a_miss` |
| T4 offers and choices | `test_sprint5.py` | `test_t4_offer_reaches_the_plan_the_delta_and_the_explanation` through `test_t4_history_is_deterministic_and_never_shows_an_empty_delta` |
| The loop, versions, T5 to T7 | `test_sprint4.py` | all twelve, including the strong-versus-weak pair |
| Impossible requests | `test_sprint3.py`, `test_fuzz_macro.py` | `test_impossible_request_returns_mus_and_closest_valid_plan`, `test_credit_cap_conflict`, `test_no_plan_breaks_a_rule_and_planted_conflicts_are_named` |
| Compulsory courses | `test_real_data.py` | `test_no_path_removes_a_compulsory_course` |
| The week under current courses | `test_real_data.py` | `test_the_week_puts_the_current_semesters_courses_first_and_keeps_time_for_the_goal`, `test_repairs_do_not_crowd_the_current_courses_out_after_week_one` |
| Reviews in the week | `test_i502.py` | `test_a_fresh_review_skips_questions_already_passed` |
| Everything together | `test_random_walk.py` | seeded walks mixing answers and every command: no plan fails the verifier, every version shows a change, the same seed gives the same history |

I found no test for gaps 2 to 5, 12, 13 or 15 above. The strong-versus-weak pair covers gap 1 under `baseline` only.

### 16.2 Files, by role in adaptation

| File | Role |
| --- | --- |
| `triggers.py` | T1 to T7, the T2 and T4 predicates, the priority |
| `orchestrator.py` | `Buddy`: answers, batches, commands, admin edits, compose, finish, the prune, the delta |
| `micro.py` | repair paths (RA4KT, TSPP, baseline), T3 flags, checks, gates and holds, reviews in the week, the week's fill order |
| `divergence.py` | T4 offers, options, costs, settling a decision |
| `macro.py` | the re-solve; the relaxation and the minimal conflict set (its model belongs to personalisation) |
| `event_store.py` | the log, replay, the admin edit, plan versions, planning states |
| `verify.py` | the independent check on every plan |
| `narrate.py` | the template, the LLM path and its fact check |
| `schemas.py` | `EvidenceEvent`, `PlanDelta`, and the `SkillKTState` fields read here |
| `settings.py`, `rules.py` | the switches in 5.6 |
| `demo.py`, `real_run.py`, `full_run.py`, `fuzz_macro.py` | showing and stress-testing adaptation |
