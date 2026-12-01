# Evaluation checklist: what we have and what is missing

Source: `~/Downloads/PipelineEvaluationStrategy.md`, ranked by value for us. Code at `6b075bf`. Status is from reading the repo, not from rerunning anything.

Legend: DONE = exists and runs. PARTLY = exists but smaller or narrower than the report asks. MISSING = nothing yet.

## 1. Rule-breaking check on plans (fuzz plus independent verifier)

| Item | Status | Where / gap |
| --- | --- | --- |
| Independent verifier on every plan | DONE | `verify.py` (credit caps, offerings, prerequisites, programme rules, T3 holds, coverage); `Buddy` raises `PlanInvalid` if a plan fails |
| Random walk over events and commands, no plan fails | PARTLY | `tests/test_random_walk.py`: 3 students, 45 steps, a few modes and seeds. Hand-picked students, not thousands |
| Adversarial profiles (extreme caps, contradictory requests, clashing electives) | DONE | `fuzz_macro.py`: random profiles and requests, a quarter with a planted conflict. `python -m experiments.prototype_1.fuzz_macro --n 5000 --seed 0` |
| Violation rate reported as a number | DONE | `fuzz_macro.py` prints `violation_rate`; short run in `tests/test_fuzz_macro.py` |

## 2. Pretend students with a known secret

| Item | Status | Where / gap |
| --- | --- | --- |
| Hidden-truth simulation, belief error | DONE | `kt_bench.py` B4: 300 students with learning, forgetting and gaps |
| False-proven rate (the "false unlock") | DONE | `kt_bench.py`: `false_proven_lt_0.6` and `_0.8`, also T020 `a1_mastery.py` |
| Closed loop on real-data students | DONE | `kt_bench.py --cohort` (B5), `real_run.py`, `full_run.py` |
| Calibration of the lower bound (ECE) | MISSING | We report error, not whether a "90% sure" bound is right 90% of the time |
| Attempts to convergence | MISSING | Not measured |
| Truth model independent of the engine | PARTLY | The truth is `kt_bench`'s own answer rule (sim-1). Its header says to read numbers as a comparison, not a score. A second, different simulator (stream 2's) would test this |
| Guess and slip per question | DONE | `real_run.p_correct` has a guess floor, a slip ceiling and a per-item difficulty |

## 3. Fact-check the narration

| Item | Status | Where / gap |
| --- | --- | --- |
| Invented course codes, topic ids, numbers | DONE | `narrate.check()`; narration has a 10 s timeout and falls back to the template |
| Check across hundreds of plan changes | MISSING | Only run in tests and demos. No LLM key for a real run (I-502 says so) |
| Rationale faithfulness (does the text give the true trigger or MUS) | MISSING | `check()` only catches invented facts, not a wrong reason that uses real facts |
| Formatting and no outside links | MISSING | No check |
| Token and latency cost | MISSING | Not measured |

## 4. Help plan after repeated failure

| Item | Status | Where / gap |
| --- | --- | --- |
| Prerequisite order | DONE | `test_sprint3.py`: `test_tspp_repairs_a_bad_order`, `test_week_never_teaches_a_topic_before_its_prerequisite` |
| No redundant work on proven topics | DONE | `test_t1_prunes_a_proven_topic`, `test_proven_prerequisites_are_locked` |
| Forced-failure runs at scale | PARTLY | `t020/a6_struggle.py` compares repair methods. It is not an audit of the structure |
| Hop distance from the failed topic | MISSING | Not measured. Add on the graph |
| Active share of the help bundle (60% or more) | MISSING | The lesson rule exists (active until 65%) but is not measured on repair bundles |

## 5. Impossible request turns into an explanation

| Item | Status | Where / gap |
| --- | --- | --- |
| One impossible case returns the MUS and a closest valid plan | DONE | `test_sprint3.py::test_impossible_request_returns_mus_and_closest_valid_plan` |
| Many impossible cases, planted conflict named in the set | DONE | `fuzz_macro.py` `planted_found` |
| Conflict set is minimal (own solver calls, not `mus()`) | PARTLY | Done on the mock catalogue. Skipped when a case has over 400 rules (real catalogue), and the count is printed |
| Does the closest plan pass `verify_plan` | DONE | Same loop, every case |

## 6. Speed

| Item | Status | Where / gap |
| --- | --- | --- |
| p50 and p99 timing | PARTLY | `bench.py` reports, never asserts. Check what it covers: I did not confirm the CP-SAT semester solve is in it |
| Worst-case solve time on adversarial profiles | DONE | `fuzz_macro.py` prints p50, p99, max in ms |
| A limit that makes sense for us | MISSING | The report's 15 ms is its own number. Pick ours from "a student doesn't notice" |

## 7. LLM-played students

| Item | Status | Where / gap |
| --- | --- | --- |
| End to end with a model playing a student | UNKNOWN | `experiments/synth_e2e/` exists (`smoke.py`, `freetext_cases.yaml`). I did not read it, so I can't say what it covers |

## Things the report doesn't ask for but we need

| Item | Status | Where / gap |
| --- | --- | --- |
| Replay is deterministic | DONE | `test_random_walk.py::test_random_walk_is_deterministic` |
| `i502` with V7 keeps "proven until review" | MISSING | Known gap: V7 projection re-runs the gate and can un-prove a topic. Write the failing test first |
| Test counts and numbers after the 15 Nov graph | PARTLY | `kg` and `app` counts in `full_pipeline_detailed.md` are still 14 Nov figures |

## First fuzz results (15 Nov, code at `6b075bf` plus `fuzz_macro.py`)

- **Mock catalogue (8 courses):** 5,000 cases at seeds 1 and 2, 0 plans rejected by the verifier, all 961 planted conflicts named, median 1 ms, p99 9 ms, max 40 ms. The catalogue is tiny, so this is weak evidence.
- **Real catalogue (CSE):** 15 cases in 90 s, 0 rule breaks, 4 of 4 planted conflicts named. The minimality check was skipped on 4 cases (over 400 rules).
- **Found: one infeasible case took 105 s** (seed 0, case 14; student N03 profile with semester 6 to 8 left, 3 courses completed, one request, `--world real`). `solve_macro` ran 3,772 solver calls: about 755 rules, a conflict core of 125, and a deletion filter that restarts after every dropped request. Four more cases took about 0.5 to 1.2 s. The report asks for real-time replans on admin edits, so this needs a limit and a fix. A likely fix is to take the solver's own infeasibility core first and shrink only that, but that is a change to `macro.py` and I have not made it.
- The first real-catalogue run flagged a plan as "compulsory courses not planned". That was my harness: the verifier needs the programme report that names declared gaps. Fixed in `fuzz_macro.py`.
- Injected-bug check: adding an extra course to every plan was flagged in 262 of 300 cases, and a conflict set that returned every rule was flagged in 158 of 300. Clean code: 0.

## Build order

1. ~~One generator of random and impossible profiles~~ built: `fuzz_macro.py` (items 1, 5, 6). Results are in the next section.
2. Add calibration and convergence to `kt_bench.py` (item 2).
3. A narration audit set with a "true trigger named" check (item 3).
4. Hop distance and active share on repair bundles (item 4).
5. The V7 and `i502` failing test.
6. Read `synth_e2e` and decide whether it covers item 7.

A pass on any of this proves the system works on simulated students we made up. It does not prove it works on real ones.
