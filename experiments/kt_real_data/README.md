# The core loop's learner models on real student data (DBE-KT22)

This folder tests the core loop's next-answer models, mastery rule, LKT→IRT switch and difficulty calibration against real student answers. It is a test bench only: nothing here is imported by `experiments/core_loop_final`. The core-loop code it scores is imported unchanged, so the numbers describe the code as it is.

Results tables: [results/PREDICT.md](results/PREDICT.md) (steps 1–2), [results/MASTERY.md](results/MASTERY.md) (step 3), [results/STEP4.md](results/STEP4.md) (step 4). The JSON files beside them hold the same numbers.

## 1. The dataset and why this one

DBE-KT22 comes from a university databases course: students answering multiple-choice practice questions, each tagged with skills, with hints, time taken and authored difficulty (1–3). It matches Funda's use: undergraduates, a course's question bank, first tries, hints and a difficulty a teacher (or Funda's AI) set before any answers came in.

- The CSV zip is read in place from `~/Downloads/Data4FSRS/` (`data.DEFAULT_ZIP`). Its licence forbids redistribution, so no raw row, student id or per-answer output enters the repo; `results/` holds aggregates only.
- Cleaning, the same as `experiments/fsrs_real_data`:
  - 3,564 hidden staff and test rows are dropped.
  - Only first tries are kept, which drops 351 repeat (student, question) attempts.
  - 158,038 answers from 1,261 students remain, on 212 questions.
- Authored difficulty 1/2/3 becomes 3 / 5.5 / 8 on Funda's 1–10 scale, then `items.to_b`. The guess floor is `items.guess_floor("mcq", options)`.
- 140 of the 212 questions carry two or more skills, so the replay has 299,566 (answer × skill) events in 73,059 (student, skill) streams. The median stream has 2 answers, and the overall first-try accuracy is 0.770.
- Data sha256 `8aaeb560…e567`.

## 2. Method

- Every model predicts each answer before it sees it, per (student, skill), in time order.
- Evaluation uses two splits:
  - **5-fold CV grouped by student** (seed 20261206). Pooled out-of-fold.
  - **A year split**: 2019–20 students train, 2021–22 students test.
- Metrics are log loss (the main one), Brier, AUC and ECE. Differences carry a paired bootstrap over students (2,000 draws).
- Question difficulty "cal" is a 1PL fit on the training students only. "seed" is the authored difficulty alone, which is all Funda has on day one.
- **Multi-skill answers.** The core loop gives each question one skill (`core.apply_answer` refuses otherwise). Here, every skill of an answer is predicted before the learner-wide state learns that answer, and the learner-wide state (LKT's global counts, IRT's learner prior) learns it once.
  - An earlier run updated that state after each skill event. A question's second skill was then predicted after the model had seen the answer.
  - That leak made the shipped LKT look 0.018 nats better and the refitted LKT 0.021 better. It also put LKT first.
  - Step 4B measures it, and `tests/test_kt_real_data.py` pins the fix. Every table in `results/` is leak-free.

## 3. Code reused, and what is new

- `experiments/core_loop_final/models.py` is run with its own `LoopConfig` and update order:
  - shipped LKT (pooled XES3G5M weights)
  - learner-prior IRT
  - the switch
- `experiments/knowledge_tracing_study/xes3g5m_coldstart/models.py`:
  - item-only
  - Fast-K, with and without a learner prior
  - Laplace and grid 1PL, with and without a learner prior
  - BKT
  - PFA and LKT as pooled logistic models, refitted here
- `experiments/knowledge_tracing_study/proof_gates_v2`: the S1–S4 mastery scores and the four certification gates.
- `experiments/core_loop_final/mastery.py`: the core loop's mastery score.
- `experiments/core_loop_final/items.py`: `calibrate_bank`, `item_update` and `anchor`.
- New here: the loader (`data.py`), metrics (`metrics.py`), a vectorised BKT fit (the old grid search is too slow at this size), the replays, and the step 3 and 4 harnesses.

## 4. Step 1: next-answer prediction

5-fold CV, pooled. The year split gives the same picture: the learner-aware models beat the shipped LKT by 0.008–0.011 there too. Full table: [results/PREDICT.md](results/PREDICT.md).

| model | CV log loss | AUC | ECE | vs shipped LKT [95% CI] |
|---|---|---|---|---|
| Fast-K from the learner's ability | 0.4285 | 0.803 | 0.006 | −0.0116 [−0.0129, −0.0104] |
| 1PL grid, learner prior | 0.4287 | 0.804 | 0.017 | −0.0114 |
| **core loop IRT** (learner prior) | 0.4291 | 0.804 | 0.017 | −0.0111 [−0.0125, −0.0097] |
| LKT refitted on DBE | 0.4306 | 0.800 | 0.006 | −0.0096 [−0.0105, −0.0086] |
| Fast-K, PFA, 1PL with no learner prior | 0.438–0.439 | 0.79 | | −0.001 to −0.002 |
| **core loop LKT, shipped weights** | 0.4402 | 0.796 | 0.032 | 0 |
| core loop switch (LKT, then IRT) | 0.4402 | 0.796 | 0.032 | 0.0000 |
| question difficulty only | 0.4443 | 0.783 | | |
| BKT (pooled fit) | 0.5279 | 0.605 | | |
| flat pass rate | 0.5395 | 0.493 | | |

- Starting a new skill from what is already known about the learner is what matters.
  - Every model that does so sits in a tight group at 0.4285–0.4306.
  - Every model that starts each skill cold sits at 0.438–0.439.
- The core loop's IRT is in the top group, statistically tied with Fast-K-from-learner and the grid 1PL.
- The shipped LKT is the worst of the learner-aware models, and its probabilities are the least calibrated (ECE 0.032).
- BKT is close to flat. Its pooled fit has learn rate 0.02 and guess 0.60, so it barely moves with streams this short.

## 5. Step 2: do the shipped XES3G5M LKT weights transfer?

Partly.
- Refitting the same nine LKT features on DBE gains 0.0096 nats (CI [−0.0105, −0.0086], year split −0.0080) and fixes calibration (ECE 0.032 → 0.006).
- The refitted LKT still loses to the core IRT by 0.0015.
- The shipped weights have a higher intercept (−0.26 against −0.91 refitted) and lean on the per-skill record (skill trace 0.28 against 0.06). Refitted on DBE, almost all the weight goes to difficulty and the learner's overall record.

Day one, with only authored difficulty:

| model | CV log loss |
|---|---|
| LKT refitted, authored difficulty | 0.4973 |
| core IRT, authored difficulty | 0.5392 |
| flat | 0.5395 |
| shipped LKT, authored difficulty | 0.5403 |

- With authored difficulty only, the core models are no better than a flat guess. The authored difficulty is coarse (three levels) and correlates 0.26 with the fitted difficulty.
- Calibration fixes this within the first few dozen answers per question (step 4C).

## 6. Step 3: mastery rules head to head

Each rule watches a (student, skill) stream and may prove the skill once. The measures, all pooled over the 5 folds' test students:

- **Held up** is the share of the next 3 answers on that skill that are right after the proof.
- **Unproven at same point** is the same share for streams not yet proven at the same answer position.
- **Lift** is held up minus unproven. It separates "this rule picks students who know it" from "students get better with practice anyway".
- **Coverage** is the share of streams with 4+ answers that get proven.

| rule | coverage | answers to proof (median) | held up | lift | likely false |
|---|---|---|---|---|---|
| Elo on clean answers only, threshold 1.5 | 6.7% | 15 | 0.852 | +0.148 | 6.1% |
| 3 right in a row | 75.6% | 3 | 0.844 | +0.129 | 7.9% |
| S2 Signal-Elo, cut 0.80 | 6.3% | 10 | 0.836 | +0.120 | 8.5% |
| S2 Signal-Elo, proof_gates_v2 defaults | 39.1% | 5 | 0.869 | +0.118 | 6.9% |
| S4 Signal-Grid | 38.3% | 4 | 0.870 | +0.113 | 6.3% |
| **core loop: S2 Signal-Elo, cut 0.70** | 44.6% | 5 | 0.860 | +0.110 | 7.6% |
| S1 Signal-Beta | 23.6% | 6 | 0.883 | +0.106 | 5.5% |
| BKT P(known) ≥ 0.95 | 23.7% | 7 | 0.855 | +0.080 | 6.8% |

The full 13-rule table is in [results/MASTERY.md](results/MASTERY.md). "Likely false" is a proof followed by under 50% right on the next 3.

- Every rule proves students who then do better than unproven peers at the same point: lift +0.08 to +0.15.
- The core loop's rule sits mid-pack on lift (+0.110). It proves 44.6% of streams after a median of 5 answers, and its proofs hold up at 0.860.
- Two simple rules beat the core rule on both lift and coverage:
  - "3 right in a row" and "3 of the last 3 clean answers right on 3 different questions" prove 75% of streams after a median of 3 answers, with lift +0.125–0.129.
  - Their proofs hold up a little less (0.844 against 0.860) because they come earlier, when everyone is weaker. Their false-proof rate is about the same (7.8–7.9% against 7.6%).
- Proof-only Elo and the 0.80 cut have more lift but prove under 7% of streams.
- The later-day check (the first answer on a later day) is noisy at these counts and ranks the rules differently. Treat it as a hint only.

## 7. Step 4: the LKT→IRT switch and difficulty calibration

### A. The switch never fires on this data

The switch rule needs belief variance ≤ 0.50 and 4+ clean right answers in the skill. It fired on 14 of 299,566 answers.

- Belief variance starts at 1.0 and is still about 0.80 after 10 answers in a skill. Each MCQ answer carries little information, because the guess floor is 0.25 and the process noise is 0.03 per answer, so 0.50 is out of reach.
- Relaxing it doesn't help:
  - At var ≤ 0.6 it switches 1.9% of answers. IRT is slightly better there: 0.486 against LKT's 0.492.
  - At var ≤ 0.7 or 0.8 it switches 8–22% of answers, and IRT is worse than LKT on those answers: 0.46–0.48 against 0.45–0.47.
- The switch rule only adds value if LKT is better early and IRT is better late. On DBE, IRT is better from the start (step 1).

### B. Multi-skill answers: leak and double counting

| model | leak (old replay) | deferred, once per skill | once per answer (used) |
|---|---|---|---|
| shipped LKT | 0.4224 | 0.4432 | 0.4402 |
| core IRT | 0.4280 | 0.4296 | 0.4291 |
| LKT refitted | 0.4101 | 0.4309 | 0.4306 |

- Almost all of the gap between the old replay and the leak-free ones is the leak.
- Counting a multi-skill answer once per skill rather than once per answer moves the numbers by 0.003 at most.
- IRT uses the learner-wide state only to start a new skill, so the leak hardly touched it.

### C. Nightly calibration of new questions

Setup:
- In each of 5 folds, a random 20% of questions are treated as new.
- New questions start at the authored seed and are recalibrated each night with `items.calibrate_bank`. The night's answers feed in as `Answer(theta, var)`, taken from the learner's skill belief just before the answer.
- Other questions use the reference difficulty: 1PL on all answers.
- The tables report the log loss of the learner's IRT prediction on answers to new questions.

| variant | live difficulty | final RMSE vs reference | correlation |
|---|---|---|---|
| authored seed, never calibrated | 0.545 | 1.78 | 0.26 |
| **core `calibrate_bank`** (anchors each night's updated questions to their seeds) | 0.4747 | 1.40 | 0.59 |
| seeds shifted by the known questions' mean offset, same anchor | 0.4725 | 1.36 | 0.59 |
| anchor the whole calibrated bank to shifted seeds | 0.4378 | 0.38 | 0.98 |
| no anchor | **0.4342** | **0.28** | **0.99** |
| reference difficulty (upper bound) | 0.4295 | 0 | 1 |

- Calibration works. Without the anchor, a question's difficulty is close to the reference after a few dozen answers: 0.455 log loss at 10–29 answers, against 0.424 for the reference. By 300+ answers it matches the reference (0.4222 against 0.4221).
- **The core loop's anchor undoes most of it.**
  - `calibrate_bank` passes only the questions updated that night to `anchor`, which shifts them so their mean change from seed is zero.
  - When one question updates alone, it goes straight back to its seed.
  - Few questions update on any one night, so most of each night's learning is erased. The final difficulties correlate 0.59 with the reference, against 0.99 without the anchor.
  - The test `test_core_anchor_resets_a_lone_update_to_its_seed` pins this.
- The authored seeds also sit about 0.33 logits too hard on average, because DBE students get 77% right. Shifting the seeds fixes the mean but not the anchor problem.

## 8. What this suggests for the core loop

These are proposals for the tech lead. Nothing in `core_loop_final` was changed.

1. **Fix the anchor in `items.calibrate_bank`.**
   - Either drop it, or anchor over every calibrated question in the bank, not only tonight's.
   - Cost: one function and its test.
   - Gain on new questions: 0.4747 → 0.434–0.438.
2. **Use the learner-prior IRT for prediction from the first answer, and drop the LKT stage and the switch.**
   - On DBE, IRT is 0.011 nats better than the shipped LKT, better calibrated, and in the top group.
   - The switch never fires as configured.
   - This conflicts with the 5 Dec decision (LKT→IRT), which rested on XES3G5M, so it needs the tech lead's call.
   - The obvious alternative is to keep LKT but refit its weights on our own students nightly, as FSRS-7 does. That recovers most of the gap (0.4306) and keeps the switch design.
3. **Look again at the mastery rule.**
   - On DBE, the core S2 Signal-Elo rule at 0.70 is beaten on both lift and coverage by the structural 3-of-3 gate (3 clean right answers on 3 different questions).
   - The core rule's extra parts (hint and fast-guess signals, the confirm step) earn nothing measurable here, though DBE has no answer reveals to test the reveal path on.
   - Option: keep S2 for the mastery score students see, and certify with the structural gate.
   - Option: raise the cut to 0.80 for more lift (+0.120 against +0.110), at a large coverage cost (6.3% against 44.6%).

Limits:
- One course and one dataset, with multiple-choice questions only.
- Hints are counted, but there are no reveals.
- The mastery measures use next answers, not a later exam.
- Every learner in the calibration replay is replayed together in time order, so the learner beliefs themselves use some reference-difficulty questions.

## 9. Tuning the settings

Three tuning runs, one per part of the loop. Each picks settings on data it is then not scored on. The tables are in `results/TUNE_IRT.md`, `TUNE_CALIB.md` and `TUNE_MASTERY.md`.

**Core IRT** (`tune_irt.py`). Coordinate descent on the training students of each CV fold, scored on that fold's test students.
- Held-out log loss goes from 0.4291 to 0.4278: −0.0013 [−0.0015, −0.0011], better in all 5 folds.
- Every fold chose:
  - start variance 0.5 (default 1.0)
  - process noise 0.01 (0.03); one fold chose 0
  - learner-prior shrink 1.0 (unchanged)
  - hint factor 1.0 (0.7)
- A hint factor of 1.0 means an answer after a hint counts as full evidence here. That is the grid's edge and goes against the reason for 0.7 in config.py, so check it with our own students before changing it.
- The gain is small next to the 0.011 between IRT and the shipped LKT.

**Nightly calibration** (`tune_calib.py`). Settings are selected on question folds 0–1 and scored on folds 2–4.
- Both variants chose:
  - starting uncertainty 4.0 (default 1.0)
  - answers before a question counts as calibrated: 3 (default 10)
  - largest nightly shift 3.0 (default 1.5)
- Result for no anchor:
  - 0.4212 → 0.4190 overall
  - 0.4537 → 0.4410 in each question's first 100 answers
- Anchoring the whole bank is worse than no anchor at every setting.
- All three chosen values sit at the edge of the grid. Calibration should trust new answers sooner and further than the defaults do, and the best values may lie beyond the grid. No confidence interval was computed (3 question folds).

**Mastery thresholds** (`tune_mastery.py`). The core cut was swept from 0.60 to 0.85, alongside streaks, structural k-of-k and proof-only Elo; core cut 0.70 reproduces exactly.
- Lift alone rewards proving very early. At the second answer, the unproven comparison group is mostly students who just got one wrong. So streak-of-2 "wins" on lift (+0.158) while its proofs hold up worst (0.812) and its false-proof rate is the highest (9.4%).
- A fairer reading fixes a minimum held-up rate and then maximises coverage:

| minimum held up | best rule | coverage | held up | likely false |
|---|---|---|---|---|
| 0.89 | core cut 0.80 | 25.5% | 0.893 | 4.7% |
| 0.86 | core cut 0.65 | 52.7% | 0.860 | 7.9% |
| 0.84 | 3 right in a row (structural 3-of-3 is close: 74.6%, 0.845) | 75.6% | 0.844 | 7.9% |

- At the current bar of about 0.86, cut 0.65 proves more students than 0.70 with the same held-up rate.
- Choosing the bar is a product call: how sure must a proof be?

## 10. What happened next

These results were adopted in `experiments/core_loop_final` on 6 Dec 2026:
- IRT alone picks questions.
- The calibration anchor covers the whole calibrated bank.
- The tuned IRT and calibration settings are in use, except the hint factor.

The write-up for the report is [IRT_REPORT.md](../core_loop_final/IRT_REPORT.md).
- `shipped.py` pins the version this study first scored (LKT weights, switch thresholds, old settings, old anchor), so every table here re-runs unchanged.
- `verify_core.py` scores the changed core loop on the same data ([results/VERIFY_CORE.md](results/VERIFY_CORE.md)).

## 11. Re-run

```
.venv/bin/python -m experiments.kt_real_data.predict --workers 6        # steps 1-2, about 1 min
.venv/bin/python -m experiments.kt_real_data.mastery_rules --workers 5  # step 3, about 1 min
.venv/bin/python -m experiments.kt_real_data.step4 --workers 6          # step 4, under 1 min
.venv/bin/python -m experiments.kt_real_data.tune_irt                    # about 1 min
.venv/bin/python -m experiments.kt_real_data.tune_calib                  # about 3 min
.venv/bin/python -m experiments.kt_real_data.tune_mastery                # about 1 min
.venv/bin/python -m experiments.kt_real_data.verify_core                 # under 1 min
.venv/bin/python -m pytest -q experiments/kt_real_data/tests            # 7 tests; the loader test skips without the zip
```
