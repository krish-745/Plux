# Prototype 1: the adaptation pipeline (stream 5)

A working build of the pipeline in `docs/reading/adaptation.md` and `docs/reading/adaptation_implementation.md`, with the six changes agreed on 2026-11-12 (listed in the second file). It is an experiment: it supplies candidates and baselines for T010 (A1, A4, A6, R1) and is not the product engine. `engine/` and the D010 contracts stay as they are until T010 picks winners.

```bash
.venv/bin/python -m pytest -q experiments/prototype_1/tests   # 67 tests, about 1.7 s
.venv/bin/python -m experiments.prototype_1.demo               # strong vs weak quiz, then T5, T6, T7
.venv/bin/python -m experiments.prototype_1.demo --method baseline
.venv/bin/python -m experiments.prototype_1.bench              # timings
RUN_LIVE_LLM=1 LLM_MODEL=... .venv/bin/python -m experiments.prototype_1.demo   # narration by the LLM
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
| `micro.py` | 8 | RA4KT (spec A) + TSPP, the plain baseline, bundles, bridges, the week |
| `macro.py` | 9 | CP-SAT over remaining semesters; every rule is a named group; MUS by deletion filter; closest valid plan |
| `verify.py` | 10 | Independent plan check; an import test keeps OR-Tools and the solvers out |
| `orchestrator.py` | 10 | `Buddy.process_event`, `reject_course`, `request_placement`, `change_goal`, `admin_*` |
| `narrate.py` | 10 | Template by default; an LLM through `app/llm` only when passed in; invented codes fall back to the template |

The personas are Riya, Kabir and Meher from `docs/product/students.md`. Riya stands in for the notes' "S1024". Their goals are mapped to the nearest mock goal; the mock has no founder or designer goal.

## Choices beyond the notes

- **Spec A defaults:** β_link = 2.0, full gradient (all three loss terms), and selection keeps the smallest prefix ranked by w_t·Δr that lifts f_KT to 0.80.
- **RA4KT's "current level" of a topic is its lcb₂₅**, so a prior from a passed course isn't treated as mastered.
- **A passed course sets `module_completed`** on the topics it teaches (Stage 1 of the notes). Those topics get a 15-minute check (bridge) instead of a full lesson until proven.
- **No new plan version when nothing changed.** An event that changes state but not the plan returns `changed: False`.
- **A plan that fails verification is never saved.** The orchestrator raises `PlanInvalid`.
- **Prerequisites of a requested course are considered**, and a request that is impossible on its own names why (for example `CS302: CGPA_BELOW_MIN`).

## Findings so far (for T010)

1. **RA4KT matches the baseline in the usual case.** After two failed Recursion quizzes, P(L) is about 0.19. Even with every prerequisite flipped to 1.0, f_KT reaches only 0.31, so RA4KT keeps every weak prerequisite, exactly like the baseline. It picks fewer only when the target is already close (P(L) ≈ 0.75; `test_ra4kt_picks_fewer_than_baseline_when_target_is_close`). This rests on one scenario and on β_link = 2.0, a default chosen here because the spec gave none. A4 should sweep β_link and the 0.80 bar before deciding RA4KT is worth its complexity.
2. **One weak quiz after good practice changes nothing, and opens the routine gate.** Two 88% exercises, then a 35% mid-semester quiz: P(L) only drops from 0.99 to 0.87, so T2 (P(L) < 0.60) doesn't fire and the plan is unchanged. Worse, the state is now N = 3 and P(L) ≥ 0.85, so `routine_unlocked` turns on with a failed quiz as the latest evidence (`test_finding_gate_opens_after_a_failed_quiz`). Only the lcb₂₅ part of the gate still holds. The cause is the tempering (κ) and the 15% learning step. On a cold start the same quiz does fire T2. A1 and A6 should decide whether the latest result must be a pass, as D010's failing-leaf rule says.
3. **The timing claims are off by 15 to 800 times.** They are still fast enough for the next turn:

   | Measured (this laptop, p50) | Notes claimed | Actual |
   | --- | --- | --- |
   | `beta_ppf` | ~8 µs | 112 µs |
   | `update_skill`, one event | — | 104 µs |
   | Replay 400 events from SQLite | < 50 µs | 41 ms |
   | Admin edit and replay, 400 events | < 1 ms | 42 ms |
   | `process_event` end to end | < 15 ms | 0.9 ms |
   | CP-SAT macro re-solve | — | 1.2 ms |

4. **Two admin bugs, found in review and fixed with tests:** an admin score edit used a different struggle rule from a live event (`test_admin_edit_matches_submitting_the_edited_score`), and reset kept admin-added courses and changed rules (`test_reset_undoes_catalogue_and_rule_edits`; reset is now `Buddy.reset_all`).
5. **The verifier caught a real bug.** RA4KT skipped a weak prerequisite that the goal path then scheduled later in the same week, so a topic was taught before its prerequisite. `micro.prereqs_first` fixes the order, and a regression test covers it.

These are observations from one prototype on a mock seed, not T010 results. Those need tech-pm's harness (sim-1), three strategies each and a report in `ops/insights/`.

## Not in it yet

From the notes, not built:
- **T3 doesn't hold back dependents.** A completed-but-unproven topic gets a bridge check, but its dependents can still be scheduled the same week.
- **T4's two options** (close the gap, or pivot) are computed and stored in the plan, but they don't reach the PlanDelta or the narration, and no orchestrator test covers them.
- **Milestones** (projects, mock interviews) are loaded but never planned.
- **No coverage-boundary statement** for a goal with little catalogue behind it (GOAL_UPSC).
- **Conformal widths are the notes' constants.** `calibrate()` exists but the pipeline never calls it, because there is no seed cohort yet.
- **Rapid guesses are down-weighted but not logged** as a warning.
- **SIMILAR_SUBSTITUTE edges are loaded but unused.** A rejected course is replaced by whatever the solver picks next.

Other gaps:
- Real catalogue data. `kg/` has no goals, CGPA cut-offs, mutex pairs, substitutes or resource durations. `micro_layer_from_kg()` loads only the topic layer (1,586 CSE leaves, no cycles).
- The constants (τ, weights, HMM likelihoods, P_T, forgetting) are the notes' values, unfitted. Fitting them on sim-1 is A1.
- Postgres (D005), an HTTP API and the D010 signatures.

Steps skipped:
- The engineering skill's frontier check (newer knowledge-tracing and adaptive-testing work) wasn't run.
- RA4KT and TSPP follow the notes; nobody has checked them against the paper.
- No live LLM run. The narration call has no timeout of its own, and the text check catches invented course codes and topic ids but not wrong numbers.
