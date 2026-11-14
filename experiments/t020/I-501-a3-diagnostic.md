---
id: I-501
type: insight
owner: tech-2
stream: 5
feeds: [2, 4, 6]
links: [T020, T010, D009]
updated: 2026-11-14
status: provisional (sim-1 only; gates unreported; usable definition awaits the tech lead)
---
# I-501: A3 diagnostic, round 1. No arm beats a constant guess, so the measure needs fixing before a pick

**Question.** Which diagnostic gives a usable picture of a student in 12 questions or fewer (master plan §7.2, M-07)?

**Strategies.**
- A3-a `fixed10` (baseline): the same 10 non-trap items, easiest first, with the engine's Elo update.
- A3-b `elo`: the engine's `diagnose("gaps")` as built.
- A3-c `irt`: grid posterior, picks the item with the most Fisher information, stops when the posterior SD drops below 0.6.
- A3-e `elo_sd`: A3-b's item choice with A3-c's posterior and stop rule.
- A3-d (graph-aware) was not run, because it needs sim-2.

**Setup.**
- Harness `sim-1@47df556`, engine `52beb12`. Runner `experiments/t020/a3_diagnose.py`.
- 66 students × 15 engine one-leaf cards, 3 seeds.
- One simulated student per (student, card, seed), shared across arms.
- Hints count half for every arm.
- Every arm runs to 12 questions and logs its belief after each one, so each stop rule is a point on one curve.
- All parameters were fixed before the first run and are listed in the results file.
- Reproduction check: the runner's `--repro` gives the harness's M-07 exactly (median 4 questions, 37% usable).
- No LLM was used, and the full run takes 12 s on CPU.

**Results** (usable = |belief − truth| ≤ 0.15; truth = mastery before the diagnostic; per seed 1/2/3)

| Arm | Usable | Usable vs truth at stop | Median questions | RMSE |
| --- | --- | --- | --- | --- |
| fixed10 | 0.43 / 0.41 / 0.40 | 0.90 / 0.87 / 0.89 | 10 | 0.204 / 0.205 / 0.207 |
| elo (built) | 0.39 / 0.41 / 0.38 | 0.68 / 0.67 / 0.65 | 4 | 0.214 / 0.213 / 0.217 |
| irt | 0.55 / 0.55 / 0.56 | 0.70 / 0.69 / 0.67 | 12 | 0.196 / 0.191 / 0.190 |
| elo_sd | 0.56 / 0.55 / 0.55 | 0.67 / 0.67 / 0.67 | 12 | 0.188 / 0.193 / 0.189 |
| *reference: constant 0.3, no questions* | *0.70* | | *0* | *about 0.15* |

- **Usable share by questions asked (seed 1).** irt goes 0.51, 0.54, 0.61, 0.62, 0.64, **0.65 at 6 questions**, then falls to 0.55 at 12. elo_sd has the same shape. elo peaks at 0.46.
- **Posterior SD stop.** The SD never falls below 0.6 within 12 questions, so that rule always runs to the limit. With a stop at SD 0.8 instead, both posterior arms stop at a median of 6 questions with 0.64 to 0.65 usable.
- **Rerun check.** Re-running gives identical output (`rerun_same` = 1.0).

**Scorecard** (`python -m evals.scorecard`, config *proposed*):
```
A3 (sim-1@47df556): leads' call: the winner depends on the weights -> elo_sd [provisional: gates unreported]
  irt      +0.259   elo_sd +0.259   fixed10 +0.000   elo -0.015
  flip: diagnosis_usable -10 -> elo ; diagnosis_questions +10 -> elo ; belief_rmse -10 -> elo
```

**What this shows. Three problems sit in the measure itself, not in the arms.**
1. **A constant beats every arm.** On these 15 cards the cohort's mastery is bunched low (quartiles 0.16 / 0.24 / 0.32, mean 0.25). Guessing 0.3 for everyone is "usable" 70% of the time, and every arm's RMSE (about 0.19 to 0.21) is worse than a constant guess (about 0.15). The 0.15 band rewards agreeing with the cohort's average, not diagnosing the student. M-07's "16% for a no-question baseline" used 0.5, which is the wrong reference here.
2. **Every belief is about 0.15 too high,** and worst for weak students. The elo arm is usable for only 4% of students with mastery under 0.2 (357 cases); elo_sd for 43%. sim-1 gives a 20% floor for a lucky right answer on closed items, and none of our logistic models allow for it. So a lucky right answer reads as skill. A real 4- or 5-option MCQ has the same floor, so this is likely a real flaw in the engine, not just a quirk of the simulator. This report does not test that.
3. **The student moves during the test.** In sim-1, 10 questions raise a card's mastery from 0.25 to 0.44 on average, which is more than the usable band. That is why usable falls after 6 questions, and why fixed10 looks best when the truth is taken at stop. Which truth M-07 scores against changes the ranking.

**3 worst cases** (seed 1).
- `elo` on S053 `picking_a_segment`: truth 0.00, belief 0.56 after 4 questions.
- `elo_sd` on the same pair: belief 0.77 after 12. The student's mastery had already risen to 0.39 by then.
- `elo_sd` on S009 `code_review`: truth 0.17, belief 0.84 after 12.

All three are weak students read as average or better, which is problem 2.

**Recommendation** (low confidence, sim-1 only, no winner named).
- **Don't pick an A3 arm on this measure yet.** The direction is clear enough: a posterior with a looser stop (about 6 questions) beats the engine's built rule, at 0.64 against 0.39 usable.
- **Before round 2, three changes:**
  - a. Score against a cohort-mean prior, not 0.5, and report RMSE and rank correlation beside the usable share.
  - b. Add an arm that knows about guessing on closed items: a 3PL lower asymptote set by item format (1 / number of options), not taken from the simulator.
  - c. Decide whether "truth" is mastery before or after the diagnostic. This is tech-pm's and the tech lead's call. tech-2 proposes "before", with drift reported.
- **For tech-pm before sim-1 freezes on 17 Nov:** learning during a diagnostic is large, about +0.19 over 10 questions. Is that intended for check items, which give no feedback?

**What changes in D009.** Nothing yet. If (b) wins, `engine/diagnose.py` gains a guessing floor per item format, and the gaps stop rule becomes a posterior-SD rule.

Results: `experiments/t020/out/a3_results.json`, `a3_detail.json`.
