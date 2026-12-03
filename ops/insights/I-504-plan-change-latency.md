# I-504: How long a plan change takes, micro and macro

For tech-2 (stream 5); feeds stream 6 (Professor, latency numbers) and stream 2 (PS section 7 latency line). Question: do we have plan-change latency, split into micro (the week) and macro (the semester)? Code: `experiments/t020/timing.py`. Data: `experiments/t020/out/timing_summary.json` and `timing_rows.json`. Pure simulation, no LLM.

## In plain words
A small change (the week) takes about a third of a second. A big change (the semester) takes about half a second, and a goal switch takes about 1.4 seconds. Building the week is the slow step. The "under 15 ms" claim in `docs/reading/adaptation.md` is a design target; the prototype does not meet it.

## Setup
`prototype_1` with preset `i502`, students S028, S026, S013, 14 weeks, seed 0, skip 0.1, forget-h 30, belief engine V7_floor_decay, template narration. After the loop, each student gets one rejected DE course (T5) and one goal switch (T6), as in `full_run`. One machine, wall-clock `perf_counter`, 1,151 re-plans in 341 s. Each public `Buddy` call is timed; parts inside it (semester solve, week build, remediation, verifier, narration, evidence update, save) are summed per call.

- micro: `process_events`. The semester plan is kept; the week, holds, offers and remediation change.
- macro: `initial_plan`, `reject_course`, `change_goal`. The semester is re-solved.

## Results (ms)
| Kind | Trigger | n | Plan changed | p50 | p95 | max |
| --- | --- | --- | --- | --- | --- | --- |
| macro | INIT | 3 | 3 | 291 | 300 | 300 |
| macro | T5 student override | 3 | 3 | 548 | 638 | 638 |
| macro | T6 goal switch | 3 | 3 | 1393 | 1523 | 1523 |
| micro | no trigger | 911 | 529 | 245 | 413 | 599 |
| micro | T1 fast-forward skip | 15 | 14 | 386 | 464 | 487 |
| micro | T2 micro struggle | 39 | 31 | 362 | 460 | 573 |
| micro | T4 interest divergence | 177 | 107 | 394 | 501 | 617 |
| all micro | | 1,142 | | 343 | 436 | 617 |
| all macro | | 9 | | 548 | 1,523 | 1,523 |

Mean time per part (ms): week build 133 to 203 on micro (150 to 200 on macro); semester solve 15 to 24 on micro, 17 (INIT), 41 (T5), 288 (T6); verifier 15 to 29; evidence update 16 to 39; remediation, save and narration under 1.

## What it says
1. Week building is over half of every micro re-plan, so it is the place to cut if latency matters.
2. T6 is the slowest case because it re-solves the semester (about 288 ms) and rebuilds the week (about 200 ms).
3. Micro is 250 to 400 ms, not the "under 15 ms" in `docs/reading/adaptation.md`. It agrees with I-503 A29 (a practice submit with a re-plan, 0.4 s). Drop the 15 ms claim or label it a target.
4. The semester solve runs on the micro path too (15 to 24 ms a call), though the semester is meant to be kept. Not yet traced.
5. These are not the same as T020 R1's 4.6 ms: that times the `app/planner` first plan only, with no week.

## Limits
- 3 students, 1 seed, 1 machine. Only 9 macro re-plans, so the macro p95 is thin.
- Part times are inclusive and may overlap; they do not add up to the total.
- No LLM narration. I-503 A30 puts a model-written reply at 1.5 to 3.8 s, and A32 notes the total wait is not capped.
- The `i502` preset batches re-plans per block; under the `baseline` preset (one re-plan per answer) there would be more, and cheaper-per-event, calls. Not run.

## Next
- Trace why `solve_macro` runs on the micro path (stream 5, tech-2).
- Re-run with more students and the `baseline` preset if the latency line matters for the report (tech-pm decides).
- Cache the week build between re-plans if a faster micro path is wanted.
