# E3: guess-aware scoring, done fairly

## Question
Does a guess-aware Elo (P = g + (1-g)*sig(theta-b), g = 1/options for MCQ, 0 otherwise) beat plain Elo inside the D017 pipeline, with and without fast-K, without blowing the +4 checks budget?

## Formats: what is recorded
- Graph (experiments/kg/base, 1d32a5d) records `format` on every question node: 6,601 questions. mcq 3,000 (45.4%), msq 66 (1.0%), numeric 1,436, short 1,402, long 287, proof 260, code 150.
- Option counts are NOT in the graph (only in answers.json outside it). So g = 1/options cannot be read per item; g = 0.25 (4 options) as in t020_plus.
- Harness item bank (evals/sim/items.py): Item has id, card, difficulty, trap. No format. All 12 items per card are synthetic and implicitly closed (sim-1 gives all a 0.2 floor).

## Arms (each = fixed diag, bar + Elo >= 0.85, fixed review, wheel_spin)
elo (D017), guess, fastk (t020_plus formula), fastk_guess. Reference: as-built (engine diag, prd_bar, no review, engine_2of3) for the budget only.

## Setup
Graph 1d32a5d; harness 2.2-harness af107e4; branch 8f5b5c0. 63 students x 15 one-leaf cards x seeds 1,2,3 (full, no cuts). Parameters in the docstring of experiments/t020/e3_guess.py, fixed before the run. Simulators: sim1; sim1 with T020_GUESS=0 (arm still assumes 0.25, so it is wrong about the floor); sim1b (guess 0.15); mixed (odd-index items have no floor; arm told which are MCQ; a Proven call is attributed to the format of the answer that triggered it). Budget = as-built checks_to_proven + 4 in the same sim.

## Results (pooled over 3 seeds; FP = false-Proven %, truth < 0.70 at the Proven call)
See summary.txt for every column. Key rows:

| sim | arm | FP all | FP MCQ | FP non-MCQ | proven % | checks | budget |
|---|---|---|---|---|---|---|---|
| sim1 | elo | 6.7 | 6.7 | - | 47.1 | 6.67 | 7.29 ok |
| sim1 | guess | 0.0 | 0.0 | - | 19.8 | 9.40 | OVER |
| sim1 | fastk | 2.2 | 2.2 | - | 37.9 | 7.32 | OVER by 0.03 |
| sim1 | fastk_guess | 0.0 | 0.0 | - | 12.0 | 9.95 | OVER |
| sim1_g0 | elo | 0.1 | 0.1 | - | 27.4 | 7.64 | OVER (7.47) |
| sim1_g0 | guess | 0.0 | 0.0 | - | 6.9 | 10.01 | OVER |
| sim1_g0 | fastk | 0.0 | - | - | 18.7 | 8.06 | OVER |
| sim1_g0 | fastk_guess | 0.0 | - | - | 3.1 | 9.24 | OVER |
| sim1b | elo | 11.4 | 11.4 | - | 40.8 | 2.83 | 6.52 ok |
| sim1b | guess | 8.6 | 8.6 | - | 34.4 | 3.95 | ok |
| sim1b | fastk | 10.7 | 10.7 | - | 36.8 | 3.22 | ok |
| sim1b | fastk_guess | 6.6 | 6.6 | - | 27.1 | 4.99 | ok |
| mixed | elo | 5.4 | 5.8 | 2.1 | 46.3 | 6.62 | 7.49 ok |
| mixed | guess | 0.2 | 0.0 | 0.2 | 22.3 | 9.14 | OVER |
| mixed | fastk | 1.3 | 1.6 | 0.6 | 35.4 | 7.36 | ok |
| mixed | fastk_guess | 0.0 | 0.0 | 0.0 | 14.4 | 9.34 | OVER |

Reached-goal share rises with guess-awareness (sim1 29.6 -> 50.9) because fewer cards are marked Proven and practice goes on.

## 3 worst cases (seed 1, lowest truth at a Proven call)
- sim1 elo: S052 getting_users 0.603; N02 customer_interviews 0.607; S014 metrics 0.617.
- sim1b guess: S033 picking_a_segment 0.610; S002 prototyping 0.618; S057 framing_a_problem 0.618.
- sim1b fastk_guess: S033 picking_a_segment 0.584; S010 mock_rounds 0.635; S002 mock_investor_round 0.643.
(all cells in summary.txt)

## Pick + confidence
Do NOT keep guess-aware. It does cut false-Proven on MCQ (sim1 6.7 -> 0.0; mixed MCQ 5.8 -> 0.0; fast-K 2.2 -> 0.0) and is not worse on non-MCQ, but it fails the budget in sim1, sim1_g0 and mixed (9.1 to 10.0 checks against 7.3 to 7.5), and it only reaches that safety by marking far fewer cards Proven (47% -> 20%). In sim1b it fits the budget and helps (11.4 -> 8.6; fast-K 10.7 -> 6.6), but that simulator is difficulty-blind, so the arm's model is wrong there anyway. Fast-K alone is on the budget line (7.32 vs 7.29 in sim1, 7.36 vs 7.49 in mixed). Confidence: medium. Caveats: only the MCQ share is estimated from the graph, option count is assumed 4, and in mixed the non-MCQ FP for plain Elo rests on 141 calls.

## In plain words
Counting a lucky guess as less proof makes the tutor much more careful: it almost never says Proven by mistake on multiple-choice questions. But it asks for 2 to 3 more checks per card and calls far fewer cards Proven, which breaks the +4 checks budget. It does not hurt written or numeric questions. We would not switch it on now; a milder floor or a real option count per question could be tried later.

## Decisions I took
g = 0.25 for every MCQ; mixed split is odd/even item index; Proven attributed to the triggering answer's format; one budget per simulator.

## Leads' calls
Whether a lower Proven rate with higher reached-goal is acceptable (tech lead); whether to relax the budget for guess-aware.

## Tasks for other streams
Stream 3/4: record option count per MCQ in the item bank/graph, and give harness items a `format` field.

## Not run
No half-way g (e.g. 0.125) and no per-item option counts: not recorded. Non-MCQ-only simulator: not run (guess-aware equals plain Elo there by construction, g=0, covered by test_g0_matches_plain_elo).

## Reproduce
HARNESS_PATH=$SCRATCH/harness python -m experiments.t020.e3_guess ; T020_GUESS=0 python -m experiments.t020.e3_guess --sim sim1 --tag _g0 ; python experiments/t020/e3_summary.py  (main output is res_main.json, g0 is results_g0.json). Test: python -m pytest experiments/t020/test_e3_guess.py -q (3 passed).
