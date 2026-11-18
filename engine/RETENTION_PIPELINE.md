# Retention and revision: how the pipeline fits together

For anyone who wants to know what we are doing about forgetting, why, and what is built. Written 2026-11-16 (tech-2). Background and numbers: `ops/insights/I-505-retention-and-revision.md` and `experiments/retention/REPORT.md`.

## The idea in one paragraph

Students forget. A topic someone proved in week 2 may be gone by week 10, and a plan that treats "proved once" as "known forever" lets new lessons sit on a crumbling base. So the engine tracks how likely a student is to still remember each card, schedules a short retrieval-only **Revision** block before the memory fades, and lets the planner fit that block into the student's weekly time. How the engine guesses "when" is a part we can swap, and we only swap it once real answers show the new guess is better.

## The four steps

Each step makes the next one safe. Nothing below is wired into the live app yet: the engine offers functions, and the caller (stream 7, the app) decides what to pass in.

### 1. A swappable scheduler (`engine/review.py`)

`schedule_review(card, evidence, scheduler)` returns the next review date. The `scheduler` is any object with `due(history)` and `level(history, now)`. The default is the **ladder**: 1, 3, 7, 14, 30, 60, 120 days; a pass moves down the list, a fail starts it again. `retention_level(...)` gives the "bucket level", the estimated chance of recall right now (0.9 on the due date, falling after). That number is what a "fading" display would show.

Also here: `assessed_history` (the card's counted answers, oldest first) and `grade_of` (1 = failed, 2 = passed with medium evidence, 3 = passed with strong evidence; 4 "too easy" is never produced because nothing in our evidence says so).

### 2. Shadow mode and the review log (`engine/review_log.py`)

`review_rows(card, evidence, live, shadows)` turns a card's evidence into one row per answer: what the student did, the gap since the last answer, and, for the live scheduler and each shadow, the due date and bucket level it had **just before** that answer. Students only ever see the live scheduler. The shadows run silently. `score_rows(rows)` then scores every scheduler in the log (log loss and calibration error) against what students actually answered.

The rows are rebuilt from evidence, so the same evidence always gives the same rows and a stored log can be checked by replay. Each row carries the ladder's rung, and `history_from_rows` rebuilds a card's history from stored rows alone, so a scheduler can be replayed without the evidence store. The engine only builds rows. Storing them is the caller's job, so T028 is not done: it still needs the store, and a check of which fields stream 2's events already hold.

### 3. Pooled FSRS-6 with a guard (`engine/fsrs.py`)

`FsrsScheduler` is FSRS-6, the current open-source spaced-repetition model: per card it tracks difficulty, stability (how long the memory lasts) and the chance of recall now, using 21 numbers. It plugs into step 1 as another scheduler, and into step 2 as a shadow.

The 21 numbers can be refit on answers pooled from many students, not just one: `fit_pooled(histories)` adjusts nine of them (the first four stabilities, growth, spacing, lapse and decay) with a pull back toward the defaults so a few answers cannot throw one to an extreme. `adopt_if_better(fitted, held_out)` is the **guard**: the fit goes live only if, on answers never used to fit it, it beats both the default numbers and the ladder's own bucket level. A live fit is saved as a frozen config file (`engine/data/fsrs_params.json`) by `save_weights`; without that file the stock defaults apply. Weights never change at runtime, so the same history always gives the same schedule.

### 4. Per-student adjustment and graph features (`engine/personal.py`)

Two small add-ons on top of the pooled model, both only stretching or shrinking stability:
- `student_scale(histories, weights)`: one number per student, learned from their own answers with a pull toward 1. Few answers: near 1. Many: it moves.
- `TopicCoeffs` and `fit_topic_coeffs`: how much a topic's graph features (how hard it is, how far its prerequisites have faded) change how fast it fades. Default is all zeros, which switches it off.

## How the Revision block uses this

The planner (stream 5, not changed here) gets "what is due and how urgent" from step 1 and puts a retrieval-only block in the week. What the simulator says about the block is in I-505: reserve a share of weekly time (10 to 20% is enough), let spare minutes go to revision, put the prerequisites of the next topics first.

## What we found when we tested it

All on simulated students (ours, so the results say how the methods behave, not how real students forget).

| Question | Answer |
| --- | --- |
| Does revision help? | Yes, by far the biggest effect: about +0.28 on the exam 45 days after term, from even a 10% share |
| Ladder or FSRS defaults as the scheduler? | The ladder kept more recall, with 18 to 32% more reviews |
| Does a pooled FSRS-6 predict recall better than the ladder's bucket level? | Only with enough answers. It overtakes between about 750 and 1,800 pooled answers, and by 4,800 it is ahead by 0.003 nats (held-out log loss 0.3197 against 0.3226). Everything sits within 0.008 nats of a plain constant guess, so the signal is tiny |
| Does it make better schedules? | Not yet. Driving the cohort with the pooled fit helps fast forgetters (ret85 0.78 to 0.88) and hurts slow ones (0.91 to 0.76), and never matches the ladder's recall |
| Does a per-student scale help? | No: equal or slightly worse in this run |
| Do topic features help? | No: equal or slightly worse, although the simulator built the effect in |
| Does the guard work? | It rejected a fit from the wrong population in the unit tests, and adopted a fit on a held-out set it genuinely beat. In E6 it said yes in 1 of 12 runs, at the largest pool |

The practical reading: steps 1 and 2 cost little and are useful whatever happens. Steps 3 and 4 are built and tested for correctness (`engine/tests/test_retention.py`), but nothing yet shows they produce better schedules than the ladder, and a fit needs thousands of answers. Two caveats on scoring: the ladder's bucket level is only informative when students review at different gaps from the due date (our E6 assumes they do, which is a guess), and shadow scoring compares predictions, which is not the same as schedules, so a model that predicts better still has to be tested as a scheduler.

## What is not done

- **`engine/review.py` was uncommitted T020 work and is now rewritten** (same behaviour: its six tests still pass; the signature gained an optional scheduler). The new engine files are not committed either.
- **Not wired in.** No code in `app/` calls these functions. Wiring the shadow log and the Revision block is for stream 7 and the planner, and needs the product lead and tech lead to agree on the revision share.
- **No real data.** The first real students' logs (T028) decide whether to adopt a fitted model. Until then the ladder is live.
- **Grade 4 and answer time** are not collected, so FSRS sees only "failed", "passed medium" and "passed strong".
- **Same-day answers** are skipped (FSRS-6's short-term memory rule is not modelled).
- **Graph features** are tested only on simulated features. Which real graph numbers to use is for stream 4.
- Two older tests in `engine/tests/test_real_graph.py` already fail on the card map against the real graph. They are not related to this work.

## Where things are

| What | Where |
| --- | --- |
| The scheduler swap, the ladder, bucket level | `engine/review.py` |
| FSRS-6, fit, guard, frozen weights | `engine/fsrs.py` |
| Shadow rows and scoring | `engine/review_log.py` |
| Per-student scale, topic features | `engine/personal.py` |
| Tests | `engine/tests/test_retention.py`, `engine/tests/test_review.py` |
| Simulator experiments E1 to E6 and report | `experiments/retention/` (`REPORT.md`, `out/results.md`, `out/e6.md`) |
| The log task | `ops/tasks/T028-log-every-review.md` |

## Words used here

- **Bucket level:** estimated chance the student remembers a card right now.
- **Stability:** days for recall to fall from 100% to 90%.
- **Ladder:** the fixed list of review gaps.
- **Shadow:** a scheduler that runs silently beside the live one so we can score it.
- **Pooled:** learned from many students together.
- **Guard:** the held-out check a fit must pass before it goes live.
- **Log loss:** how far predicted recall was from what happened; lower is better.
