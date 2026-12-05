# Why Funda's spaced reviews run on FSRS-7

Decided 6 Dec 2026: spaced reviews in the core loop use FSRS-7 (the official version), fed every answer, same-day ones included, starting from the standard FSRS-7 weights. A nightly auto-tuner refits the weights on Funda's own review logs and adopts them only when three checks pass. The tuning runs once a night as a batch, started by the server itself after 03:00 India time. FSRS-6 has been removed from the core loop.

Every test behind the decision is below with its numbers. The full study, with code and generated tables, is in [`experiments/fsrs_real_data/`](../fsrs_real_data/README.md).

## 1. The question

Funda brings back a skill a student has proven, just before they are likely to forget it. That needs a memory model: given a student's history on a skill, how likely are they to get it right today? We compared:

1. Our review ladder: fixed review steps (`engine/review.py`).
2. FSRS-6: the 21-weight model the core loop used until now.
3. FSRS-7: the 34-weight successor, released in fsrs-rs v7.0.0 (Nov 2026). It keeps two memory traces (short- and long-term) and counts time in fractional days, so answers on the same day carry information.

Each model was tested with its standard weights and with weights tuned on the data. We also tested each with and without same-day answers. Two baselines sit alongside: a flat guess, which predicts the average pass rate for everyone, and a model that knows only each question's difficulty.

## 2. The data: DBE-KT22

| | |
|---|---|
| Source | DBE-KT22 (arXiv 2208.12651): an undergraduate relational-databases course at an Australian university, 2019 to 2022 |
| Why this dataset | The closest public match to our students. They are university students practising skill-tagged multiple-choice questions in a course, over a semester, with hints and answer times. |
| Size after cleaning | 1,261 students, 158,389 answers, 10,498 student-skill cards seen on two or more days, 12,345 review predictions |
| Cleaning | 3,564 rows from 21 staff/test accounts dropped (each answered all 212 questions within a minute). Days counted in Sydney time, where the students were. |
| Rejected alternative | FORGET-SE: its ordering column is an ID, not a time, so gaps between answers can't be measured |
| Licence | The data may not be redistributed. It stays outside the repo; only summary numbers are kept. |

Answers become memory cards by the same rules as the core loop:
- One card per (student, skill). Again = wrong; Hard = right with a hint, or slower than 1.5× the question's median time; Good = otherwise.
- A prediction is scored at the first answer on a later day, which is what a review is.
- Recall becomes a chance of a right answer as p(right) = guess + (1 − guess − 0.05) × recall, where guess = 1 / number of options.

## 3. Method

- Two ways to split students:
  - 5-fold cross-validation, grouped by student. Each student is tested exactly once, never by a model fitted on their own answers.
  - A year split: fit on students who started in 2019 or 2020, test on those who started in 2021 or 2022. This mimics shipping to a new cohort.
- Scores:
  - Log loss, the main score; lower is better.
  - AUC, how well the model separates right from wrong answers; higher is better.
  - ECE, calibration error: how far predicted chances sit from what happened; lower is better.
- Error bars: 95% intervals from a paired bootstrap that resamples whole students (2,000 resamples, seed 20261206).
- Tuning: coordinate descent with a Gaussian prior towards the standard weights, the same method as the core loop's nightly job.

## 4. Results: every alternative

### 4.1 Log loss, AUC and calibration

| Model | Weights | Same-day answers | 5-fold log loss | Year-split log loss | AUC (5-fold) | ECE (5-fold) |
|---|---|---|---|---|---|---|
| Review ladder | fixed | no | 0.6450 | 0.6444 | 0.473 | 0.165 |
| FSRS-6 | standard | no | 0.5996 | 0.5937 | 0.505 | 0.092 |
| FSRS-6 | standard | yes | 0.5811 | 0.5729 | 0.536 | 0.080 |
| FSRS-6 | tuned (core loop's 9 weights) | no | 0.5680 | 0.5630 | 0.527 | 0.060 |
| FSRS-6 | tuned (all 18 weights) | no | 0.5671 | 0.5620 | 0.529 | 0.061 |
| FSRS-6 | tuned (all 19 weights) | yes | 0.5598 | 0.5542 | 0.561 | 0.053 |
| FSRS-7 (our first version, from published formulas) | standard | no | 0.5687 | 0.5596 | 0.554 | 0.070 |
| FSRS-7 (our first version) | standard | yes | 0.5507 | 0.5390 | 0.586 | 0.053 |
| FSRS-7 (our first version) | tuned (31 weights) | no | 0.5303 | 0.5266 | 0.608 | 0.018 |
| FSRS-7 (our first version) | tuned (31 weights) | yes | 0.5250 | **0.5200** | 0.627 | 0.007 |
| FSRS-7 official | standard | no | 0.5687 | 0.5596 | 0.554 | 0.070 |
| **FSRS-7 official** | **standard** | **yes** | **0.5508** | **0.5391** | **0.586** | **0.053** |
| FSRS-7 official | tuned, official bounds | no | 0.5306 | 0.5266 | 0.604 | 0.017 |
| FSRS-7 official | tuned, our bounds | no | 0.5304 | 0.5267 | 0.606 | 0.019 |
| FSRS-7 official | tuned, official bounds | yes | **0.5249** | 0.5203 | 0.627 | 0.007 |
| Flat guess (baseline) | pass rate | n/a | 0.5442 | 0.5404 | 0.478 | 0.000 |
| Question difficulty only (baseline) | per question | n/a | 0.4474 | n/a | n/a | n/a |

The fully bold row is what Funda ships today: the official FSRS-7 with standard weights, fed every answer. The other two bold numbers are the best log loss in each split. The best scores overall come from tuned FSRS-7, but those weights are not safe to ship (section 5).

### 4.2 Head-to-head comparisons (difference in log loss; negative = first model better; 95% interval)

| Comparison | 5-fold | Year split |
|---|---|---|
| FSRS-7 tuned − FSRS-6 tuned (core loop's 9 weights) | −0.038 [−0.044, −0.032] | −0.036 [−0.048, −0.026] |
| FSRS-7 tuned − FSRS-6 tuned (all weights) | −0.037 [−0.044, −0.031] | −0.035 [−0.047, −0.025] |
| FSRS-7 standard − FSRS-6 standard | −0.031 [−0.036, −0.026] | −0.034 [−0.043, −0.025] |
| FSRS-6 standard − review ladder | −0.045 [−0.051, −0.040] | −0.051 [−0.060, −0.042] |
| FSRS-7 official standard + same-day − without | −0.018 (wins 5 of 5 folds) | −0.021 |
| FSRS-7 official tuned + same-day − without | −0.006 [−0.008, −0.004] (5 of 5) | −0.006 [−0.010, −0.003] |
| FSRS-6 tuned + same-day − without | −0.007 [−0.011, −0.004] | −0.008 [−0.013, −0.003] |
| FSRS-7 official tuned − our first FSRS-7 tuned | +0.0004 [+0.0001, +0.0007] | +0.0001 [−0.0002, +0.0004] |
| FSRS-7 official tuned − flat guess | −0.014 [−0.016, −0.011] | −0.014 [−0.018, −0.010] |
| FSRS-6 tuned (core loop's) − flat guess | +0.024 (worse) | +0.023 (worse) |

### 4.3 What the comparisons show

1. FSRS-7 beats FSRS-6 with standard weights and with tuned weights, in both splits. Tuning every FSRS-6 weight closes almost none of the gap, so the win comes from FSRS-7's design.
2. Same-day answers help in every test. With standard weights the gain is −0.018 to −0.021, and the model wins in all 5 folds. Its AUC rises from 0.554 to 0.586 and calibration error falls from 0.070 to 0.053.
3. Our review ladder is the worst model, worse even than the flat guess.
4. The official FSRS-7 and our first version agree. Our first version was written from the published formulas, because at first we couldn't confirm the official code's licence. We then ported the official code (fsrs-rs, via the MIT-licensed Haskell transcription kutyel/haskell-fsrs) line by line. It matches the library's golden test values to 11 decimal places: 1,485 recall values and 45 full review histories. Its scores are within 0.0004 of our first version everywhere. The core loop uses the official port.

## 5. Why the tuned weights are not shipped: this data shows almost no forgetting

The flat guess beats every FSRS-6 variant, and only FSRS-7 beats it. To find out why, we looked at the raw data without any model:

| Days since the skill was last practised | Right on review | Single-skill questions only |
|---|---|---|
| 1 day (n = 4,528) | 0.741 | 0.705 |
| 2 to 3 days | 0.764 | 0.774 |
| 4 to 7 days | 0.765 | 0.830 |
| 8 to 14 days | 0.768 | 0.861 |
| 15 to 30 days | 0.797 | 0.838 |
| 31+ days (n = 2,164) | 0.800 | 0.879 |

- Students do better the longer they have been away, the opposite of forgetting. Our likely reasons:
  - They keep learning in lectures between practice sessions.
  - They choose when to come back: strugglers return the next day, and others revise before exams.
  - Each review is a different question on the same skill.
- The previous answer still matters: 78.8% get the review right after a right answer the day before, 68.2% after a wrong one.
- Question difficulty dominates: knowing only how hard each question is scores 0.447, better than any memory model.
- The tuned weights pile up at their limits (for FSRS-7, the long-term decay and curve-shape weights), trying to switch forgetting off.

Shipped, the tuned weights would space reviews as if students never forget. The standard FSRS-7 weights still forget at a normal rate, and real tuning waits for Funda's own logs, guarded as in section 6.

## 6. What was built

| Part | File | What it does |
|---|---|---|
| FSRS-7 model | `fsrs7.py` | The official FSRS-7, in pure Python. Gives recall at any time, the memory state after a history, and the next due date at 90% target recall (always on a later day). Refuses old 21-weight FSRS-6 sets. |
| Card | `reviews.py` | Every graded answer is kept, same-day ones included. Grades and two-strike rules are unchanged. |
| Auto-tuner | `fsrs7_tune.py` | Fits the 31 weights our grades can move, on Funda's review logs. Holds out 25% of learners by a hash of their id. |
| Nightly job | `nightly.py refit_fsrs`, `run_if_due` | Runs the tuner and adopts new weights as a new numbered version only when every check passes. `run_if_due` runs the whole nightly batch once per night. |
| Scheduler | `scheduler.py`, `router.py` | Each request checks, at most every 15 minutes per server process, whether tonight's batch is due, and if so starts it in the background. A Postgres lock and a marker row make it run exactly once a night across all processes. Cron can run `nightly --if-due` instead. |
| Storage | `store.py`, `schema.sql` | Weights are versioned as before. A database that still holds FSRS-6 weights switches to the FSRS-7 defaults on the next start; the old row stays as history. |
| Settings | `config.py` | `fsrs_min_reviews` 1,000; `fsrs_held_out_share` 0.25; `fsrs_margin` 0.002; `fsrs_min_forgetting` 0.05; `nightly_hour` 3; `nightly_tz` Asia/Kolkata |

### The auto-tuner's three checks (on held-out learners)

1. Enough data: at least 1,000 reviews.
2. Beats the weights live now, by at least 0.002 in log loss. A new version must be a real improvement, not noise.
3. Still forgets: after one Good answer, predicted recall at 30 days must be at least 0.05 below recall at 1 day. The standard weights give 0.124.

The tuner also reports whether the fit beats a flat guess, but that doesn't block adoption. Check 2 already compares the fit with the live weights, so a flat-guess check could only block a fit that beats the live weights while both lose to the flat guess. Refusing it would keep the worse of the two. The standard FSRS-7 weights lost to the flat guess on DBE-KT22 (0.5687 vs 0.5442), so this case is realistic. The flat-guess number stays in the report as a warning sign that the model isn't learning much from histories.

We ran the tuner on DBE-KT22. The tuned weights beat the current weights (0.513 vs 0.544) and the flat guess (0.519) on held-out students. But their curve forgets only 0.023 in a month, so the tuner refused them, and four weights sat at their bounds (24, 25, 26, 29). Check 3 caught the problem from section 5 without any help.

### Same-day slips

FSRS-7 treats every wrong answer as a lapse, including one on the same day as a right answer.
- A card with weeks of good reviews has its next review about 150 days out. One wrong answer brings it to 1 day.
- Right answers later in the same session push that back to about 2 days.

In the core loop, a proven skill gets one review question a day, plus one confirm question only if that review was wrong. So a same-day slip mostly happens as "review wrong, then confirm right", which ends at about 2 days.

`tests/test_fsrs7.py` pins this behaviour, so any change to it has to be deliberate.

## 7. Checks that pass

`tests/test_fsrs7.py` (11 tests) and the updated core-loop tests:

- FSRS-7 matches the official golden values. That's 1,485 recall values and 45 full histories over 3 weight sets, all to 1e-11.
- The tuner's batch maths gives exactly the same predictions as the per-answer runtime maths.
- Due dates:
  - A higher target recall brings the review sooner.
  - Again comes sooner than Good.
  - Nothing is due on the same day.
- Cards and weights:
  - Same-day answers are kept on the card.
  - FSRS-6 weights are refused.
  - On Postgres, a database holding FSRS-6 weights switches to FSRS-7.
- The tuner:
  - It skips when there is too little data.
  - On simulated learners who forget faster than the defaults assume, it improves on held-out learners and reports all three checks.
  - On logs with no forgetting, it refuses.

On the committed branch, 118 core-loop and study tests pass, including the Postgres tests against a real database. Two are skipped because they compare with an older experiment folder (`experiments/core_loop`) that is not committed.

## 8. Limits

- One public dataset, one course, one subject. Its students show little forgetting, so it ranks the models but can't tell us how fast our students forget. The tuner will, once real logs reach 1,000 reviews.
- Grades come from our rule (hints and slow answers), not from students rating themselves.
- The tuner is coordinate descent with a prior, as before, not the gradient descent the FSRS authors use. Our tests show it recovers faster forgetting from simulated logs, and it runs in about 15 seconds on 12,000 reviews.
- The same-day test scored later-day reviews only. How well FSRS-7 predicts the next answer within a session was not tested, so the loop does not use those predictions to pick questions.

## 9. Sources

- FSRS-7 official code: open-spaced-repetition/fsrs-rs v7.0.0 (BSD-3-Clause), pull request #426.
- Haskell transcription with golden vectors: kutyel/haskell-fsrs (MIT).
- Data: DBE-KT22, arXiv 2208.12651.
- Full study, code and generated tables: [`experiments/fsrs_real_data/README.md`](../fsrs_real_data/README.md), [`results/RESULTS.md`](../fsrs_real_data/results/RESULTS.md), [`results/DIAGNOSTICS.md`](../fsrs_real_data/results/DIAGNOSTICS.md).
