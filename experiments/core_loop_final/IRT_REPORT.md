# Why the core loop picks questions with IRT alone

> **For whoever writes the submitted report.** Sections 1 to 8, 10 and 11 are the evidence and can be used as they are, after a plain-language pass. Section 9 (code changes) and section 12 (re-run commands) are internal: they have file paths and a local data path that must not go into a submission (`docs/anonymity.md`). Numbers were checked against `experiments/kt_real_data/results/*.md` on 6 Dec 2026.

Funda's core loop chooses each practice question so that the student has about a 70% chance of getting it right on the first try. To do that, it needs a model that predicts that chance. Until 6 December 2026 the loop used two models:
- **LKT** opened each skill. LKT is a logistic model on answer counts, with weights fitted on another dataset.
- **IRT** took over once a switch rule said it was ready.

We tested both, and the alternatives, on real university students. The core loop now uses **one model, 1PL IRT with a learner prior, from a skill's first answer to its last**. This report shows every experiment behind that choice, what changed in the code, and how the model improves once Funda has its own students' answers.

The experiments live in `experiments/kt_real_data/`, with tables in `experiments/kt_real_data/results/`. The code is in this folder.

## The decision at a glance

| Question | Answer | Evidence |
|---|---|---|
| Which model predicts the next answer best? | Learner-prior IRT, tied with two close variants | Log loss 0.4291, against 0.4402 for the LKT opener (5-fold CV, 299,566 answers) |
| Do the LKT weights from the other dataset carry over? | Only partly | Refitting them on this data gains 0.0096, but refitted LKT (0.4306) still loses to IRT |
| Does the LKT → IRT switch help? | It never runs | It fired on 14 of 299,566 answers. Relaxed, it only hands over answers where IRT is already better |
| Can IRT's settings be tuned? | Yes, a little | 0.4291 → 0.4278 on held-out students, better in all 5 folds |
| Does nightly difficulty calibration work? | Yes, once one bug is fixed | New questions: 0.4747 with the old code, 0.4398 now. The true difficulty gives 0.4292 |
| The code as changed, on the same data | Better on both counts | `results/VERIFY_CORE.md` |
| The simulated cohort | Same proof quality, far fewer lapses | False proofs 2.1% (was 2.7%), lapses 35 (was 170) |

## What these models are, in plain words

- **IRT (item response theory), 1PL.** Each student has an ability on each skill, and each question has a difficulty. The chance of a right answer rises as ability exceeds difficulty. A guessing floor stops it falling below the chance of guessing, for example 1 in 4 on a four-option question. After each answer, the ability estimate moves and its uncertainty shrinks.
- **Learner prior.** When a student starts a new skill, IRT doesn't start from zero. It starts from that student's ability on the skills they have already done. This turned out to matter more than anything else.
- **LKT (logistic knowledge tracing).** It predicts from counts of past right and wrong answers on this skill and overall, plus question difficulty. Its weights were fitted on XES3G5M, a large dataset of Chinese primary-school maths.
- **Others tested.** Fast-K (an Elo-style rating), PFA (counts of right and wrong answers per skill), BKT (Bayesian knowledge tracing: known or not known), question difficulty alone, and a flat pass rate.
- **Log loss** is the main score: how far the predicted chances were from what happened, where lower is better. 0.01 is a clear gap at this sample size. Every comparison below has a 95% interval from resampling whole students.

## 1. The dataset, and why this one

**DBE-KT22** comes from a university databases course. It records students answering multiple-choice practice questions, each question tagged with skills. It also records hints, time taken, and a difficulty the teacher set before any answers came in. That matches Funda: undergraduates, a course's question bank, first tries, hints, and a difficulty set by a teacher or by Funda's AI before anyone has answered.

- 1,261 students, 212 questions, and 158,038 first tries.
  - 3,564 hidden staff and test rows were dropped.
  - Repeat attempts were dropped: only a student's first try at a question counts.
- 140 questions carry two or more skills, so the replay has 299,566 (answer × skill) predictions in 73,059 (student, skill) streams.
  - The median stream has 2 answers.
  - Overall, 77.0% of first tries are right.
- The licence forbids redistribution. The data is read in place and never enters the repository, and the results folders hold totals only.

## 2. Method

- Every model predicts each answer **before** it sees it, per (student, skill), in time order.
- Two splits:
  - **5-fold cross-validation grouped by student**: each student's answers are entirely in training or entirely in test.
  - **A year split**: students from 2019–20 train, and students from 2021–22 test.
- Question difficulty is fitted on the training students only. For the "day one" rows, the teacher's three-level difficulty is used instead (easy, medium, hard → 3, 5.5, 8 on Funda's 1–10 scale).
- The core loop's own code was scored unchanged (`models.py`, `items.py`, `mastery.py`). The alternatives came from the earlier XES3G5M study and were refitted here. Only the data loader, the metrics and a faster BKT fit were new.
- **A leak we found and fixed.** A question with two skills produces two predictions. The first replay let the second prediction see the answer to the first, which flattered LKT by about 0.02.
  - With the leak, LKT scored 0.4224 and IRT 0.4280, so LKT looked better than IRT. With it fixed, LKT scores 0.4402 and IRT 0.4291. The leak alone reversed the ranking.
  - Every number in this report is from the fixed replay.
  - A test pins the fix: `experiments/kt_real_data/tests`.
  - Funda's core loop gives each question one skill, so the leak was a dataset artefact. It was never in the product.

## 3. Experiment 1: which model predicts the next answer best?

Pooled 5-fold CV. The year split gives the same picture.

| Model | Log loss | AUC | Calibration error | Year split | vs the LKT opener [95% CI] |
|---|---|---|---|---|---|
| Fast-K starting from the student's ability | 0.4285 | 0.803 | 0.006 | 0.4201 | −0.0116 [−0.0129, −0.0104] |
| 1PL IRT, exact grid, learner prior | 0.4287 | 0.804 | 0.017 | 0.4206 | −0.0114 [−0.0128, −0.0100] |
| **Core loop IRT (learner prior)** | **0.4291** | **0.804** | 0.017 | 0.4211 | **−0.0111 [−0.0125, −0.0097]** |
| LKT refitted on this data | 0.4306 | 0.800 | 0.006 | 0.4232 | −0.0096 [−0.0105, −0.0086] |
| Fast-K, PFA, 1PL starting each skill cold | 0.438–0.439 | 0.79 | | 0.431–0.434 | −0.001 to −0.002 |
| **Core loop LKT opener (XES3G5M weights)** | **0.4402** | 0.796 | 0.032 | 0.4312 | baseline |
| Core loop switch (LKT, then IRT) | 0.4402 | 0.796 | 0.032 | 0.4312 | 0.0000 |
| Question difficulty only | 0.4443 | 0.783 | 0.020 | 0.4386 | |
| BKT | 0.5279 | 0.605 | 0.013 | 0.5172 | |
| Flat pass rate | 0.5395 | 0.493 | 0.000 | 0.5283 | |

What this shows:

- **Starting a new skill from the student's known ability is what matters.** Every model that does so scores 0.4285–0.4306. Every model that starts each skill cold scores 0.438–0.439.
- **The core loop's IRT is in the top group.** It is statistically tied with Fast-K-from-ability and the grid IRT, and 0.011 better than the LKT opener in every fold and in the year split.
- **The LKT opener is the worst of the models that use the student's history.** It also has the largest calibration error of any model that beats question difficulty alone (0.032): its stated chances are the furthest from the real rates.
- **BKT barely beats a flat guess** (0.528 against 0.540). Most skill streams are only two answers long, which is too short for its known-or-not-known state to settle.

**Why IRT and not Fast-K, which scored 0.0006 better.** The gap is inside the noise. IRT also says how unsure it is about each student, and that uncertainty feeds the rest of the loop:
- Calibrating difficulty uses each answering student's ability and uncertainty.
- When no question is near the 70% target, the tie-break prefers the most informative question.

Fast-K gives a rating with no uncertainty.

## 4. Experiment 2: do the LKT weights from another dataset carry over?

| Model | Difficulty used | Log loss |
|---|---|---|
| LKT refitted on this data | fitted | 0.4306 |
| LKT with XES3G5M weights (the opener) | fitted | 0.4402 |
| LKT refitted | teacher's level only (day one) | 0.4973 |
| Core IRT | teacher's level only (day one) | 0.5392 |
| Flat pass rate | | 0.5395 |
| LKT with XES3G5M weights | teacher's level only (day one) | 0.5403 |

- The XES3G5M weights carry over only partly. Refitting the same nine features gains 0.0096 (CI [−0.0105, −0.0086]) and fixes the calibration error (0.032 → 0.006). Even refitted, LKT loses to IRT by 0.0015.
- The shipped weights lean on the student's record within the skill. On this data, the refit puts almost all its weight on question difficulty and the student's overall record.
- **On day one, with only the teacher's three-level difficulty, every core model is no better than a flat guess.** The teacher's level matches the fitted difficulty with a correlation of only 0.26. The model choice matters less here than getting difficulties calibrated quickly (experiment 4).

## 5. Experiment 3: the LKT → IRT switch

The switch handed a skill to IRT once IRT's uncertainty fell to 0.50 or below, after at least 4 clean right answers.

- **It fired on 14 of 299,566 answers.** IRT's uncertainty starts at 1.0 and is still about 0.80 after 10 answers in a skill. Each multiple-choice answer carries little information when a quarter of answers can be guessed.

| Answers so far in the skill | 0 | 1 | 2 | 3 | 5 | 8 | 11 |
|---|---|---|---|---|---|---|---|
| Median uncertainty | 1.00 | 0.92 | 0.89 | 0.86 | 0.82 | 0.80 | 0.76 |
| Share of answers at this point | 24% | 18% | 11% | 9% | 5% | 3% | 2% |

- On the 14 answers where the shipped rule did fire, LKT scored 0.6386 and IRT 0.6732. That is too few answers to say anything: the interval on the gap is [−0.05, +0.15].
- **Relaxing the rule doesn't help** (4+ clean answers). Whenever the switch hands an answer to IRT, IRT is already the better model on those answers:

| Switch when uncertainty is at most | Answers switched | LKT on those answers | IRT on those answers | Whole-data log loss with the switch |
|---|---|---|---|---|
| 0.50 (as shipped) | 0.0% | n/a | n/a | 0.4402 |
| 0.60 | 1.9% | 0.4927 | 0.4809 | 0.4399 |
| 0.70 | 9.0% | 0.4776 | 0.4698 | 0.4395 |
| 0.80 | 16.5% | 0.4650 | 0.4576 | 0.4389 |
| Never switch: IRT from the first answer | 100% | | | **0.4291** |

- A switch only pays if LKT is better early and IRT better late. On this data, IRT is better from the first answer, so the switch adds complexity and no accuracy. The best switch setting recovers 0.0013 of the 0.0111 that IRT-from-the-start gains.

## 6. Experiment 4: nightly calibration of new questions

**The test.** In each of 5 folds, a random 20% of questions are treated as new:
- They start at the teacher's difficulty.
- They are recalibrated every night from that day's answers with the core loop's `calibrate_bank`.
- They are scored by how well IRT predicts answers to them, using the difficulty known at the time ("live").

The upper bound is the true difficulty, from a fit on all answers.

| How new questions get their difficulty | Live log loss | Error vs true difficulty (RMSE) | Correlation with true |
|---|---|---|---|
| Teacher's level, never calibrated | 0.545 | 1.78 | 0.26 |
| **Old core code**: anchor only tonight's updates | 0.4747 | 1.40 | 0.59 |
| Old code, but starting values shifted to the true average | 0.4725 | 1.36 | 0.59 |
| Anchor the whole calibrated bank | 0.4378 | 0.38 | 0.98 |
| No anchor | 0.4342 | 0.28 | 0.99 |
| True difficulty (upper bound) | 0.4295 | 0 | 1 |

The shifted-start row rules out a simple bias as the cause: the error stays at 1.36, so what hurt was the nightly reset described below.

How the fixed version (whole bank anchored, default settings) improves as a question collects answers:

| Answers the question already has | 0–9 | 10–29 | 30–99 | 100–299 | 300+ |
|---|---|---|---|---|---|
| Live log loss | 0.5449 | 0.4627 | 0.4553 | 0.4508 | 0.4256 |
| Answers in this band | 2,120 | 4,240 | 14,840 | 42,400 | 94,438 |

A brand-new question is as bad as the teacher's guess for its first answers (0.545, the same as never calibrating), then drops to 0.46 within about 10 to 30 answers.

- **Calibration works.** With no anchor, a question's difficulty gets close to the truth within a few dozen answers. By 300+ answers it matches it (0.4222 against 0.4221).
- **The bug.** The "anchor" keeps the difficulty scale tied to the teacher's levels: the mean shift from those levels stays zero. The old code applied it only to questions updated that night.
  - A question updated alone was shifted straight back to its starting value.
  - Few questions update on any one night, so most of what calibration learned was erased every night.
- **The fix.** Anchor the whole calibrated bank. The scale stays tied to the teacher's levels, but each question keeps what it learned relative to the others.
  - "No anchor" scores 0.004 better on this test. That's likely because the test holds the other 80% of questions at their true values, which pins the scale for it.
  - In Funda every question is calibrated from the same students, and without an anchor the whole scale could drift.

## 7. Experiment 5: tuning the settings

Each tuning run picked settings on data it was then **not** scored on.

**IRT settings** (`tune_irt.py`): coordinate descent on each fold's training students, scored on its test students.

| Setting | Before | Chosen | Note |
|---|---|---|---|
| Starting uncertainty on a new skill (`irt_var0`) | 1.0 | **0.5** | every fold |
| Drift between answers (`irt_process_noise`) | 0.03 | **0.01** | 4 of 5 folds (one chose 0) |
| Weight on the student's overall ability (`irt_learner_prior_shrink`) | 1.0 | 1.0 | unchanged |
| Evidence after a hint (`irt_hint_factor`) | 0.7 | 1.0 | **not adopted** (below) |

- Held-out log loss: **0.4291 → 0.4278**, a gain of 0.0013 with 95% interval [0.0011, 0.0015]. It is better in all 5 folds.
- The hint setting went to the edge of the search: it treats an answer after a hint as full evidence. That contradicts why 0.7 was chosen. DBE's hints may also differ from Funda's, so it stays at 0.7 until Funda's own answers confirm it.

**Calibration settings** (`tune_calib.py`): chosen on question folds 0–1, scored on folds 2–4, with the whole bank anchored.

| Setting | Before | Chosen |
|---|---|---|
| Starting uncertainty of a teacher-set difficulty (`item_var0`) | 1.0 | **4.0** |
| Answers before a question counts as calibrated (`min_n`) | 10 | **3** |
| Largest change in one night (`item_max_shift`) | 1.5 | **3.0** |

- Live log loss on new questions: **0.4258 → 0.4239** overall, and **0.4582 → 0.4470** in each question's first 100 answers.
- The pattern is to trust real answers sooner and further than the teacher's level. All three chosen values sit at the edge of the search, so the best may lie further out.

## 8. Experiment 6: mastery rules (run alongside; not part of this change)

The same data was used to compare 13 rules for "this student has mastered this skill". The core loop's rule (S2 Signal-Elo, cut 0.70) proves 44.6% of skill streams after a median of 5 answers. 86.0% of the next three answers after a proof are right, against 75.1% for students not yet proven at the same point.
- Two simple rules prove more students after fewer answers, with a similar false-proof rate but proofs that hold up slightly less (0.844–0.845):
  - "3 right in a row"
  - "3 clean answers on 3 different questions"
- A cut of 0.65 proves 52.7% with the same held-up rate as 0.70.

Mastery is unchanged by this work. The tables are in `experiments/kt_real_data/results/MASTERY.md` and `TUNE_MASTERY.md`; choosing the bar is a product call.

### Later mastery work on the same IRT scale (not adopted; not part of the question-picking decision)

Three follow-up studies were run after the change above. They are in `experiments/kt_real_data/results/` and were still uncommitted when this was written. Use them for the report only as "what we tried next", not as shipped behaviour.

**Mastery from how a student answers, not only right or wrong** (`MASTERY_SIGNALS.md`). The core loop's mastery score also uses hints, time taken, question difficulty and repeated misses. Turning them all off proves many more skills (64.8% of streams instead of 44.6%) but the proofs hold up less (0.847 against 0.860 of the next three answers right). So these signals make a proof stricter and more trustworthy, not just rarer.

**B1PL, a Bayesian 1PL mastery rule on the same IRT scale** (`BAYES1PL.md`). It declares mastery when the model is at least 80% sure the student's ability clears the bar, using every answer signal. It is the same IRT idea that picks questions, so one model would serve both jobs.

| Rule | Skills proven (of streams with 4+ answers) | Median answers to proof | Next three right after proof | Proofs likely false |
|---|---|---|---|---|
| Core loop today (S2, bar 0.75) | 44.6% | 5 | 0.860 | 7.6% |
| B1PL, 80% sure | 35.2% | 3 | 0.898 | 3.5% |
| B1PL, 90% sure | 23.5% | 4 | 0.897 | 3.1% |

B1PL proves fewer skills but is more often right when it does, and it needs fewer answers at the 80% setting. On a brand-new bank with no calibrated difficulty (authored levels only), coverage falls to 20.9% at 80% sure and 8.3% at 90%. The choice between the rules is open and is the product lead's call.

**Two checks that did not give a usable result.**
- **An independent final exam** (`FORGET_SE.md`, 186 students). Quiz scores barely predict the exam here (r = 0.08), and every score ranks the exam result at AUC 0.55 to 0.57, near chance. Every rule, including "completed the quizzes", scores about the same, so **this data must not be cited as proof that any mastery rule works or that one is better**.
- **An "Advanced" level** (`LEVELS.md`). DBE skills have a median of 2 questions, so the hardest third of a skill is usually one question and Advanced cannot be told apart from Proven. It needs data with many graded questions per skill.

## 9. What changed in the code

| File | Change |
|---|---|
| `core.py` | Every question (practice, confirm, review, second check) is picked by IRT's predicted chance. Removed the switch rule and the LKT prediction. A skill saved in the old LKT stage moves to IRT on its next question. |
| `models.py` | Removed LKT (features, prediction, fit). IRT and the learner prior are unchanged. Answer counts are kept as plain statistics, because saved state carries them. |
| `config.py` | `irt_var0` 0.5 and `irt_process_noise` 0.01. Removed the switch, LKT-refit and gate settings. Engine version 1.1. |
| `items.py` | `calibrate_bank` anchors the whole calibrated bank. `item_var0` 4.0, `min_n` 3, `item_max_shift` 3.0. |
| `nightly.py` | Two jobs: `calibrate_items` and `refit_fsrs`. Removed `refit_lkt` and `gate`. |
| `store.py`, `engine.py` | No LKT weights or gate versions are loaded or recorded. |
| `schema.sql` | New databases have no LKT tables or columns. On older databases the LKT columns of `cl_answer_log` lose NOT NULL and are kept, so old rows stay readable and nothing is deleted. `cl_lkt_params` and `cl_gate` are left unused. |
| `data/lkt_weights.json` | Removed. A copy now lives with the study that scored it (`experiments/kt_real_data/data/`). |
| `sim.py`, `README.md`, tests | Brought in line. New tests cover: IRT picks from the first answer; an old LKT-stage skill moves to IRT; a lone calibration update is not reset to its seed; the tuned settings; an old database migrates. |

**Checked on the same data, using the changed code itself** (`experiments/kt_real_data/verify_core.py`):

| Check | As shipped | Core loop now | True difficulty |
|---|---|---|---|
| Next-answer log loss (5-fold CV) | 0.4291 | **0.4278** (−0.0013 [−0.0015, −0.0010]) | |
| New questions, live log loss | 0.4747 | **0.4398** | 0.4292 |
| New questions, first 100 answers each | 0.4781 | **0.4589** | 0.4374 |

**The simulated cohort**: 300 simulated learners on the KG bank for 30 days, 200 scored; `results/SIM.md`. It was re-run with the IRT-only engine.

| | LKT opener (before) | IRT only (now) |
|---|---|---|
| False proofs [95% CI] | 2.7% [1.2, 4.5] | 2.1% [0.6, 4.1] |
| Masters caught | 89.5% | 90.3% |
| Questions to proof, median | 6 | 7 |
| Reviews per proven skill | 5.92 | 5.26 |
| Lapses | 170 | 35 |
| Items calibrated at end | 504 | 810 |
| Practice questions picked by IRT | 0% | 100% |

- Proof quality is the same within noise.
- Lapses fall sharply. Reviews are aimed at a 90% chance, so the likely reason is that IRT's chances are closer to the truth than LKT's, and fewer reviews are too hard.
- More questions reach calibration (810 against 504). Two changes cause that, so the simulation can't separate them: the anchor no longer undoes lone updates, and a question now counts as calibrated after 3 answers instead of 10.
- For reference, the earlier prototype loop (`experiments/core_loop`, a separate run in `results/SIM.md`) had 2.0% false proofs, 89.8% masters caught, 74 lapses and 262 items calibrated. The new loop's 35 lapses is lower than both versions.
- In the old run the gate never stayed open, so that version ran on LKT alone.

**Tests.** All 447 core-loop and study tests pass, including the Postgres and planner tests. 2 are skipped: the simulator smoke test (its learner model is not vendored in this folder; the full cohort above was run with it), and a parity check against a planner module that isn't vendored.

## 10. How it gets better with Funda's own students

1. **Day one.** A question's difficulty is its authored 1–10 level (set by a teacher or Funda's AI). A student's ability on a new skill starts from their ability on the skills they have done. On a student's very first skill, it starts at the average.
2. **Every answer.** The student's ability on the skill moves and its uncertainty shrinks. Hinted answers count for less (0.7 per hint), and fast guesses count for nothing. The next question is the one closest to a 70% chance under the updated ability. Among those close to 70%, the question with the fewest answers comes first, which speeds up calibration.
3. **Every night (03:00 IST).** `calibrate_items` takes the day's unaided first tries on first sight. After 3 answers, a question's difficulty is updated from them, using each student's ability and uncertainty at the time. The whole calibrated bank is then anchored to its authored levels, and a numbered new version is adopted.
4. **What improves.** As difficulties move from the teacher's guess towards the truth, IRT's predicted chances become accurate, so the 70% target is hit more reliably. On DBE-KT22 that took live log loss on new questions from 0.545 (never calibrated) to 0.4398, close to the 0.4292 of knowing the true difficulty.

**Not automatic yet.** The IRT settings (0.5 and 0.01) and the calibration settings come from one course. Nothing re-tunes them nightly the way `refit_fsrs` re-tunes FSRS-7. Once Funda has a few thousand first tries, re-running `tune_irt.py` and `tune_calib.py` on them, or adding a guarded nightly job like `refit_fsrs`, is the next step.

## 11. Limits

- One course, one university, multiple-choice questions only, and no answer reveals. Funda's banks will mix formats.
- The gaps are real but modest: 0.011 is about a 2.5% better log loss. The larger gain is calibration (0.4747 → 0.4398).
- The calibration test keeps 80% of questions at their true difficulty. In Funda every question starts uncalibrated, so the early weeks will be closer to the "never calibrated" row until answers come in.
- The simulated cohort (`README.md`, `results/SIM.md`) uses simulated learners, not real ones. Its learner model lives in `experiments/prototype_2`.
- The 5 Dec decision table (LKT then IRT) rested on XES3G5M, which is primary-school maths. This change replaces it on the strength of university data that matches Funda's use better.
- **One real dataset decides this.** An earlier, smaller comparison of Rasch (the same family as 1PL IRT) against Fast-K on ASSISTments data, and a simulated routing test, found them level within noise (`experiments/knowledge_tracing_study/results_rasch_fastk_*.json`). That fits the choice of IRT over Fast-K here: they predict equally well, and IRT adds an uncertainty estimate. It is not independent evidence that IRT beats LKT.
- **The 0.0013 tuning gain is small.** It is better in every fold, but it is a tuning gain on one course, not a reason to expect the same settings to be best elsewhere (see section 10, "Not automatic yet").
- **Day one is weak for every model.** With only authored difficulties, all core models are about as good as a flat guess (0.5392 against 0.5395). The advantage shown above appears once difficulties are calibrated and the student has history.

## 12. Re-run

```
.venv/bin/python -m experiments.kt_real_data.predict --workers 6        # experiments 1-2
.venv/bin/python -m experiments.kt_real_data.step4 --workers 6          # experiments 3-4
.venv/bin/python -m experiments.kt_real_data.tune_irt                   # experiment 5, IRT
.venv/bin/python -m experiments.kt_real_data.tune_calib                 # experiment 5, calibration
.venv/bin/python -m experiments.kt_real_data.mastery_rules --workers 5  # experiment 6
.venv/bin/python -m experiments.kt_real_data.verify_core                # the changed code on the same data
PYTHONPATH=. .venv/bin/python -c 'import sys; from experiments.prototype_2.simulated_learner_suite_4x import learner_model as m; from experiments.core_loop_final import sim; sim.lm = m; sys.exit(sim.main([]))'  # simulated cohort
DATABASE_URL=postgresql://funda:funda@127.0.0.1:5434/funda .venv/bin/python -m pytest -q experiments/core_loop_final experiments/kt_real_data
```

The dataset zip is read from `~/Downloads/Data4FSRS/` and is not in the repository. The study pins the settings it first scored in `experiments/kt_real_data/shipped.py`, so its tables re-run unchanged.
