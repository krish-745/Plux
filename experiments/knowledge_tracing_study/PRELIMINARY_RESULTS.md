# Preliminary knowledge-tracing experiments

**Status: partial implementation and smoke runs; not a final benchmark or deployment recommendation.**

Real-response replay assumes numeric source-order tokens are chronological; this is not verified. It excludes ambiguous ties, repeated items and fractional scores. Models are unevenly tuned and outcomes are not confirmed unassisted first answers. The synthetic worlds have not passed the fidelity gate.

## Next-answer prediction

Brier score (lower is better); separate real and synthetic experiments, not directly comparable.

| Predictor | FORGET-SE | Toy synthetic |
| --- | ---: | ---: |
| bkt | 0.3070 | 0.3870 |
| bkt_fitted | 0.2354 | not run |
| fast_elo | 0.2016 | 0.2365 |
| grid_irt | 0.2024 | 0.2361 |
| laplace_v055 | 0.2005 | not run |
| laplace_v1 | 0.2021 | not run |
| lkt_recency | 0.1978 | 0.2361 |
| pfa | 0.1984 | 0.2353 |

FORGET-SE: 33 held-out learners; 1488 scored events. Source item ordering and assistance remain unverified; learner-bootstrap intervals are in the JSON receipt.

## Item calibration

| Method | Brier |
| --- | ---: |
| neutral | 0.2444 |
| shrunk_raw | 0.2024 |
| joint_map_1pl | 0.2019 |
| prototype_batch_math | 0.2095 |
| fixed_3pl_map | 0.2085 |

These are frozen priors fitted on training learners, evaluated with the same grid learner model. The Prototype 2 pure batch-calibration calculation uses experimental neutral seeds rather than a live snapshot. Zero held-out items are genuinely new, so this does not evaluate item cold start.

A separate held-out-item pilot used 14 unseen items and 33 held-out learners: neutral Brier 0.2500, global prior 0.2473, sequence prior 0.2556. This is one split and sequence IDs are not verified content features.

An exam-proxy check excluded all 36 rows with duplicate IDs, leaving 26 held-out matched learners. Quiz-rate Brier was 0.2838 versus 0.1819 for a training exam-rate baseline. KC mapping, exam timing and assessment independence are unverified.

A static university quiz pilot has 4391 held-out quiz rows. Neutral and shrunk item-rate Brier were 0.2500 and 0.1136, respectively. These apply only to full-or-zero scores; excluding partial scores conditions on outcomes and biases the sample. Student identity linkage across quizzes is unverified.

## Proof-gate toy stress test

| Gate | First proofs | False among proofs | True coverage |
| --- | ---: | ---: | ---: |
| fixed_4_of_5 | 162 | 77.8% | 92.3% |
| streak_4 | 120 | 73.3% | 82.1% |
| grid | 0 | undefined | 0.0% |
| elo | 139 | 77.0% | 82.1% |
| guess_aware_elo | 71 | 64.8% | 64.1% |
| sprt | 0 | undefined | 0.0% |
| mixture_e | 0 | undefined | 0.0% |
| beta_binomial | 15 | 60.0% | 15.4% |
| wilson | 18 | 50.0% | 23.1% |
| hoeffding | 0 | undefined | 0.0% |
| bernoulli_e | 1 | 100.0% | 0.0% |
| two_state | 80 | 71.2% | 59.0% |
| glr | 0 | undefined | 0.0% |
| uncertain_grid | 0 | undefined | 0.0% |
| parallel_elo | 41 | 65.9% | 35.9% |
| conservative_elo | 6 | 50.0% | 7.7% |

Here mastery is a synthetic reference-item success probability of at least 0.60. This arbitrary smoke-test cutoff is not the plan’s validated mastery criterion. No gate meets a proven real-world 5% safety guarantee.
A development-calibrated selective test used 2000 synthetic calibration learners and 2000 held-out synthetic learners; its chosen threshold was None, and it awarded 0 proofs. A null threshold is honest abstention, not evidence of safety or high coverage.

## Reproduced historical full-loop simulation

384 cases; results exactly reproduce the existing saved benchmark. Study minutes differ across arms, so assessment scores are not an equal-time comparison.

| Opening | Final correct / assigned | Delayed correct / assigned | Minutes / case | Genuine / false first proofs |
| --- | ---: | ---: | ---: | ---: |
| unified | 67.92% | 67.01% | 598.0 | 173 / 7 |
| grid_opening | 67.98% | 67.50% | 605.2 | 147 / 3 |
| wide_irt_opening | 68.63% | 66.92% | 599.9 | 170 / 10 |
| lkt_opening | 68.30% | 67.63% | 593.4 | 206 / 4 |
| guess_elo_opening | 68.30% | 67.20% | 600.6 | 153 / 6 |
| bkt_opening | 68.07% | 66.99% | 584.3 | 202 / 9 |

Separate four-engine historical head-to-head, also exactly reproduced:

| Engine | Final correct / assigned | Delayed correct / assigned | Minutes / case | Genuine / false first proofs |
| --- | ---: | ---: | ---: | ---: |
| irt_fsrs | 74.57% | 70.97% | 998.0 | 11937 / 1782 |
| integration_ladder | 73.03% | 69.70% | 704.0 | 13511 / 2135 |
| unified | 67.92% | 67.01% | 598.0 | 173 / 7 |
| lkt_opening | 68.30% | 67.63% | 593.4 | 206 / 4 |

Historical staged calibration and handoff, exactly reproduced:

| Policy | Final correct / assigned | Delayed correct / assigned | Minutes / case | Genuine / false first proofs |
| --- | ---: | ---: | ---: | ---: |
| neutral_irt | 72.05% | 67.95% | 550.4 | 271 / 11 |
| neutral_lkt_to_irt | 72.32% | 67.88% | 556.9 | 242 / 5 |
| calibrated_irt | 72.03% | 67.24% | 542.4 | 334 / 12 |
| calibrated_lkt_to_irt | 72.32% | 67.38% | 547.0 | 347 / 10 |
| staged_irt | 72.30% | 66.69% | 542.1 | 311 / 8 |
| staged_lkt_only | 72.36% | 67.47% | 543.9 | 286 / 13 |
| readiness_lkt_to_irt | 72.36% | 67.47% | 543.9 | 286 / 13 |
| evidence_lkt_to_irt | 72.18% | 66.65% | 542.5 | 300 / 7 |

These are historical synthetic learners and do not establish real learning or policy effects.

## Routing and fidelity

In the toy matched-opportunity routing smoke test, fresh assessment accuracy was:
- fixed: 47.6%
- pfa: 48.2%
- lkt_recency: 48.2%
- grid_irt: 47.8%
- grid_information: 47.5%

Toy review smoke test, fresh assessment accuracy averaged across 24 world/seed scenarios per policy (forced equal review slots; no validated fidelity):

| Review policy | Accuracy |
| --- | ---: |
| round_robin | 37.3% |
| ladder | 37.0% |
| reset_ladder | 37.3% |
| leitner | 37.0% |
| sm2 | 36.6% |
| fsrs | 36.8% |
| hlr_assumed | 37.3% |

The synthetic versus held-out real score-category total-variation distance was 0.113, compared with 0.032 for training versus held-out real. These descriptive distances do not establish fidelity.

ASSISTments prefix results are excluded from the ranking because filtering on final attempt and hint counts conditions on post-answer behavior. The full fidelity suite, full source coverage, remaining algorithm families, and all-module held-out comparisons are outstanding. See README and JSON receipts for reproducible commands and limits.
