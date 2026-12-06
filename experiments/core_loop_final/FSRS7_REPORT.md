# Why Funda's spaced reviews run on FSRS-7

Decided 6 Dec 2026: spaced reviews in the core loop use FSRS-7 (the official version), fed every answer, same-day ones included, starting from the standard FSRS-7 weights. A nightly auto-tuner refits the weights on Funda's own review logs and adopts them only when three checks pass. The tuning runs once a night as a batch, started by the server itself after 03:00 India time. FSRS-6 has been removed from the core loop.

Every test behind the decision is below with its numbers. Section 7 explains how the weights will update once Funda's own students use it. The full study, with code and generated tables, is in [`experiments/fsrs_real_data/`](../fsrs_real_data/README.md).

## The decision at a glance

| Choice | What we picked | Main evidence |
|---|---|---|
| Memory model | FSRS-7 | Beats FSRS-6 by 0.031 to 0.038 log loss with standard and tuned weights, in both splits, with error bars well clear of zero (section 4) |
| Which FSRS-7 code | The official version (fsrs-rs, ported line by line) | Matches the official golden test values to 1e-11; scores the same as our first version to within 0.0004 (section 4.3) |
| Same-day answers | Fed to the model | Better in every test: −0.018 to −0.021 log loss with standard weights, all 5 folds (section 4) |
| Starting weights | The standard FSRS-7 weights | Weights tuned on the public data switch forgetting off, because that data shows almost none (section 5) |
| Later weights | Tuned nightly on Funda's own logs, behind three checks | The tuner refused the public-data weights without anyone stepping in (section 7) |
| Our old review ladder | Dropped | The worst model in every test, worse even than a flat guess (section 4) |

## 1. The question

Funda brings back a skill a student has proven, just before they are likely to forget it. That needs a memory model: given a student's history on a skill, how likely are they to get it right today? We compared:

1. Our review ladder: fixed review steps (`engine/review.py`).
2. FSRS-6: the 21-weight model the core loop used until now.
3. FSRS-7: the 34-weight successor, released in fsrs-rs v7.0.0 (Nov 2026). It keeps two memory traces (short- and long-term) and counts time in fractional days, so answers on the same day carry information.

### What these models are, in plain words

- **A memory model** predicts, for one student and one skill, the chance they still remember it now, from the history of their answers on it. Funda asks a review question when that chance falls to 90%.
- **FSRS** (Free Spaced Repetition Scheduler) is the open-source memory model behind Anki's scheduler. It keeps a few numbers per card, chiefly *stability* (how slowly the memory fades) and *difficulty*, and updates them after each graded answer. Its standard weights were fitted by the FSRS authors on large collections of Anki flashcard reviews.
- **FSRS-6 vs FSRS-7.** FSRS-6 keeps one stability per card and counts time in whole days. It handles repeat answers on the same day with a small add-on rule, and our old engine skipped them altogether. FSRS-7 keeps two, a fast-fading short-term memory and a slow-fading long-term one, and blends two forgetting curves. It counts time in fractions of a day.
- **Same-day answers.** Say a student answers four questions on recursion on Monday (right, wrong, right, right) and one more on Thursday. Without same-day answers, the model only sees Monday's first answer. With them, it sees all four, including the slip and the recovery. Either way, what we score is the prediction for Thursday.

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

## 6. What was built (the code)

| Part | File | What it does |
|---|---|---|
| FSRS-7 model | `fsrs7.py` | The official FSRS-7, in pure Python. Gives recall at any time, the memory state after a history, and the next due date at 90% target recall (always on a later day). Refuses old 21-weight FSRS-6 sets. |
| Card | `reviews.py` | Every graded answer is kept, same-day ones included. Grades and two-strike rules are unchanged. |
| Auto-tuner | `fsrs7_tune.py` | Fits the 31 weights our grades can move, on Funda's review logs. Holds out 25% of learners by a hash of their id. |
| Nightly job | `nightly.py refit_fsrs`, `run_if_due` | Runs the tuner and adopts new weights as a new numbered version only when every check passes. `run_if_due` runs the whole nightly batch once per night. |
| Scheduler | `scheduler.py`, `router.py` | Each request checks, at most every 15 minutes per server process, whether tonight's batch is due, and if so starts it in the background. A Postgres lock and a marker row make it run exactly once a night across all processes. Cron can run `nightly --if-due` instead. |
| Storage | `store.py`, `schema.sql` | Weights are versioned as before. A database that still holds FSRS-6 weights switches to the FSRS-7 defaults on the next start; the old row stays as history. |
| Settings | `config.py` | `fsrs_min_reviews` 1,000; `fsrs_held_out_share` 0.25; `fsrs_margin` 0.002; `fsrs_min_forgetting` 0.05; `nightly_hour` 3; `nightly_tz` Asia/Kolkata |

### Same-day slips

FSRS-7 treats every wrong answer as a lapse, including one on the same day as a right answer.
- A card with weeks of good reviews has its next review about 150 days out. One wrong answer brings it to 1 day.
- Right answers later in the same session push that back to about 2 days.

In the core loop, a proven skill gets one review question a day, plus one confirm question only if that review was wrong. So a same-day slip mostly happens as "review wrong, then confirm right", which ends at about 2 days.

`tests/test_fsrs7.py` pins this behaviour, so any change to it has to be deliberate.

## 7. How the weights update from Funda's own students

Funda starts every student on the standard FSRS-7 weights. From then on the weights are relearnt from our own students' answers, once a night, and a new set goes live only when it is better and still sensible.

### Step by step

1. **Every answer is recorded.** While a skill is proven, each answer is graded (Again, Hard or Good) and appended with its time to that student's card for the skill (`cl_skill_state.card`). The answer log also records the grade and which weight version was live (`cl_answer_log.fsrs_grade`, `fsrs_version`), so every scheduling decision can be traced to its weights.
2. **Once a night, the batch starts.** After 03:00 India time, the first request to the server starts the nightly batch in the background. A Postgres lock and a "ran tonight" record make sure it runs once, even with several servers. If nobody uses the app at night, it runs on the first request after 03:00. Students never wait for it.
3. **The tuner counts reviews.** A review is the first answer on a skill on a later day than the card's previous answer. Until all students together have 1,000 reviews, the tuner stops here and the standard weights stay.
4. **Students are split.** A hash of each student's id puts 75% in a fit group and 25% in a held-out group. The split is stable night to night, and no student is in both.
5. **The weights are fitted on the fit group.**
   - All of each card's answers are replayed, same-day ones included, and the model is scored on the reviews.
   - The fitting method is coordinate descent: each weight is nudged up and down in steps of 50%, then 25%, then 10%, keeping any change that improves the score. It starts from the weights live now.
   - A prior gently pulls every weight towards the standard FSRS-7 value. With little data, weights stay near the standard; as data grows, the data wins.
   - Every weight stays inside the official FSRS-7 bounds. 31 of the 34 weights are fitted; the other 3 only matter for an "Easy" grade, which our grading never gives.
6. **The new weights are checked on the held-out group.** All three checks must pass:
   1. at least 1,000 reviews;
   2. better than the weights live now, by at least 0.002 in log loss, so a new version is a real improvement and not noise;
   3. still forgets: after one Good answer, predicted recall at 30 days must be at least 0.05 below recall at 1 day. The standard weights give 0.124.
7. **If any check fails,** nothing changes. The result and the reason are logged (`cl_job_run`), and the tuner tries again the next night with more data.
8. **If all pass,** the new weights are saved as the next numbered version (`cl_fsrs_params`) and the old version is switched off but kept. The version records its held-out scores, the check results, how much the curve forgets, which weights hit a bound, and how many reviews it was fitted on.
9. **Students get the new weights from their next request.** Each request loads the active version when it starts, so no request mixes two versions. A card stores only its answer history, so every existing card's due date and recall are recomputed under the new weights straight away, not just new answers.

Each night repeats from step 2 with more data. A later fit starts from the live weights but is still pulled towards the standard ones, so the weights can't drift away a little more each night.

The nightly batch also runs the other learning jobs (question difficulty, the knowledge-tracing model and its gate), each in its own database transaction, so a failure in one doesn't undo the others. It can also be run from cron (`python -m experiments.core_loop_final.nightly --if-due`) or the backend's job queue. Both share the same once-a-night record.

### Why there's no flat-guess check

The tuner also reports whether the fit beats a flat guess, but that doesn't block adoption. Check 2 already compares the fit with the live weights, so a flat-guess check could only block a fit that beats the live weights while both lose to the flat guess. Refusing it would keep the worse of the two. The standard FSRS-7 weights lost to the flat guess on DBE-KT22 (0.5687 vs 0.5442), so this case is realistic. The flat-guess number stays in the report as a warning sign that the model isn't learning much from histories.

### The checks, tried on the public data

We ran the tuner on DBE-KT22. The tuned weights beat the current weights (0.513 vs 0.544) and the flat guess (0.519) on held-out students. But their curve forgets only 0.023 in a month, so the tuner refused them, and four weights sat at their bounds (24, 25, 26, 29). Check 3 caught the problem from section 5 without any help.

## 8. Checks that pass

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
- The nightly batch runs once per night after 03:00 India time, a second server waits instead of running it again, and the same holds on real Postgres.
- The tuner:
  - It skips when there is too little data.
  - On simulated learners who forget faster than the defaults assume, it improves on held-out learners and reports all three checks.
  - On logs with no forgetting, it refuses.

On the committed branch, 118 core-loop and study tests pass, including the Postgres tests against a real database. Two are skipped because they compare with an older experiment folder (`experiments/core_loop`) that is not committed.

## 9. Limits

- One public dataset, one course, one subject. Its students show little forgetting, so it ranks the models but can't tell us how fast our students forget. The tuner will, once real logs reach 1,000 reviews.
- Grades come from our rule (hints and slow answers), not from students rating themselves.
- The tuner is coordinate descent with a prior, as before, not the gradient descent the FSRS authors use. Our tests show it recovers faster forgetting from simulated logs, and it runs in about 15 seconds on 12,000 reviews.
- There is no admin command to switch back to an older weight version. Old versions are kept in `cl_fsrs_params`, so it can be done by hand in the database.
- The same-day test scored later-day reviews only. How well FSRS-7 predicts the next answer within a session was not tested, so the loop does not use those predictions to pick questions.

## 10. Sources

- FSRS-7 official code: open-spaced-repetition/fsrs-rs v7.0.0 (BSD-3-Clause), pull request #426.
- Haskell transcription with golden vectors: kutyel/haskell-fsrs (MIT).
- Data: DBE-KT22, arXiv 2208.12651.
- Full study, code and generated tables: [`experiments/fsrs_real_data/README.md`](../fsrs_real_data/README.md), [`results/RESULTS.md`](../fsrs_real_data/results/RESULTS.md), [`results/DIAGNOSTICS.md`](../fsrs_real_data/results/DIAGNOSTICS.md).
