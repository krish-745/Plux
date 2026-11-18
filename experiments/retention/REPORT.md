# Retention and revision: what to build, tested on a simulator (tech-2, 2026-11-16)

Question: how do we give students timely revision? Options come from the retention-curve literature review (FSRS, SM-2, HLR, spacing inside a planner). Everything here is stand-alone: no app code, no network, nothing in `experiments/prototype_1` or `engine/` changed. It reuses only the T020 A2 scheduler classes (`experiments/t020/schedulers.py`, read-only).

Run (about 1 minute): `python3 -m experiments.retention.cohort_exps && python3 -m experiments.retention.planner_exps && python3 -m experiments.retention.summarize`. Tables: `out/results.md`. Tests: `python3 -m pytest experiments/retention`.

## What was tested

| ID | Question | File |
| --- | --- | --- |
| E1 | Ladder (shipped), SM-2, FSRS-6 defaults, FSRS with a scale fitted on a pilot (one number, and two numbers): recall kept against reviews spent | `cohort_exps.py` |
| E2 | Is the "bucket level" we would show honest? Scored against the hidden true recall on every card-day (the `bucket error` column) | `cohort_exps.py` |
| E3 | Revision in a weekly time budget on a prerequisite graph: share, order, gate, trigger, which scheduler | `planner_exps.py` |
| E4 | At equal review load, does FSRS beat the ladder? (desired-retention sweep) | `cohort_exps.py` |
| E5 | The hybrid: ladder first, fitted FSRS after enough real answers; guard on or off; 200, 500 or 1000 answers; one or two fitted numbers; a pilot from the wrong population | `cohort_exps.py` |

Forgetting is simulated four ways (exponential or power-law, with or without a spacing effect) and at three cohort speeds (twice as fast as FSRS defaults assume, as assumed, half as fast). 4-option answers (guess 0.25, slip 0.05). 5 seeds per cell for E1, E4, E5; 10 for E3.

## What the simulator supports

1. **Doing revision at all is the big effect.** A 10% reserved share lifts the exam mark 45 days after the term by 0.28 over no revision (all 120 paired runs); 20% by 0.29 and 40% by 0.30. Gains beyond a small share are tiny and a large share costs topics: 60% learns only about 48 of 60 topics. So the share is a floor, not a dial to push up. **Caveat:** spare minutes (the syllabus uses only about 64% of the budget) flow to revision in the final runs. My first run wasted them, and that made a 30 to 40% share look much better than it is; I corrected it after review.
2. **Prerequisites first beats the other orders.** `crit20` (prerequisites of the next topics first, then lowest bucket level) beats the same share ordered by lowest level by 0.019 (86 of 120 runs) and oldest-due-first by 0.036 (98 of 120).
3. **The soft or hard prerequisite gate adds about 0.002.** That is noise (61 of 120 runs). The gate is cheap and never blocks a student, but this simulator gives no reason to rate it high.
4. **Trigger threshold:** 0.85, 0.90 and 0.95 are the same as the scheduler's due date (a 3-day look-ahead decides); 0.80 is worse by 0.011 (37 of 120). At a 40% share the thresholds are also within noise.
5. **The ladder beats FSRS as the planner's scheduler** by 0.019 on the delayed exam (92 of 120). SM-2 is within 0.004.

## Scheduler and tuner results (E1, E4, E5), and what they do not show

- **The ladder buys more recall with more reviews.** At the strict bar (recall >= 0.85) the ladder keeps 99.9 to 100% of card-days at about 7.7 reviews per card. FSRS defaults keep 78 to 91% at about 5.1 to 6.5 reviews, 18 to 32% fewer. At the lenient bar (>= 0.70) FSRS defaults keep 95 to 99.9%. The bar matters: I moved it from 0.70 to 0.85 after a first look showed everything saturated at 0.70, and both are in `out/results.md`. At equal load (E4) the ladder still comes out ahead under these generators (speed 1.0: 1.00 against FSRS 0.90).
- **The ladder's bucket level is close to the hidden truth in this simulator** (RMSE 0.013 to 0.021 on every card-day, against 0.045 to 0.088 for FSRS defaults and 0.020 to 0.037 for SM-2). My first version of this check was circular: on ladder-driven logs every review lands on its rung, so the bucket level is the constant 0.9 and the score only measured the base pass rate. The card-day check replaces it. It still depends on my generator, where the true stability roughly follows the ladder.
- **What was fitted is a one-scale or two-scale tuner, not full FSRS.** Neither fit helped: the frozen pilot fits keep less recall than FSRS defaults (0.69 to 0.77 at the strict bar), and adding the growth multiplier changed little (0.71 to 0.80). The fit landed on the edge of the search grid in 25% of one-scale pilot runs, 58% of two-scale ones, and in 17 to 63% of hybrid refits, so those fits are not trustworthy. Cause not established: I suspected that ladder-driven logs only cover short gaps, but logs with gaps spread from 1 to 60 days showed the same small loss spread (see E6). Log loss on such data does not certify a schedule either. Fitting all FSRS weights is not tested; I make no claim about it.
- **The hybrid costs recall, even guarded, when the fit is small.** `hybrid_200` guarded loses 4 to 7 points at the strict bar; `hybrid_500` loses 3 to 6; `hybrid_200_noguard` loses 9 to 11. `hybrid_1000` ties the ladder, but its fitted scale went live in only 27 of 60 runs and only late in the 120 days, so the tie says the guard held, not that 1,000 answers is a good threshold. A stale or wrongly-sourced pilot is the worst arm (0.68 to 0.76).

## E6: the engine's own pooled FSRS-6, per-student scale and topic features (`e6_personal.py`)

Run with the project venv: `.venv/bin/python -m experiments.retention.e6_personal`; tables in `out/e6.md` and `out/e6_schedule.md`. Students differ by speed and by a topic difficulty and a faded-prerequisite feature the app can see. Reviews follow the ladder, but students are not on time: each review lands at the ladder gap times a lognormal factor (sd 0.6, at least a day). That lateness is an assumption I added; without it every review lands exactly on its due date, the ladder's bucket level is a constant 0.9 and its score only measures the base pass rate (my first run of E6 did exactly that, and the advisor review caught it). Because of that, the table also carries the best constant guess.

**Prediction** (held-out log loss after day 60, lower is better, mean of 3 seeds; `guard` = how often `adopt_if_better` said yes):

| students in pool | answers in pool | best constant | ladder | FSRS defaults | pooled FSRS | + per-student | + topic features | guard |
|---|---|---|---|---|---|---|---|---|
| 4 | 244 | 0.3280 | 0.3226 | 0.3254 | 0.3242 | 0.3244 | 0.3258 | 0/3 |
| 12 | 739 | 0.3280 | 0.3226 | 0.3254 | 0.3232 | 0.3235 | 0.3250 | 0/3 |
| 30 | 1,796 | 0.3280 | 0.3226 | 0.3254 | 0.3206 | 0.3208 | 0.3217 | 0/3 |
| 80 | 4,804 | 0.3280 | 0.3226 | 0.3254 | 0.3197 | 0.3199 | 0.3199 | 1/3 |

Everything sits within 0.008 nats of the best constant guess: the signal per answer is tiny. Pooled FSRS improves with data and overtakes the ladder's bucket level between about 750 and 1,800 answers; with 4,800 it is ahead by 0.003, and the guard says yes in 1 of 3 runs. The per-student scale and the topic features add nothing here (equal or slightly worse), although the simulator built both effects into the hidden memory.

**Scheduling** (`e6_schedule.md`): prediction does not prove a schedule, so the engine's FSRS (defaults, and weights fitted on a pilot cohort) also drove the cohort, scored against the hidden recall (mean of 4 shapes x 3 seeds):

| speed | arm | reviews/card | ret85 | mean recall |
|---|---|---|---|---|
| 0.5 | ladder | 7.92 | 0.999 | 0.956 |
| 0.5 | fsrs_default | 6.43 | 0.782 | 0.905 |
| 0.5 | fsrs_pooled | 7.18 | 0.881 | 0.928 |
| 1.0 | ladder | 7.66 | 1.000 | 0.962 |
| 1.0 | fsrs_default | 5.67 | 0.832 | 0.918 |
| 1.0 | fsrs_pooled | 5.83 | 0.812 | 0.904 |
| 2.0 | ladder | 7.49 | 1.000 | 0.968 |
| 2.0 | fsrs_default | 4.93 | 0.912 | 0.933 |
| 2.0 | fsrs_pooled | 4.31 | 0.762 | 0.893 |

The pooled fit helps the fast-forgetting cohort (0.78 to 0.88 at about 12% more reviews) and hurts the slow one (0.91 to 0.76 with 13% fewer reviews). It never matches the ladder's recall. Steps 3 and 4 are built and tested for correctness; as schedulers they have not beaten the ladder.

Two earlier versions of the fit were wrong and were fixed: the pull toward the default weights was far too strong (it learned nothing), and each weight could move only about 2x because it took one step per size. Both are corrected in the results above.

**On the cause** I gave earlier ("the ladder only logs short gaps, so long-gap behaviour is invisible"): it is not established. A test with gaps spread from 1 to 60 days showed the same small loss spread as ladder-timed logs. What the data does show is that the per-answer signal is small, so fits are noisy and need thousands of answers.

## Limits

- The simulator is mine. T020 §2.4 found the ladder wins only once a spacing effect exists; sim-1 had none, so more reviews always looked better. Here the ladder also leads on the two flat shapes, but with more reviews, so that is the load effect, not a new result. T020 and this report share an author and a style of generator, so they are not independent confirmation.
- Retention is the true hidden recall, which an app never sees. Real answers are noisy and sparse. The cohort has 160 cards and about 1,200 reviews per run.
- No test of whether students open, finish or like a "Revision" block.

## Which would work better on real students

What the simulator supports: a revision block with a reserved share (10 to 20% is enough) and spare minutes going to revision, prerequisites first, with the ladder's due dates. The ladder's bucket level is a fair "fading" display in this simulator.

My judgement, beyond the simulator: keep the ladder through the pilot. Log every review now (grade, lag, the shown level, the item) so a fit is possible. Revisit a fitted model only when the logs hold well beyond 1,000 answers from several dozen students, fit it offline in batches, require it to beat the ladder on held-out answers and on schedules (not log loss alone), and ship it as frozen config. Published benchmarks (FSRS about 4 to 5% error against SM-2 13 to 15% on hundreds of millions of Anki reviews) suggest a fitted model should win eventually, but those users have thousands of reviews each. A full FSRS rebuild in the schema is not worth it now. The swap point is the single function `engine/review.py: schedule_review`.

Not tested: per-student fitting, item difficulty, forgetting after breaks, student behaviour. The pilot of 3 to 5 students is the way to learn those.
