# FSRS on real student data (DBE-KT22): which memory model predicts reviews best?

Owner: tech-2 (stream 5). Run 6 Dec 2026. Status: complete; nothing here is wired into the product.

**Files:** this README (the record), [results/RESULTS.md](results/RESULTS.md) and [results/DIAGNOSTICS.md](results/DIAGNOSTICS.md) (generated tables), `results/*.json` (every number), code in `data.py`, `models.py`, `fit.py`, `run.py`, `diagnostics.py`, tests in `tests/`.

## 1. The question and the short answer

The final core loop schedules reviews with FSRS-6 on default weights (`experiments/core_loop_final/reviews.py`, decision D024). We wanted to know, on real university students:

1. Do tuned FSRS-6 weights predict review answers better than the defaults?
2. Does FSRS-7 beat FSRS-6?
3. How do both compare with our fixed review ladder?

**Short answer:**

- **FSRS-7 beats FSRS-6** in every comparison, by a margin far outside the noise (section 7).
- **Tuning helps both versions.**
- **The ladder is the worst** at predicting answers.
- **But the dataset has almost no forgetting in it.** Students answered *better* the longer they had been away from a skill (74% right after 1 day, 80% after a month or more). A flat guess of the average beats every FSRS-6 variant. Knowing only how hard each question is beats every memory model by a wide margin (section 8).
- **So this data can rank the models, but it cannot tell us how fast students forget.** We should not ship weights tuned on it (section 9).

## 2. Data

- **Source:** DBE-KT22 (arXiv 2208.12651). A relational-databases course at an Australian university, 2019–2022: multiple-choice practice with skill tags, hints, answer times and number of options.
- **Where it lives:** the user's `~/Downloads/Data4FSRS/2_DBE_KT22_datafiles_100102_csv.zip`, sha256 `8aaeb560f5f0b5bd…` (full hash in `results/results.json`).
  - The code reads the zip in place.
  - The data never enters the repo: the licence forbids redistribution, and one table lists the university's colleges. Only summary numbers and fitted weights are written to `results/`.
- **Used:**

  | Table | What it gives |
  |---|---|
  | `Transaction.csv` | the answers |
  | `Question_KC_Relationships.csv` | skills per question |
  | `Question_Choices.csv` | number of options |

- **Dropped:** 3,564 rows marked `is_hidden`. They come from 21 accounts that each answered all 212 questions within a minute, which looks like staff or test accounts. Three students had only hidden rows.
- **After cleaning:** 1,261 students and 158,389 answers. 10,498 cards (student × skill) were seen on at least two days, giving **12,345 review targets**.
  - The quick count before the study said 13,765. It was higher because it kept the hidden rows and used server-time days.

## 3. How answers become memory cards (decisions)

All agreed with tech-2 before the run.

| Decision | Choice | Why |
|---|---|---|
| Card | one per (student, skill), like the core loop | matches `reviews.py` |
| Calendar day | **Sydney time** | The file stores US Pacific server time (−0700/−0800). In Sydney time, answers follow a normal day: quiet 2–8 am, busiest around 8 pm. In server time the quiet hours fall mid-afternoon, so the students were in Australia. Day boundaries decide what counts as a review. |
| Review target | the first answer on a later calendar day | the loop's rule (`Card.is_review`) |
| Card start | the first answer on the skill | the data has no "proven" moment. The loop's `card_starts="first_answer"` setting does the same. |
| Grade | Again = wrong. Hard = right with a hint, or slower than 1.5× the question's median time. Good = otherwise. No Easy. | the loop's rule (`grade`, `slow_ratio`) |
| Median time per question | from **training students only**, in every split | so no test information leaks into grading. Answers with no usable time (end ≤ start, 11 rows) are never "slow". |
| Questions with two skills | the answer counts for both cards | the loop does the same. Answers on such cards are not fully independent; the error bars resample whole students, which covers this. |
| Chance of a right answer | `p = guess + (1 − guess − 0.05) · recall`, with guess = 1 / number of options | `engine/fsrs.py p_correct`, but with each question's real option count instead of a fixed 0.25 |

Review question vs. last time: in 0% of targets is the review question the same question as the previous day's. Every review is a *different* question on the same skill, as in our loop.

## 4. Models

### The five core models

| Model | What it is | Weights fitted |
|---|---|---|
| `ladder` | `engine/review.py` LADDER.level: the 1/3/7/14/30/60/120-day ladder's fixed curve | none |
| `fsrs6_default` | FSRS-6 with the stock weights: **what the loop runs today** | none |
| `fsrs6_fit_product` | FSRS-6, fitted exactly like the nightly refit: same 9 weights (`FIT_IDX`), bounds and prior | 9 |
| `fsrs7_default` | FSRS-7 with the srs-benchmark default weights | none |
| `fsrs7_fit` | FSRS-7, fitted the same way | 31 (all except the three Easy-only weights) |

### Extras added for fairness

| Model | Why it's here |
|---|---|
| `fsrs6_fit_all` | FSRS-6 with every weight the data can move (18). FSRS-7 fits 31 weights, so this checks the FSRS-7 win isn't just "more weights tuned". |
| `fsrs6_default_sameday`, `fsrs6_fit_all_sameday` | FSRS-6 also fed same-day answers, using py-fsrs's short-term rule (w17–w19) |
| `fsrs7_default_sameday`, `fsrs7_fit_sameday` | FSRS-7 also fed same-day answers (its stated strength). Targets are identical in every mode, so scores compare directly. |
| `constant` | Reference only: always predicts the training students' average. Any model worth using should beat it. |

### Where the code comes from

- **FSRS-6:** the same maths as `engine/fsrs.py`. A test checks our fast version gives the same predictions as `FsrsScheduler.replay`, to 1e-9 (section 6).
- **FSRS-7:** written from the published formulas (awesome-fsrs wiki, "The Algorithm", FSRS-7 section). We could not confirm the licence of the srs-benchmark repository (its LICENSE file returned 404), so we did not copy its code.
  - The 34 default weights are srs-benchmark's `init_w`.
  - Two details are our choices: minimum stability 0.001 days, and time in fractional days.
  - **Later checked against the reference implementation** (section 13): our wiki version and a line-for-line port of the official code score the same to 4 decimals.

## 5. Method

**Splits**

- **5-fold cross-validation grouped by student** (seed 20261206). Each student is in exactly one test fold, about 252 students per fold. A model is fitted on four folds and scored on the fifth. The five test folds are then pooled, so every student is scored once, by a model that never saw them.
- **Year split.** Fit on students who started in 2019–20 (828), test on those who started in 2021–22 (433). This checks that tuning on past students works for future ones.
- **All students.** A final fit on everyone, to show the weights we would ship. Not tested.

**Fitting.** Like `engine/fsrs.py fit_pooled`:

- Coordinate descent in steps of 50%, then 25%, then 10%.
- Each weight is kept between 0.25× and 4× its default. The engine also bounds the decay to 0.1–0.8. FSRS-7's curve weights have their natural ranges (`fit.py BOUNDS7`).
- A Gaussian prior (sd 0.7 on log(weight / default)) pulls weights back towards the defaults.
- The fit reports any weight that ended at a bound.

**Scores.** All are on review targets in held-out students:

- **Log loss:** the main score; lower is better.
- **AUC:** does the model rank right answers above wrong ones? 0.5 is a coin flip.
- **ECE:** calibration error over 10 bins.
- **Mean predicted vs. mean actual.**
- **Differences between models:** paired (same targets) with a 95% interval from 2,000 bootstrap resamples of *students*.

**Runtime.** About 1 minute on 12 workers.

## 6. Checks that ran

`tests/test_models.py`, 11 tests, all pass (7 at first; 4 more for the reference port in section 13):

1. Our FSRS-6 equals the engine's FSRS-6 replay, with default and perturbed weights.
2. Targets are identical with and without same-day answers.
3. A target is the first answer on a later day; same-day flags are right.
4. The grade rule: Again, Hard with a hint, Hard when slow (> 1.5× median), Good.
5. The FSRS-7 curve is 1 at t = 0 and falls with time.
6. In FSRS-7, a Good review leaves higher recall than an Again.
7. Ladder levels lie in (0, 1].
8. The FSRS-7 reference port gives the official golden recall values (1,485 cases, 3 weight sets), to 1e-11.
9. It gives the official golden memory state after 45 review histories (all four grades), to 1e-11.
10. Its fast batch version predicts the same as the one-card replay.
11. Our wiki FSRS-7 stays within 0.02 of the reference port on a toy dataset.

The full run was repeated after a code-format pass and gave identical numbers.

## 7. Results

Full tables: [results/RESULTS.md](results/RESULTS.md).

### Core models (log loss, lower is better)

| Model | 5-fold CV | beats FSRS-6 default in folds | AUC (CV) | Year split | Predicted / actual right (CV) |
|---|---|---|---|---|---|
| ladder | 0.6450 | 0/5 | 0.473 | 0.6444 | 0.752 / 0.766 |
| fsrs6_default (today) | 0.5996 | n/a | 0.505 | 0.5937 | 0.819 / 0.766 |
| fsrs6_fit_product | 0.5680 | 5/5 | 0.527 | 0.5630 | 0.780 / 0.766 |
| fsrs7_default | 0.5687 | 5/5 | 0.554 | 0.5596 | 0.816 / 0.766 |
| **fsrs7_fit** | **0.5303** | 5/5 | **0.608** | **0.5266** | 0.764 / 0.766 |
| *constant (reference)* | *0.5442* | 5/5 | *0.478* | *0.5404* | 0.766 / 0.766 |

### Key differences (negative = first model better; 95% interval)

| Comparison | 5-fold CV | Year split |
|---|---|---|
| FSRS-7 fitted − FSRS-6 fitted (product) | −0.038 [−0.044, −0.032] | −0.036 [−0.048, −0.026] |
| FSRS-7 fitted − FSRS-6 fitted (all weights) | −0.037 [−0.044, −0.031] | −0.035 [−0.047, −0.025] |
| FSRS-7 default − FSRS-6 default | −0.031 [−0.036, −0.026] | −0.034 [−0.043, −0.025] |
| FSRS-6 fitted (product) − FSRS-6 default | −0.032 [−0.036, −0.027] | −0.031 [−0.038, −0.024] |
| FSRS-6 fitted (product) − constant | **+0.024** [+0.017, +0.030] | **+0.023** [+0.012, +0.034] |
| FSRS-7 fitted + same-day − FSRS-7 fitted | −0.005 [−0.008, −0.003] | −0.007 [−0.010, −0.003] |
| FSRS-6 fitted + same-day − FSRS-6 fitted (all) | −0.007 [−0.011, −0.004] | −0.008 [−0.013, −0.003] |

### What the numbers say

1. **FSRS-7 beats FSRS-6** at both default and fitted weights, in both the CV and the year split. The interval is always well below zero. Fitting all FSRS-6 weights closes almost none of the gap, so the win comes from FSRS-7's design, not from tuning more weights.
2. **Tuning helps.** Fitted beats default for both versions, in all 5 folds and in the year split. The year split matches the CV, so the tuning carries over from earlier students to later ones.
3. **The ladder is worst** (0.645). Its AUC is below 0.5: its "recall" is a fixed curve that falls with time, while on this data correctness rises with time.
4. **Same-day answers help a little,** for both versions (about 0.005–0.008). FSRS-7 does not gain more from them than FSRS-6 does.
5. **Only FSRS-7 (fitted, or with same-day answers) beats the flat guess.** FSRS-6 default is overconfident: it predicts 82% right against 77% actual. Fitted FSRS-6 is still 0.024 worse than predicting the average.
6. **The fitted weights sit at their limits.**
   - FSRS-6, both fits: decay at its 0.1 floor, and the three initial stabilities at their 0.25× floor. The product fit also hits limits on w8 and w10.
   - FSRS-7: the long-term decay (w24) at its 0.01 floor, and the long-term "recall at one stability" (w26) at its 0.99 ceiling.
   - In plain terms: the fit is trying to switch forgetting off, and FSRS-7 is allowed to get closer to that.

## 8. Why: what the data looks like without any model

Generated by `diagnostics.py` → [results/DIAGNOSTICS.md](results/DIAGNOSTICS.md).

### Right on review, by days since this skill was last practised

| Gap | All targets | Questions tagged with one skill only |
|---|---|---|
| 1 day | 0.741 (n = 4,528) | 0.705 |
| 2–3 days | 0.764 | 0.774 |
| 4–7 days | 0.765 | 0.830 |
| 8–14 days | 0.768 | 0.861 |
| 15–30 days | 0.797 | 0.838 |
| 31+ days | 0.800 (n = 2,164) | 0.879 |

- **Correctness rises with the gap.** This holds whether the previous day's answer was right or wrong, and it's stronger on single-skill questions.
- **The previous day still matters.** If it was right, 78.8% get the review right; if wrong, 68.2%.
- **Coming back more often goes with lower scores:** 77.6% on the 2nd day, 71.7% on the 3rd, 68.3% on the 4th–5th.
- **The question matters most.** Per-question accuracy runs from 0.49 (10th percentile) to 0.97 (90th percentile). Predicting each review by its question's difficulty alone scores **0.447**, against 0.530 for the best memory model and 0.544 for the flat guess.

### Likely reasons (our reading; the data cannot prove them)

- **Students keep learning outside the tool.** They had lectures, labs and assignments between practice sessions, so a long gap often means more teaching, not more forgetting.
- **Who comes back, and when, is not random.**
  - A student who returns the next day is often one who just got it wrong.
  - Students who return after a month are often revising before an exam.
  - Students who keep returning to a skill are the ones finding it hard.
- **Each review is a different question,** so the question's difficulty swamps any memory effect.

## 9. What this means for Funda

1. **Don't ship weights fitted on this data.** They sit at their bounds and encode "students don't forget". That's a property of this course (learning outside the tool, self-chosen timing), not of memory. Used to schedule reviews, they would space reviews on a false premise.
2. **Keep FSRS-6 defaults in the loop for now.** This dataset can't tell us whether default FSRS-6 schedules well, because it barely contains forgetting. What it does show: default FSRS-6 is about 5 points overconfident about recall here.
3. **FSRS-7 is the stronger model on this data, consistently,** but its lead comes from fitting a near-flat curve and from its history and difficulty terms. That isn't proof it predicts forgetting better. It's worth keeping as a contender. Switching the live engine changes what a card stores and how due dates are computed, so it needs the tech lead's sign-off (D024).
4. **Item difficulty is the biggest lever.** The loop already picks review questions by IRT difficulty, aiming at 90% right (`review_target`). The right next test is the combination the loop actually uses, FSRS recall *together with* question difficulty: does memory add anything once difficulty is known?
5. **We still need data with real forgetting.** Options:
   - Our own pilot logs, where we control review timing.
   - Anki revlogs (flashcards, scheduler-biased), only to compare models.
   - A dataset with experimenter-set delays, if one turns up.
   - FORGET-SE was rejected because it has no real timestamps.

## 10. Limits

- **One course, one university, one subject.** The CV and the year split both test new students, never a new course.
- **FSRS-7 was first our own port** from the wiki formulas. This limit is now closed: section 13 checks it against the official code and finds the same scores.
- **The fit is coordinate descent with a prior,** as in the product, not gradient descent as srs-benchmark uses. FSRS-7 has 31 free weights against about 9,900 training targets.
- **Grades come from our rule** (hints, 1.5× median time), not from students' own ratings. The dataset has students' confidence ratings; we did not use them.
- **The 0.05 slip and 1/options guess floor** are applied to every model. The constant and question-difficulty references don't use them.
- **Answers on questions tagged with two skills count twice.** The single-skill diagnostic shows the same pattern, only stronger.

## 11. Changes from the plan, in order

1. **FSRS-7 written from the wiki formulas,** not copied from srs-benchmark: we couldn't confirm the licence (LICENSE 404; no `gh` CLI to query the API).
2. **Hidden rows dropped** after the check in section 2. Not planned, found during loading.
3. **Days counted in Sydney time,** not the file's server time, for the reason in section 3.
4. **Added the constant reference, `fsrs6_fit_all`, and FSRS-6 with same-day answers,** so the FSRS-7 comparisons are fair (section 4).
5. **Added `diagnostics.py`** after the first run showed the flat guess beating FSRS-6, to find out why before reporting.
6. **A `--quick` smoke run** (one step size) found a crash in the summary (a missing key for unfitted models); it was fixed. The full run's numbers match the smoke run's to about 0.001.
7. **Added the FSRS-7 reference port (section 13)** on the same day, after the user found kutyel/haskell-fsrs. Re-ran everything; the earlier models' numbers are unchanged to the last digit.

## 12. Re-run (section 13 is below)

```bash
.venv/bin/python -m pytest experiments/fsrs_real_data/tests -q
.venv/bin/python -m experiments.fsrs_real_data.run --workers 12        # about 1 minute, writes results/
.venv/bin/python -m experiments.fsrs_real_data.diagnostics             # writes results/DIAGNOSTICS.md
# other data location: add --zip /path/to/2_DBE_KT22_datafiles_100102_csv.zip
```

Determinism: the fold assignment and bootstrap use seed 20261206. The fit has no randomness.

## 13. Check against the official FSRS-7 (kutyel/haskell-fsrs)

**Short answer: it is the same model as our FSRS-7, and the scores don't change.** The Haskell library is a transcription of the official FSRS-7 reference code (fsrs-rs, `PARAM_LEN = 34`, upstream PR #426), MIT-licensed, with the same 34 default weights we used. Because it is MIT and ships golden test numbers, we could finally check our version against the real thing.

### What we did

1. Read `src/FSRS/Algorithm.hs` and `src/FSRS/Parameters.hs` (fetched 6 Dec 2026, `main`).
2. Wrote `models.py fsrs7_ref_recall`, a line-for-line port: same functions, same order, same clamps.
3. Checked it against the library's golden vectors (`test/Test/FSRS/GoldenData.hs`, stored in `tests/fixtures/fsrs7_golden.json` with the source noted): 1,485 recall values and 45 full review histories, over the default and two random weight sets. **All match to 1e-11** (tests 8-10, section 6).
4. Added five variants to `run.py` and re-ran the whole study (1.4 min).

### Differences between the official code and our wiki version

| Detail | Our wiki version | Official |
|---|---|---|
| Recall range | 0 to 1 | squeezed into [0.00001, 0.99999] |
| Difficulty pulled towards | initial difficulty for Easy, clamped to 1 | the same, unclamped (about 0.23 with defaults) |
| Smallest stability | 0.001 days | 0.0001 days |
| Easy bonus (w14, w22) | left out (no Easy grade in our data) | included |
| Fit limits | 0.25×-4× default, plus our curve ranges | official per-weight bounds, plus w0≤w1≤w2≤w3 and w25≤w26 |

The model structure (two memory traces, the blended curve, every update rule and weight index) is the same.

On the real data with default weights, the two give almost the same predictions:
- Across-day answers only: largest gap 0.0008, mean 0.00003.
- With same-day answers: largest 0.035, mean 0.0005. Very short stabilities hit the different floors here.

### Results (log loss, lower is better)

| Model | 5-fold CV | Year split | AUC (CV) |
|---|---|---|---|
| `fsrs7_default` (ours) | 0.5687 | 0.5596 | 0.554 |
| `fsrs7ref_default` (official) | 0.5687 | 0.5596 | 0.554 |
| `fsrs7_fit` (ours, our limits) | 0.5303 | 0.5266 | 0.608 |
| `fsrs7ref_fit` (official, official limits) | 0.5306 | 0.5266 | 0.604 |
| `fsrs7ref_fit_studybounds` (official, our limits) | 0.5304 | 0.5267 | 0.606 |
| `fsrs7_fit_sameday` (ours) | 0.5250 | 0.5200 | 0.627 |
| `fsrs7ref_fit_sameday` (official) | 0.5249 | 0.5203 | 0.627 |
| `fsrs6_fit_product`, for reference | 0.5680 | 0.5630 | 0.527 |
| `constant`, for reference | 0.5442 | 0.5404 | 0.478 |

Head to head (95% interval by student bootstrap):

| Pair | 5-fold CV | Year split |
|---|---|---|
| official fitted − ours fitted | +0.0004 [+0.0001, +0.0007] | +0.0001 [−0.0002, +0.0004] |
| official fitted − FSRS-6 fitted (product) | −0.037 [−0.044, −0.031] | −0.036 [−0.047, −0.026] |
| official fitted − constant | −0.014 [−0.016, −0.011] | −0.014 [−0.018, −0.010] |
| official fitted + same-day − official fitted | −0.006 [−0.008, −0.004] | −0.006 [−0.010, −0.003] |

### What it means

1. **Our FSRS-7 numbers stand.** The gap from the official code is 0.0004 at most, about a hundredth of FSRS-7's lead over FSRS-6. The one interval that clears zero is the CV fit with official limits, and that comes from the tighter limits, not the model (official model with our limits: +0.0002, interval includes zero).
2. **Every conclusion in sections 7-9 is unchanged.** FSRS-7 beats FSRS-6. Only FSRS-7 beats the flat guess. The data still shows no forgetting.
3. **Same story at the limits.** Fitted with official limits, the weights pile up at their edges again: the long-term decay (w24) and curve shape (w25, w26), plus now difficulty (w4 at 10, w6 at 4). The fit is still trying to switch forgetting off and lean on question difficulty instead. Still: don't ship these fitted weights.
4. **If we ever adopt FSRS-7, start from `fsrs7_ref_recall`.** It is the version proven against the official numbers. The golden-vector tests are ready to guard it.

Licence note: the golden vectors are test data from an MIT-licensed repo; the fixture names its source. No raw student data was added.

## 14. Outcome: adopted in the core loop

On 6 Dec 2026 tech-2 adopted the result: the core loop now runs the official FSRS-7 (`experiments/core_loop_final/fsrs7.py`, the same maths as `fsrs7_ref_recall`, checked against the same golden vectors). It uses standard weights and is fed every answer, same-day ones included. FSRS-6 was removed from the core loop. A nightly auto-tuner (`fsrs7_tune.py`) refits on Funda's own logs behind three checks. Run on DBE-KT22, it refused the tuned weights because their curve barely forgets, which is the problem section 8 found. The report-ready write-up, with every number from this study, is [`experiments/core_loop_final/FSRS7_REPORT.md`](../core_loop_final/FSRS7_REPORT.md).
