# E6: re-plan cadence

## Question
Does the prototype need to recompose the week plan after every answer, or can it do so less often and still hand the student the same plan?

## Arms
- a: per event (today). `Buddy.process_event` recomposes every time.
- b: per trigger. Recompose only when a trigger other than NO_TRIGGER fires.
- c: per session. Hold events, recompose once at the end of the session (`Buddy.flush_session`).

Flag: `Buddy(..., replan="event"|"trigger"|"session")`, default `"event"` (unchanged). T2 remediation paths are still worked out at the event (they read the state then) and carried to the next compose.
"Session" = the week's batch of answers: the simulator answers a whole week at once (events 0.01 day apart), so there is no finer "study day" in it. `run_student` calls `flush_session` at the end of each week's batch only in session mode.

## Setup
- Commits: graph 1d32a5d, harness af107e4, branch base 8f5b5c0 (plus the uncommitted E6 changes).
- Students S028,S026,S013,N01,S004; 8 weeks; seeds 0,1,2; engine V7_floor_decay, skip 0.1, forget half-life 60 d (full_run defaults). All 45 runs done, no scope cut. 4 parallel processes, machine shared, so absolute wall times are inflated; ratios are the point.
- Fixed before running: goal bar 0.70; "same-state check" = at each week start (weeks 2-8) recompose what (a) would hold from the arm's own current state (state projected to the time of the last event, as (a) would have) and compare week blocks; also a raw diff against arm (a)'s week plan for the same student and seed.
- Sanity: arm (a) reproduces the coordinator's baseline (S028 seed 0: 515 events, MAE 0.129, 0 proven). Same-state check on (a) itself: 105/105 identical, so the check is sound.

## Results (15 runs per arm, totals over runs)
| arm | wall s / student-week | compose calls / run | plan versions / run | week plan = (a) at boundary, same state | week plan = (a) raw | proven | false-Proven <0.70 | false-Proven <0.80 | goal targets true >=0.70 | mean MAE |
|---|---|---|---|---|---|---|---|---|---|---|
| a event | 54.4 | 383 | 149 | 105/105 | 105/105 | 33 | 0 | 18 | 160/12180 | 0.087 |
| b trigger | 23.0 | 138 | 100 | 82/105 | 53/105 | 30 | 0 | 19 | 162/12180 | 0.088 |
| c session | 7.3 | 8 | 8 | 105/105 | 105/105 | 33 | 0 | 18 | 160/12180 | 0.087 |

Per student and seed rows: `analysis.md`. Raw data: `runs.json`.

## 3 worst cases (all arm b)
1. N01 seed 2, week 6: held plan has 5 topics that (a) would not have, misses 3 that it would (of 14).
2. S004 seed 1, week 7: 5 topics extra, 2 missing (of 16). Run ended with 1 proven vs 3 under (a).
3. S028 seed 0, week 7: 2 in, 2 out, 1 block resized (of 22). Goal targets true: 7 vs 5; MAE 0.155 vs 0.129.

## Scorecard
Not run: this is a systems-cost experiment on the prototype's own run, not an arm in the scorecard's results format.

## Pick + confidence
Arm c (per session). It matches (a) at every one of 105 session boundaries, and the whole runs end identical (same proven, false-Proven, goal targets, MAE in all 15 pairs). It does 8 composes per student instead of about 383 (about 48x fewer) and about 7.5x less wall time per student-week (the rest is the per-event belief update and trigger check). Arm b is not exact: 23 of 105 boundaries differ, because a NO_TRIGGER answer still changes the next week and b skips the compose. b's outcomes drift in both directions (proven 30 vs 33, false<0.80 19 vs 18, no effect larger than seed noise), and it is only 2.4x faster. Confidence: high for the prototype; the only caveat is that c's equivalence depends on nothing reading the saved plan inside a session.

## In plain words
Re-planning after every single answer is wasted work. If the plan is rebuilt once when the study session ends, the student gets exactly the same week plan, and the app does about 48 times fewer rebuilds. Rebuilding only on triggers saves less and sometimes hands the student a slightly stale week.

## Decisions I took
- Defined a session as the simulator's weekly batch; no finer day boundary exists in it.
- Lazy modes apply T2 remediation at the event, carry it, and prune it against the state at compose time (same as (a)'s per-event prune, which is state-only).
- Compared at week starts 2-8 (week 1 is the initial plan, identical by construction).
- The `triggers` tally in runs.json for arm c double counts triggers (once at the event, once at flush); do not use it. Events, versions, scores are unaffected.

## Leads' calls
- Whether the product should show the student a fresh plan mid-session. If yes, arm a's behaviour is needed on screen, but it can still be computed on demand rather than saved each event.
- Whether the live app has real sessions (app open/close) to hang `flush_session` on; commands (`choose_option`, reject, goal change) mid-session read the saved plan, so they should call `flush_session` first.

## Tasks for other streams
- Backend: add a session-end hook that calls the flush; flush before any command.
- Evals: T020 loops that call process_event per answer can use replan="session" and cut run time about 7x (not checked on them).

## Not run
- Scorecard (see above). Mid-session commands with held events (not exercised; documented above).

## Files
experiments/prototype_1/orchestrator.py (flag, `_flush`, `flush_session`), experiments/prototype_1/real_run.py (observer hook, session flush), experiments/t020/e6_cadence.py, experiments/t020/e6_analyse.py, experiments/prototype_1/tests/test_replan_cadence.py, experiments/t020/out/e6/{runs.json,analysis.md,run.log,REPORT.md}.
Test: `.venv python -m pytest experiments/prototype_1/tests/test_replan_cadence.py -q` -> 2 passed in 55s.
