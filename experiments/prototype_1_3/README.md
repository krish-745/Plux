# Prototype 1: the adaptation pipeline (stream 5)

A working build of the pipeline in `docs/reading/adaptation.md` and `docs/reading/adaptation_implementation.md`, with the six changes agreed on 2026-11-12 (listed in the second file). It is an experiment: it supplies candidates and baselines for T010 (A1, A4, A6, R1) and is not the product engine. `engine/` and the D010 contracts stay as they are until T010 picks winners.

```bash
.venv/bin/python -m pytest -q experiments/prototype_1_3/tests   # 163 tests, about 5.5 s
.venv/bin/python -m experiments.prototype_1_3.demo               # strong vs weak quiz; T5-T7; T3; T4; coverage
.venv/bin/python -m experiments.prototype_1_3.demo --method baseline
.venv/bin/python -m experiments.prototype_1_3.bench              # timings
RUN_LIVE_LLM=1 LLM_MODEL=... .venv/bin/python -m experiments.prototype_1_3.demo   # narration by the LLM
```

## Modules

| File | Notes module | What it does |
| --- | --- | --- |
| `schemas.py` | 1 | Pydantic contracts, plus `Calibration` (frozen globals, change 1) |
| `stats.py` | 2 | logit, sigmoid, Beta pdf, `betainc` (Lentz), `beta_ppf` (bisection); standard library only |
| `kt_engine.py` | 3 | Priors, single-event update (difficulty, forgetting, Beta buckets, tempered HMM), dual gate, `calibrate()` |
| `graph.py` | 4 | 4-layer graph, mock seed (3 goals, 8 courses, 15 topics, 45 resources, 4 milestones), `micro_layer_from_kg()` |
| `event_store.py` | 5 | SQLite log, cached state, replay, admin edit and replay, reset, plan versions |
| `normalizer.py` | 6 | The notes' `normalize_signal`, minus onboarding signals (change 3) |
| `triggers.py` | 7 | T1–T4 from state changes; T5–T7 come from commands in the orchestrator |
| `micro.py` | 8 | RA4KT (spec A) + TSPP, the plain baseline, bundles, checks, T3 holds, the week |
| `macro.py` | 9 | CP-SAT over remaining semesters; every rule is a named group; MUS by deletion filter; closest valid plan |
| `divergence.py` | 7, 9 | T4: offers, the evidence and cost behind each option, and what a choice does |
| `coverage.py` | — | The coverage boundary and its statement |
| `rules.py` | — | Rules an admin can change, with defaults |
| `verify.py` | 10 | Independent plan check; an import test keeps OR-Tools and the solvers out |
| `orchestrator.py` | 10 | `Buddy.process_event`, `choose_option`, `reject_course`, `request_placement`, `change_goal`, `admin_*` |
| `narrate.py` | 10 | Template by default; an LLM through `app/llm` only when passed in; invented codes fall back to the template |

The personas are Riya, Kabir and Meher from `docs/product/students.md`. Riya stands in for the notes' "S1024". Their goals are mapped to the nearest mock goal; the mock has no founder or designer goal.

## How a plan is built

One compose step builds every plan, whatever caused it. The week, the T3 holds, the T4 offers and the coverage boundary are computed there from the current state. So a live event, an admin edit and a replay give the same plan by construction, and tests check it. Three things are carried from the previous version: the semester plan (a micro trigger leaves it alone), T2's remediation paths, and the student's decisions.

Every field of a plan shows up in the PlanDelta when it changes, including a course that only moves semester. If two plans differ and nothing else shows it, the delta names the keys that differ, so no version is ever saved with nothing to show.

`tests/test_random_walk.py` checks this without hand-picked scenarios: 27 seeded walks mix evidence events and every command, for all three students and all three unlock rules. They assert that no plan fails verification, that every version shows a change and that the same seed gives the same history. A one-off sweep of 360 walks saved 6,393 plan versions with no failure.

## T3: completed but not proven

A topic from a passed course, or a module marked complete, is **flagged** until proficiency is demonstrated. While flagged:

- It gets a **check** in place of a lesson: 15 minutes for three quick items, shrinking as they are done. If a check is failed, the lesson comes back.
- **Lessons that depend on it are held**, each naming the nearest check it waits on. The hold follows the flag, so a failed check never releases anything.
- Checks get the week's time first, so nothing waits on a check that isn't scheduled.
- Remediation (T2) and gap-closing (T4) paths are prescribed sequences and are not held.
- **Planned courses stay in the semester plan.** Eligibility for CS201 is the institute's rule (CS101 passed), and T3 is a micro-level trigger in the notes. The notes' "refuses to unlock dependent courses" is not applied to courses.

When the dependents open is a rule, `t3_unlock`, which an admin can change. **The default is a proposal, not an agreed decision.**

| Rule | Dependents open when | Riya: call-stack checks before Recursion opens |
| --- | --- | --- |
| `routine` (default) | The notes' routine-progression gate: P(L) ≥ 0.85 and N ≥ 3, and the latest result is not a miss | 3 checks (15 minutes), at 75% or above |
| `proven` | Proficiency demonstrated (adds lcb₂₅ ≥ 0.70) | 3 at 95%; 4 at 80%; 15 at 75%; never at 70% (not in 200) |
| `bridge_pass` | The latest result is a clear pass (≥ 0.70) | 1 check (5 minutes) |

`proven` is what "hold until proven" means literally, but the goal itself only asks for 0.70, and a student steady at 70% never gets the lower bound over 0.70. The notes separate routine progression (P(L), N) from skipping and certifying (lcb₂₅), so `routine` follows them. The "not a miss" part is added here because of finding 2.

What it costs, measured:

- **Riya's first week drops from 480 planned minutes to 115**: three checks and one lesson, with six topics waiting. In week order (Arrays, Pointers, Call stack) she needs 9 passed checks, 45 minutes, before Recursion opens; 3 if she takes the call-stack checks first.
- **Meher, who never took the course, still gets Recursion in week one with no gate** (four lessons, 295 of 360 minutes). Only a claimed-but-unchecked topic gates. The notes' model would gate every topic on its prerequisites (the "outer fringe"). That changes what a week means, so it is a decision for the leads and is not built.

## T4: interest and evidence disagree

An **offer** exists for each goal topic where, after at least 4 assessed results, the chance of reaching the goal's level is under 20%. It is derived from state, keyed by topic, and reaches the plan, the PlanDelta and the explanation.

- **Option A, close the gap:** the unproven weak prerequisites, then the topic, until the estimate reaches 0.75. It has its own exit: T2's remediation ends on the first pass, and this does not. Its cost is stated two ways: minutes of material on the path, and how many strong results the engine needs, found by replaying the engine at 90% per result.
- **Option B, change goal:** the other goal the evidence fits best, with a preview of the courses it would add and drop and its coverage level. Fit is the mean lower bound (lcb₂₅) over the goal's topics, and the sentence says how many of them have assessed results, so a goal with no evidence is not passed off as a strong fit. A goal that also needs the diverging topic ranks last and says so.
- **Nothing changes until the student chooses** (`Buddy.choose_option`). A keeps the gap work in the week under `CLOSE_GAP` and holds the topic's dependents. B switches goal exactly as previewed, keeping every skill state. The decision is stored and the offer is not repeated while A is running.
- The offer is withdrawn, and the explanation says so, when the evidence recovers or the goal changes.

The plan stores only an offer's stable shape (path, goal). The numbers move with every result, so they go in the PlanDelta when an offer appears or changes, and in `Buddy.options()`. An open offer therefore doesn't create a version on every result.

## The coverage boundary

Every plan carries a coverage statement computed from data, and the explanation states it whenever it is new or has changed.

| Level | Meaning |
| --- | --- |
| `full` | Someone has reviewed the goal and declared nothing missing (`outside_catalogue: []`), and every listed topic has a course or material |
| `unreviewed` | The catalogue has what it lists, but nobody has recorded whether the goal needs more |
| `partial` | The goal declares areas the catalogue has nothing for, or a listed topic has no course and no material, or the goal has no topic-by-topic map |
| `none` | Nothing in the catalogue for the goal |

- **The boundary is data.** Each goal declares `outside_catalogue`. Unset is `unreviewed`, never `full`.
- **Eligibility limits are kept apart from the boundary.** CS302 needing a CGPA of 7.5 is a limit on Riya, not a hole in the catalogue: her coverage stays `full`, the sentence names the CGPA that would unlock it, and those topics go to self-paced study. A course the student turned down is treated the same way.
- **A topic with no course and no material is listed**, in the week (`no_material`) and in the boundary. It used to drop out silently.
- **The verifier re-derives the boundary** and rejects a plan that overstates its level or drops a declared gap. It cannot catch a goal whose curator forgot to declare a gap: only a review can.
- The coverage sentences and the T4 options are written in code even when an LLM narrates the rest, and the model is not sent those fields.

## Choices beyond the notes

- **Spec A defaults:** β_link = 2.0, full gradient (all three loss terms), and selection keeps the smallest prefix ranked by w_t·Δr that lifts f_KT to 0.80.
- **RA4KT's "current level" of a topic is its lcb₂₅**, so a prior from a passed course isn't treated as mastered.
- **A passed course sets `module_completed`** on the topics it teaches (Stage 1 of the notes).
- **`t3_unlock` defaults to `routine`**, with the latest result not a miss (see T3).
- **A T3 hold names the nearest unproven check**, not the whole chain behind it.
- **Option B's fit uses lcb₂₅**, not the mean, and only goals with topics can be offered.
- **No new plan version when nothing changed.** An event that changes state but not the plan returns `changed: False`.
- **A plan that fails verification is never saved.** The orchestrator raises `PlanInvalid`.
- **The solver considers the prerequisites of every course it might plan**, and a request that is impossible on its own names why (for example `CS302: CGPA_BELOW_MIN`).

## Findings so far (for T010)

1. **RA4KT matches the baseline in the usual case.** After two failed Recursion quizzes, P(L) is about 0.19. Even with every prerequisite flipped to 1.0, f_KT reaches only 0.31, so RA4KT keeps every weak prerequisite, exactly like the baseline. It picks fewer only when the target is already close (P(L) ≈ 0.75; `test_ra4kt_picks_fewer_than_baseline_when_target_is_close`). This rests on one scenario and on β_link = 2.0, a default chosen here because the spec gave none. A4 should sweep β_link and the 0.80 bar before deciding RA4KT is worth its complexity.
2. **One weak quiz after good practice changes nothing, and opens the routine gate.** Two 88% exercises, then a 35% mid-semester quiz: P(L) only drops from 0.99 to 0.87, so T2 (P(L) < 0.60) doesn't fire and the plan is unchanged. Worse, the state is now N = 3 and P(L) ≥ 0.85, so `routine_unlocked` turns on with a failed quiz as the latest evidence (`test_finding_gate_opens_after_a_failed_quiz`). Only the lcb₂₅ part of the gate still holds. The cause is the tempering (κ) and the 15% learning step. On a cold start the same quiz does fire T2. A1 and A6 should decide whether the latest result must be a pass, as D010's failing-leaf rule says.
3. **The timing claims are off by 15 to 800 times.** They are still fast enough for the next turn:

   | Measured (this laptop, p50) | Notes claimed | Actual |
   | --- | --- | --- |
   | `beta_ppf` | ~8 µs | 114 µs |
   | `update_skill`, one event | — | 107 µs |
   | Replay 400 events from SQLite | < 50 µs | 43 ms |
   | Admin edit and replay, 400 events | < 1 ms | 43 ms |
   | `process_event` end to end | < 15 ms | 1.0 ms |
   | CP-SAT macro re-solve | — | 1.4 ms |

4. **Two admin bugs, found in review and fixed with tests:** an admin score edit used a different struggle rule from a live event (`test_admin_edit_matches_submitting_the_edited_score`), and reset kept admin-added courses and changed rules (`test_reset_undoes_catalogue_and_rule_edits`; reset is now `Buddy.reset_all`).
5. **The verifier caught a real bug.** RA4KT skipped a weak prerequisite that the goal path then scheduled later in the same week, so a topic was taught before its prerequisite. `micro.prereqs_first` fixes the order, and a regression test covers it.
6. **The dual gate can never be met by a student steady at the goal's own level.** The goal asks for 0.70; at 70% per check lcb₂₅ stays under 0.70 after 200 checks, and at 75% it takes 15. Anything gated on demonstrated proficiency inherits this. A1 should set the lcb bar and the goal level together.
7. **Four weak results cost about 7 strong ones to undo.** From an estimate of 0.48, the engine needs about 7 results at 90% to reach 0.75, and about 11 once two more weak results have landed. Option A states this number, so the student sees the real cost before choosing.
8. **Four bugs found while closing the gaps, each with a test:**
   - A course that only moved semester saved a version whose explanation said nothing.
   - An open T4 offer saved a new plan version on every result, because a stored probability drifted.
   - Option B called a goal a 0.75 fit when the student had no results on it. That figure was the cohort prior.
   - The solver dropped a course when its prerequisite taught nothing the goal lists, so Meher's data-analytics plan lost CS302.

These are observations from one prototype on a mock seed, not T010 results. Those need tech-pm's harness (sim-1), three strategies each and a report in `ops/insights/`.

## Real team data (2026-11-12)

`realdata.py` builds the prototype's inputs from what the other streams hold, and `real_run.py` runs a closed loop on it. Nothing is copied: the graph comes from `experiments/kg`, the students and `cards.yaml` from `pull_students.sh` (git-ignored `data/real/`), card topics from `engine/data/cards.sample.json`.

```bash
experiments/kg/pull.sh && python -m experiments.kg.build identity   # stream 4's graph
experiments/prototype_1_3/pull_students.sh                            # stream 2's 63 students and hidden truth
python -m experiments.prototype_1_3.real_run --n 63 --weeks 6 --seed 0
```

| Piece | From | Result |
| --- | --- | --- |
| Topics and prerequisites | stream 4 graph, CSE | 1,586 leaf topics; graph validates |
| Courses | same graph | 61 courses with credits (half credits too), semester, type, hours from `ltpc` |
| Resources | notes and past-question tags | 1,236: one reading, one exercise and one quiz item per tagged topic |
| Goals | journeys from `cards.yaml`, topics from the engine card map | `GOAL_SDE` 74 topics, `GOAL_AI` 44. Product, designer, higher studies, finance and civil services: none |
| Students | stream 2 profiles | 63 of 63 pass the verifier, but only 21 have anything planned (see below) |

**What is a plan, and what is empty.** 21 students (12 SDE, 9 AI) get courses and a week of work. The other 42 get a plan that is valid and empty: their goals have no topic map, so nothing is planned and the coverage statement says so. "63 of 63 verified" therefore means 21 real plans and 42 empty ones.

**Closed loop** (21 students, 6 weeks, 3 seeds). A wiring check, not a T010 result. Answers follow sim-1's rule (guess floor 0.2, one right or wrong answer per item, learning closes 10% of the gap), with a truth per topic.

| Seed | Belief error | No-update baseline | Proven | Proven with true mastery under 0.6 | Under 0.8 (harness bar) |
| --- | --- | --- | --- | --- | --- |
| 0 | 0.155 | 0.200 | 199 | 16 | 75 |
| 1 | 0.148 | 0.191 | 212 | 21 | 80 |
| 2 | 0.142 | 0.195 | 221 | 14 | 68 |

Evidence moves belief toward the truth every time. **Proof is the weak part:** about 8% of "proven" topics are well below the goal's 0.70, and about 35% are below the harness bar of 0.8. That is a first number for A1's false-Proven rate. No plan failed verification. The first version of this run used a smooth score (truth plus noise) and showed zero false-proven; that was an artefact of the easy answer rule.

What the integration found:
- **Half credits broke the solver** (10 of 63 students failed). Fixed in `macro.py`; a test covers it.
- **The elective cap never bound.** The solver caps only `Open_Elective`; the catalogue's electives are `DE`. One student got a department elective with no slots. `DE` now maps to `Open_Elective`; a test checks every real plan.
- **Most planned students are not CSE.** 14 of 21 are mechanical, chemical, EE, EP or economics students, planned against a CSE-only catalogue. A branch-aware catalogue is stream 3's and 4's.
- **`prereqs()` was 10 times too slow on 1,586 topics** (a full topological sort per call). It now sorts by one stored order, with the same output.
- **T2 fires on about 40% of events** (about 850 of 2,100 per run). Hidden mastery is low for most cards, so some of this is right, but the T2 threshold has not been checked against this data.
- **Card ids differ between the harness and the engine sample** (`framing_problem` and `framing_a_problem`; `picking_segment` and `picking_a_segment`). 17 of the harness's 37 cards have no engine card at all, and only 57 of 288 profile claims reach a graph topic.

Choices of mine, not in the data (constants at the top of `realdata.py`): goal level 0.70; a support card counts half; a course needs another when 3 or more of its topics need the other's; a completed course with no grade is a bare pass (0.5); claim levels beginner, intermediate and advanced are 0.25, 0.55 and 0.85; resource minutes; item difficulty (0.3 to 0.7, from the id); and the hidden truth of a topic outside any card is the student's general ability.

Profile fields not used yet: the `diagnostic` scores (the only strong skill evidence a profile holds), `not_same_semester`, the `eligibility` rules, the fallback goal and the preferences. CGPA that is not disclosed becomes 0.0, and the last semester is fixed at 8.

## Not in it yet

From the notes, not built:
- **No gate on ordinary topics.** A week plans ahead in order; only flagged topics gate (see T3). A general gate is the leads' call.
- **Milestones** (projects, mock interviews) are loaded but never planned. The coverage statement lists them as not scheduled.
- **Strengths are not mapped to electives** for a goal outside the curriculum. Such a goal gets the courses listed on it and the boundary statement, nothing more.
- **Conformal widths are the notes' constants.** `calibrate()` exists but the pipeline never calls it, because there is no seed cohort yet.
- **Rapid guesses are down-weighted but not logged** as a warning.
- **SIMILAR_SUBSTITUTE edges are loaded but unused.** A rejected course is replaced by whatever the solver picks next.
- **The check reuses one quiz item.** The mock seed has one quiz per topic, so a three-item check is the same item three times. Real checks need an item bank.

Other gaps:
- Real catalogue data. `kg/` has no goals, CGPA cut-offs, mutex pairs, substitutes or resource durations, and no `outside_catalogue` declarations. `micro_layer_from_kg()` loads only the topic layer (1,586 CSE leaves, no cycles).
- The constants (τ, weights, HMM likelihoods, P_T, forgetting) are the notes' values, unfitted. Fitting them on sim-1 is A1.
- Postgres (D005), an HTTP API and the D010 signatures.
- If a week is too short for every check, a topic can wait on a check that is only scheduled next week.

Steps skipped:
- The engineering skill's frontier check (newer knowledge-tracing and adaptive-testing work) wasn't run.
- RA4KT and TSPP follow the notes; nobody has checked them against the paper.
- No live LLM run. The narration call has no timeout of its own, and the text check catches invented course codes and topic ids but not wrong numbers.
- The template sentences are plain working copy. Anything that ships to a student or a judge needs a `/humanizer` pass.
