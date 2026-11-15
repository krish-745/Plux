---
id: I-501
type: insight
owner: tech-2
stream: 5
feeds: [2, 4, 6]
links: [T020, T010, D009]
updated: 2026-11-14
status: provisional (sim-1 only; gates unreported; the "usable" definition has neither tech-2's nor the tech lead's yes)
---
# I-501: A3 diagnostic, round 1. No winner yet, because the measure itself needs fixing first

**Question.** Which diagnostic gives a usable picture of a student in 12 questions or fewer (master plan §7.2, M-07)?

**Strategies.**
- A3-a `fixed10` (baseline): the same 10 non-trap items, easiest first, with the engine's Elo update.
- A3-b `elo`: the engine's `diagnose("gaps")` as built.
- A3-c `irt`: grid posterior with prior N(0, 1.5²) in logits, picks the item with the most Fisher information, stops when the posterior SD drops below 0.6.
- A3-e `elo_sd`: A3-b's item choice with A3-c's posterior and stop rule.
- A3-d (graph-aware) was not run, because it needs sim-2.

**Setup.**
- Harness `sim-1@47df556`, engine `52beb12`. Runner `experiments/t020/a3_diagnose.py`.
- 63 students (60 synthetic plus personas N01 to N03) × 15 engine one-leaf cards = 945 diagnostics per arm per seed. 3 seeds.
- One simulated student per (student, card, seed), shared across arms.
- Hints count half for every arm.
- Every arm runs to 12 questions and logs both its Elo and its posterior belief after each one.
- All parameters were fixed before the first run and are listed in the results file.
- Reproduction check: `--repro` gives the harness's M-07 exactly (median 4 questions, 37% usable).
- No LLM was used, and the full run takes 12 s on CPU.

**Results.** Usable = |belief − truth| ≤ 0.15, with truth = mastery before the diagnostic. Values are per seed (1 / 2 / 3).

| Arm | Usable | Usable vs truth at stop | Median questions | RMSE | Usable, no-learning side run |
| --- | --- | --- | --- | --- | --- |
| fixed10 | 0.43 / 0.41 / 0.40 | 0.90 / 0.87 / 0.89 | 10 | 0.204 / 0.205 / 0.207 | 0.56 / 0.56 / 0.56 |
| elo (built) | 0.39 / 0.41 / 0.38 | 0.68 / 0.67 / 0.65 | 4 | 0.214 / 0.213 / 0.217 | 0.43 / 0.44 / 0.42 |
| irt | 0.55 / 0.55 / 0.56 | 0.70 / 0.69 / 0.67 | 12 | 0.196 / 0.191 / 0.190 | 0.71 / 0.69 / 0.70 |
| elo_sd | 0.56 / 0.55 / 0.55 | 0.67 / 0.67 / 0.67 | 12 | 0.188 / 0.193 / 0.189 | 0.68 / 0.69 / 0.69 |
| *reference: constant 0.3, no questions (picked on this cohort, so in-sample)* | *0.70* | | *0* | *about 0.15* | *0.70* |

**Usable share by the student's starting mastery** (seed 1, with learning)

| Arm | under 0.2 (357) | 0.2 to 0.4 (466) | 0.4 and over (122) |
| --- | --- | --- | --- |
| fixed10 | 0.23 | 0.50 | 0.79 |
| elo | 0.04 | 0.54 | 0.84 |
| irt | 0.41 | 0.60 | 0.79 |
| elo_sd | 0.43 | 0.62 | 0.74 |

**Stop rules.**
- The posterior SD never reaches 0.6 within 12 questions. Rasch information is at most 0.25 per item, so 12 items give an SD of about 0.55 at best, and the preset rule always runs to the limit.
- A stop at SD 0.8 ends at a median of 6 questions with 0.64 to 0.65 usable. That bar was chosen after seeing the sweep, so it is in-sample.
- Rerun check: re-running gives identical output (`rerun_same` = 1.0).

**Scorecard**, pasted verbatim (`python -m evals.scorecard experiments/t020/out/a3_results.json`, config *proposed*):
```
A3 (sim-1@47df556): leads' call: the winner depends on the weights -> elo_sd [provisional: gates unreported]  [config proposed]
  irt                      +0.259  not measured false_proven, checks_to_proven, calibration_ece, reviews_per_card, generated_items_wrong
  elo_sd                   +0.259  not measured false_proven, checks_to_proven, calibration_ece, reviews_per_card, generated_items_wrong
  fixed10                  +0.000  not measured false_proven, checks_to_proven, calibration_ece, reviews_per_card, generated_items_wrong
  elo                      -0.015  not measured false_proven, checks_to_proven, calibration_ece, reviews_per_card, generated_items_wrong
  flip: diagnosis_usable -10 -> elo
  flip: diagnosis_questions +10 -> elo
  flip: belief_rmse -10 -> elo
```

**What this shows: three problems in the measure and the models.**
1. **A constant matches every arm.**
   - On these 15 cards the cohort's mastery is bunched low (quartiles 0.16 / 0.24 / 0.32).
   - Guessing 0.3 for everyone is "usable" 70% of the time. The best arm only reaches that level with learning switched off, and its RMSE (0.15) ties the constant's.
   - So the 0.15 band rewards agreeing with the cohort's average. M-07's "16% for a no-question baseline" used 0.5, which is the wrong reference for this cohort.
2. **The student moves during the test, and this is the bigger cause.**
   - In sim-1, 10 check questions raise a card's mastery from 0.25 to 0.44 on average, which is more than the usable band.
   - With learning switched off (`--no-learning`), the two truths coincide and usable rises by 0.13 to 0.15 for the long arms. Only 0.04 of that is for elo, which asks just 4 questions.
   - The ranking depends on which truth M-07 scores against: against the truth at stop, fixed10 leads.
3. **The models still read students too high, and weak students worst.**
   - Even with no learning, the posterior belief averages +0.085 above the truth and Elo +0.13 to +0.17.
   - elo is usable for only 4% to 7% of students under 0.2.
   - This fits a missing guessing floor. sim-1 gives about 20% right answers by luck on closed items, so a logistic model can't read a student lower than about 1.4 logits below an item's difficulty.
   - This run doesn't isolate the cause. The simulator's steeper slope may also contribute.
4. **Item choice and stop rule matter less than the belief model.**
   - irt and elo_sd stay within 0.03 of each other at every length, and both are at 0.51 usable after one question.
   - elo_sd is a little worse than elo above 0.4 (0.74 against 0.84).

**3 worst cases** (seed 1, with learning). All are weak students read as average or better, as in problem 3.
- `elo` on S053 `picking_a_segment`: truth 0.00, belief 0.56 after 4 questions.
- `elo_sd` on the same pair: belief 0.77 after 12. The student's mastery was 0.39 by then.
- `elo_sd` on S009 `code_review`: truth 0.17, belief 0.84 after 12.

**Recommendation** (low confidence, sim-1 only, no winner named).
- **Don't pick an A3 arm on this measure.** The one robust signal is that a grid posterior reads weak students far better than the engine's 4-step Elo (0.41 against 0.04 under 0.2).
- **Before round 2:**
  - a. Replace or extend M-07: report RMSE and rank correlation, and compare against a cohort-mean prior rather than 0.5. tech-pm owns M-07.
  - b. Test, then add, a guessing floor. First a side run on a sim with `GUESS = 0` to confirm the cause. If it holds, an arm with a 3PL lower asymptote set by item format (1 / number of options, never by the simulator).
  - c. Decide which truth M-07 scores: before or after the diagnostic. This is tech-pm's and the tech lead's call. tech-2 proposes "before", with drift reported.
  - d. Set the posterior-SD stop bar from information bounds, not from this cohort: 0.6 is out of reach in 12 Rasch items.
- **For tech-pm before sim-1 freezes on 17 Nov:** a check question with no feedback currently teaches as much as practice does (about +0.19 over 10). Is that intended?

**What changes in D009.** Nothing yet.

**Carried to A1.** Score false-Proven against mastery at the moment of the Proven call, since students learn as they answer. Count Proven events per arm before quoting a rate, because these cards start low.

Results: `experiments/t020/out/a3_results.json`, `a3_detail.json`, `out/no_learning/` (on `wbs/5.1-research`).
