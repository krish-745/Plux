# PFA algorithm: implementation and results

This study evaluates PFA only. Pooled PFA and PFA with regularized skill-specific offsets and success/failure coefficients predict before each answer. Unseen skills fall back to pooled coefficients. Both models are fitted directly with each assumed guessing floor.

Training, development and test learners are disjoint. Training item statistics are cross-fitted by learner. Development data choose skill shrinkage; test learners are reserved for evaluation. For held-out items or skills, their training rows and item statistics are excluded. The all-items condition may include naturally unseen items and skills. Skill hash selection was chosen after checking that the provided datasets yielded nonempty partitions.

Brier and log loss are lower-is-better. The 95% paired interval is skill-shrunk minus pooled Brier, resampling held-out learners; intervals crossing zero do not establish a difference.

## FORGET-SE

| Scenario | Assumed guess floor | Test events | Test learners | Pooled Brier | Skill-shrunk Brier | Paired difference, 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| all items | 0.0 | 1488 | 33 | 0.1984 | 0.1981 | -0.0013 to +0.0005 |
| all items | 0.25 | 1488 | 33 | 0.1988 | 0.1986 | -0.0012 to +0.0006 |
| held-out items | 0.0 | 325 | 33 | 0.2372 | 0.2364 | -0.0033 to +0.0019 |
| held-out items | 0.25 | 325 | 33 | 0.2371 | 0.2352 | -0.0044 to +0.0006 |
| held-out skills | 0.0 | 340 | 33 | 0.2469 | 0.2447 | -0.0072 to +0.0046 |
| held-out skills | 0.25 | 340 | 33 | 0.2466 | 0.2451 | -0.0054 to +0.0037 |

## ASSISTments composite score

| Scenario | Assumed guess floor | Test events | Test learners | Pooled Brier | Skill-shrunk Brier | Paired difference, 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| all items | 0.0 | 2278 | 32 | 0.1998 | 0.2179 | -0.0012 to +0.0381 |
| all items | 0.25 | 2278 | 32 | 0.2026 | 0.2183 | -0.0012 to +0.0316 |
| held-out items | 0.0 | 426 | 26 | 0.2005 | 0.2023 | +0.0001 to +0.0031 |
| held-out items | 0.25 | 426 | 26 | 0.2026 | 0.2039 | +0.0000 to +0.0022 |
| held-out skills | 0.0 | 503 | 21 | 0.1940 | 0.1979 | -0.0020 to +0.0091 |
| held-out skills | 0.25 | 503 | 21 | 0.1959 | 0.1988 | -0.0017 to +0.0070 |

## Synthetic seed 7401

| Scenario | Assumed guess floor | Test events | Test learners | Pooled Brier | Skill-shrunk Brier | Paired difference, 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| all items | 0.0 | 792 | 44 | 0.2399 | 0.2398 | -0.0005 to +0.0002 |
| all items | 0.25 | 792 | 44 | 0.2396 | 0.2393 | -0.0021 to +0.0014 |
| held-out items | 0.0 | 176 | 44 | 0.2563 | 0.2577 | +0.0000 to +0.0029 |
| held-out items | 0.25 | 176 | 44 | 0.2570 | 0.2575 | -0.0003 to +0.0012 |
| held-out skills | 0.0 | 264 | 44 | 0.2406 | 0.2406 | -0.0004 to +0.0003 |
| held-out skills | 0.25 | 264 | 44 | 0.2401 | 0.2401 | -0.0001 to +0.0002 |

## Synthetic seed 7402

| Scenario | Assumed guess floor | Test events | Test learners | Pooled Brier | Skill-shrunk Brier | Paired difference, 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| all items | 0.0 | 648 | 36 | 0.2441 | 0.2441 | -0.0003 to +0.0004 |
| all items | 0.25 | 648 | 36 | 0.2456 | 0.2453 | -0.0025 to +0.0016 |
| held-out items | 0.0 | 144 | 36 | 0.2502 | 0.2514 | -0.0007 to +0.0030 |
| held-out items | 0.25 | 144 | 36 | 0.2516 | 0.2514 | -0.0053 to +0.0047 |
| held-out skills | 0.0 | 216 | 36 | 0.2346 | 0.2348 | -0.0001 to +0.0005 |
| held-out skills | 0.25 | 216 | 36 | 0.2371 | 0.2372 | -0.0000 to +0.0002 |

## Synthetic seed 7403

| Scenario | Assumed guess floor | Test events | Test learners | Pooled Brier | Skill-shrunk Brier | Paired difference, 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| all items | 0.0 | 900 | 50 | 0.2344 | 0.2345 | -0.0002 to +0.0003 |
| all items | 0.25 | 900 | 50 | 0.2365 | 0.2365 | -0.0002 to +0.0001 |
| held-out items | 0.0 | 200 | 50 | 0.2405 | 0.2405 | -0.0024 to +0.0021 |
| held-out items | 0.25 | 200 | 50 | 0.2459 | 0.2455 | -0.0016 to +0.0007 |
| held-out skills | 0.0 | 300 | 50 | 0.2397 | 0.2412 | -0.0006 to +0.0036 |
| held-out skills | 0.25 | 300 | 50 | 0.2414 | 0.2425 | -0.0002 to +0.0025 |

## Interpretation and limitations

- FORGET-SE ordering, skill identifiers, independent attempts and assistance semantics are not verified. Train-learner item statistics can include events later in calendar time than test events.
- ASSISTments scores equal to one are compared with lower composite scores, not verified first-answer correctness. The deterministic 1-in-200 learner sample and exclusion of overlapping events are selective.
- The source does not establish a clean held-out course; the other university tables do not establish reliable chronological binary response sequences. No real causal routing or mastery conclusion is claimed.
- Synthetic learners are unvalidated toy worlds; their results do not establish real learning or transfer.
- Guessing floors 0 and 0.25 are sensitivity assumptions, not observed item formats. Confidence intervals do not include training, model-selection, split or shared-item uncertainty.
- The two JSON receipts include optimizer convergence, model parameters, log loss, calibration bins, per-history-length metrics, counts, and paired intervals.
