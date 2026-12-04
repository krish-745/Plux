# FSRS versus fixed ladder: observed real-data replay

This comparison uses the same recorded repeated-item events for both schedulers. It compares forecasts and hypothetical due dates, not the effects of applying the schedules.

The deterministic 1-in-20 learner sample scanned 6,123,270 source rows. Calibration used 723 repeated events from 63 development learners; evaluation used 631 events from 69 separate test learners.

A two-parameter logistic mapping converts each rule's state to the probability of a score of one. Each mapping is fitted on the same development events and assessed on the same held-out events. The baseline is stock Prototype 2 FSRS-6 at 0.9 target retention; the comparator is an illustrative 1, 3, 7, 14, 30-day ladder that moves one rung up/down.

| Metric | FSRS | Fixed ladder |
| --- | ---: | ---: |
| Brier score (lower is better) | 0.1975 | 0.2005 |
| Log loss (lower is better) | 0.5866 | 0.5915 |
| Events classified as due | 96.4% | 97.0% |
| Mean previously scheduled interval (days) | 2.64 | 2.45 |

FSRS minus ladder Brier: -0.0030, paired learner-bootstrap 95% interval [-0.0059, -0.0002]. The two rules disagree on due status for 1.9% of test events.

Important limits:

- Logged return times were not randomized by FSRS or this ladder; neither counterfactual outcome is observed.
- Recorded score is composite and not a verified unaided first-answer recall outcome.
- Item repetition is a proxy for review, not independently verified Funda skill review.
- Timestamps are naive with unverified timezone/daylight-saving and may distort intervals.
- Ladder rung schedule is illustrative; exact historical D017 is not verified.
- FSRS parameters are stock, not fitted on target-domain recall data; binary grade mapping is assumed.
- Logistic calibration is observational, and a better forecast does not establish a better schedule.
- Learner sample and repeat selection may be unrepresentative; bootstrap excludes training uncertainty.

The average suggested interval among observed repeat events is not the number of reviews a learner would receive under either policy. Log data do not establish which scheduler causes higher retention or lower burden; a matched, randomized policy comparison is needed for that decision.
