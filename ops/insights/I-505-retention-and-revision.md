---
type: insight
date: 2026-11-16
handle: tech-2
feeds: [2, 4, 6, 7]
links: [T020, T028, D009, I-502, I-504]
---
# Retention curves and timely revision: what a simulator says, and what it can't

Question: how do we give students revision modules at the right time, and should we move to FSRS (a fitted memory model) or a tuner that learns from real answers? Full write-up, code and tables are in `experiments/retention/` (`REPORT.md`, `out/results.md`). It is stand-alone: no app code, nothing in `engine/` or `experiments/prototype_1` changed. It reuses only the T020 A2 scheduler classes.

## What the simulator supports

- Revision is the effect. A 10% reserved share of weekly time lifts the exam mark 45 days after term by about 0.28 over no revision (120 of 120 paired runs). 20% and 40% add only 0.01 to 0.02 more, and 60% costs topics (about 48 of 60 learned). Spare minutes after the syllabus must flow to revision; an early run that wasted them made a bigger share look much better than it is.
- Order matters a little: prerequisites of the next topics first beats lowest-recall-first by 0.019 (86 of 120) and oldest-due-first by 0.036.
- The soft prerequisite gate adds about 0.002 (noise). Trigger thresholds of 0.85 and above match the scheduler's due date; 0.80 is slightly worse.
- The shipped ladder (`engine/review.py`) beats FSRS-6 defaults as a scheduler: recall kept above 0.85 on about 100% of card-days at about 7.7 reviews, against 78 to 91% for FSRS at 18 to 32% fewer reviews. At a lenient bar (0.70) FSRS keeps 95 to 99.9%. At equal load the ladder still leads under these generators.
- The ladder's own "bucket level" (recall estimated from the rung interval) is close to the hidden truth here (error 0.013 to 0.021 per card-day), so a "fading" display needs no new model.

## What it does not support

- A fitted model helping. A one-number and a two-number fit on pilot logs both did worse than FSRS defaults, and often landed on the edge of the search grid. Likely cause (not isolated): while the ladder drives, every logged review is at a short gap, so the data cannot say what happens at long gaps. Full FSRS with all weights was not tested.
- The hybrid (ladder first, fitted model later) paying off. Guarded, it lost 3 to 7 points at 200 or 500 answers; unguarded 9 to 11. At 1,000 answers it tied the ladder, but the fit only went live in 27 of 60 runs, so that says the guard held, not that 1,000 is a good threshold.

## Limits

The simulator is ours, and the ladder's lead partly reflects the growth rule I chose. T020 §2.4 found the ladder wins only once a spacing effect exists; this report shares an author and a style with it, so it is not independent confirmation. Recall is the hidden truth, which an app never sees. Nothing tests whether students open or like a Revision block. Two points of my own process were wrong in the first run and are corrected in the report (a circular calibration check and the wasted spare minutes); the 0.85 recall bar was chosen after a first look at 0.70 saturating, and both bars are reported.

## What we do (the simulator's part and my judgement, kept apart)

Supported by the simulator: a Revision block with a reserved share (10 to 20%), spare minutes to revision, prerequisites first, ladder due dates. Judgement, not shown here: keep the ladder through the pilot; log every review now (T028); try a fitted model only after well over 1,000 real answers from several dozen students, fit offline, held-out test on schedules not just log loss, ship as frozen config. A full FSRS schema rebuild is not worth it now. The swap point is `engine/review.py: schedule_review`.

## Needs a yes from

Share and Revision block behaviour touch the planner and the product (product lead, tech lead). tech-pm owns any eval bar built on this. I have not asked either.
