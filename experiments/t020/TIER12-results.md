# T020 tier 1+2 results (e3 to e8, e12)

Pure simulation: no LLM, no key, no network. Graph 1d32a5d, harness af107e4, code at 8f5b5c0. Raw data is in `out/` (e3, e4, e6, e8, e12) and `wip/` (e5, e7).

## In plain words
The bank of questions, not the rules, limits how much we can prove. The V7 gate and the forgetting half-life are the numbers that matter most. Reviews catch little forgetting for a few minutes a week.

## Results
| Exp | Finding |
| --- | --- |
| e3 | Guess-aware scoring: do not use (over the checks budget). |
| e4 | Today's T2 struggle rule gives 18 false alarms per 100 answers; count wheel-spin per course, not per topic. |
| e6 | Re-plan once per session: same plans, 48x fewer rebuilds. |
| e8 | Explanation checker has gaps; patch for stream 6 at `out/e8/stream6-app-llm-timeout.patch`. |
| e12 | 56-60% of goal topics have no question. The bar + Elo rule (arms b, c) is strict: about 22 to 83 topics proven where V7 (arm a) proves about 140 to 207, with 0 to 5 false "proven" at 0.8 versus 19 to 33 for V7. Arm b/c miss most topics the student knows. Padding questions (pad 3) helps arm c most. Closed loop is seed 0 only, by design. |
| e5 | Reviews, 14 weeks, S028 and N01 x 3 seeds (6 runs per arm; the other 3 default students were not run). Arm A (D017 ladder, CARD-11): 34 reviews per run, 10.9 min per week, at most 7.7% of a week, pushes out 11.7 min of learning per week; lapsed days 164 to 85. Arm B (one fail = Practising): 28 reviews, 8.9 min per week, lapsed days 61. Reviews catch only 3 of 21 (A) and 2 of 14 (B) faded topics, so the review question is too easy to pass. |
| e7 | 171 runs, 3 students x 3 seeds x 4 weeks. Most sensitive: V7 half-life (impact 0.46 to 0.61), GATE_P x1.5 (proves nothing, 0.42), truth-forgetting mismatch (0.32 to 0.42). Small: V7 floor, MINUTES_PER_MARK, ACADEMIC_SHARE. No effect: T2_STREAK, T2_P. Table: `wip/e7/table.md`. |
| e7 side | CHECK_READY 0.3 / 0.6 / 0.9: at 0.9 almost nothing is proven (about 4%); 0.6 gives the most proven for bar + Elo. `wip/e7/check_ready.json`. |

## Limits
- e7 ran 4 weeks, not 6 (a 6-week run takes about 250 s alone).
- e5 covers 2 of 5 students; e5 prototype edits are a patch, not applied (`wip/e5/prototype-changes.patch`).
- e12 closed loop is one seed.
- T2_Y was not swept: the simulator answers 0 or 100.
- Not run: LLM arms, A4 c/e, R1 e, P-A greedy plan, P-C bandit, A3 d, A6 e, A1 weight ablation.
