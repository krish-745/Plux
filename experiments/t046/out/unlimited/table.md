# T046 Review-Timing Results — POST-HOC Sensitivity (unlimited) (Simulated Students)

> **Simulated students only.** All numbers below come from the T046 two-trace memory simulation (`experiments/t046/SPEC.md`) on the 132 dev profiles. False Proven is not measured here.

> **POST-HOC SENSITIVITY (unlimited):** POST-HOC sensitivity added after seeing the frozen main table, because all arms were budget-bound (1,200-2,100 overdue card-days out of 4,032). Daily attendance misses (0.15) and 14-day holiday still apply.

- **Seeds:** 46, 146, 246 (132 simulated students x 3 seeds = 396 jobs, 1980 scored rows, 7,983,360 card-days)
- **Capacity setting:** unlimited on active days (attendance misses & holiday still apply)
- **Runtime:** 3.62 s wall time on 8 worker processes
- **Calibration cost (common pre-day-0 exercise, reported separately):** 72 reviews/student (28,512 total across 396 student-seeds)

## Overall Summary — 3-Seed Mean (Simulated Students)

| Arm | p >= 0.85 | p >= 0.70 | Reviews / student / week | Actual reviews / student | Matched-load: p >= 0.85 per review (cd/rev) | Overdue card-days / student | Capacity util. |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `ladder` | 49.75% | 67.54% | 12.74 | 305.8 | 0.163% (6.56) | 150.2 | N/A (unlimited) |
| `fsrs_default` | 38.12% | 55.52% | 11.93 | 286.3 | 0.133% (5.37) | 168.9 | N/A (unlimited) |
| `fsrs_fitted` | 42.60% | 59.35% | 13.67 | 328.1 | 0.130% (5.24) | 143.7 | N/A (unlimited) |
| `guarded_mix` | 42.25% | 60.10% | 12.00 | 288.0 | 0.147% (5.92) | 138.2 | N/A (unlimited) |
| `one_rung_limit` | 47.10% | 65.37% | 12.92 | 310.1 | 0.152% (6.13) | 150.1 | N/A (unlimited) |

## Per-Seed Breakdown (Simulated Students)

| Seed | Arm | p >= 0.85 | p >= 0.70 | Reviews / student / week | Actual reviews / student | Overdue card-days / student | Capacity util. |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 46 | `ladder` | 48.87% | 66.66% | 12.83 | 307.8 | 152.6 | N/A (unlimited) |
| 46 | `fsrs_default` | 37.86% | 55.16% | 12.12 | 290.9 | 173.1 | N/A (unlimited) |
| 46 | `fsrs_fitted` | 42.31% | 58.85% | 13.96 | 335.1 | 146.4 | N/A (unlimited) |
| 46 | `guarded_mix` | 41.85% | 59.48% | 12.17 | 292.2 | 144.4 | N/A (unlimited) |
| 46 | `one_rung_limit` | 46.28% | 64.44% | 13.04 | 313.0 | 154.3 | N/A (unlimited) |
| 146 | `ladder` | 50.45% | 68.32% | 12.60 | 302.4 | 145.4 | N/A (unlimited) |
| 146 | `fsrs_default` | 38.65% | 56.14% | 11.71 | 281.2 | 171.3 | N/A (unlimited) |
| 146 | `fsrs_fitted` | 42.17% | 59.08% | 13.12 | 314.9 | 143.3 | N/A (unlimited) |
| 146 | `guarded_mix` | 42.38% | 60.62% | 11.72 | 281.4 | 134.2 | N/A (unlimited) |
| 146 | `one_rung_limit` | 47.83% | 66.40% | 12.78 | 306.7 | 146.3 | N/A (unlimited) |
| 246 | `ladder` | 49.93% | 67.65% | 12.79 | 307.0 | 152.7 | N/A (unlimited) |
| 246 | `fsrs_default` | 37.84% | 55.25% | 11.95 | 286.7 | 162.4 | N/A (unlimited) |
| 246 | `fsrs_fitted` | 43.31% | 60.12% | 13.94 | 334.5 | 141.5 | N/A (unlimited) |
| 246 | `guarded_mix` | 42.51% | 60.21% | 12.11 | 290.6 | 136.0 | N/A (unlimited) |
| 246 | `one_rung_limit` | 47.18% | 65.27% | 12.93 | 310.4 | 149.5 | N/A (unlimited) |

## Fast vs Slow Learners — Profile Pace Halves, 3-Seed Mean (Simulated Students)

| Arm | Slow p >= 0.85 | Slow p >= 0.70 | Slow rev/wk | Fast p >= 0.85 | Fast p >= 0.70 | Fast rev/wk |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `ladder` | 52.06% | 69.53% | 12.35 | 47.45% | 65.56% | 13.13 |
| `fsrs_default` | 39.42% | 56.97% | 11.45 | 36.82% | 54.06% | 12.41 |
| `fsrs_fitted` | 43.32% | 60.29% | 13.04 | 41.87% | 58.41% | 14.31 |
| `guarded_mix` | 43.90% | 61.94% | 11.59 | 40.60% | 58.27% | 12.41 |
| `one_rung_limit` | 49.29% | 67.45% | 12.57 | 44.91% | 63.29% | 13.27 |

## Fast vs Slow Forgetting — Within-Seed Half-Life H Halves, 3-Seed Mean (Simulated Students)

| Arm | Fast-forget (low H) p >= 0.85 | Low H p >= 0.70 | Low H rev/wk | Slow-forget (high H) p >= 0.85 | High H p >= 0.70 | High H rev/wk |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `ladder` | 37.92% | 56.62% | 15.49 | 61.59% | 78.46% | 9.99 |
| `fsrs_default` | 33.36% | 50.05% | 16.00 | 42.87% | 60.99% | 7.85 |
| `fsrs_fitted` | 39.60% | 55.45% | 18.73 | 45.59% | 63.25% | 8.61 |
| `guarded_mix` | 33.97% | 50.70% | 15.08 | 50.53% | 69.51% | 8.92 |
| `one_rung_limit` | 37.32% | 55.34% | 16.13 | 56.88% | 75.40% | 9.71 |

## Paired Differences on Same Student/Seed (Simulated Students)

| Comparison | Scope | Delta p >= 0.85 | Delta p >= 0.70 | Delta rev/wk | Delta overdue card-days |
| --- | --- | ---: | ---: | ---: | ---: |
| `one_rung_limit_minus_guarded_mix` | 3-seed mean | +4.85 pp | +5.27 pp | +0.92 | +11.9 |
| `one_rung_limit_minus_guarded_mix` | seed 46 | +4.43 pp | +4.96 pp | +0.87 | +9.9 |
| `one_rung_limit_minus_guarded_mix` | seed 146 | +5.44 pp | +5.78 pp | +1.06 | +12.1 |
| `one_rung_limit_minus_guarded_mix` | seed 246 | +4.67 pp | +5.06 pp | +0.83 | +13.6 |
| `fsrs_default_minus_ladder` | 3-seed mean | -11.63 pp | -12.02 pp | -0.81 | +18.7 |
| `fsrs_default_minus_ladder` | seed 46 | -11.02 pp | -11.50 pp | -0.70 | +20.4 |
| `fsrs_default_minus_ladder` | seed 146 | -11.80 pp | -12.19 pp | -0.89 | +25.9 |
| `fsrs_default_minus_ladder` | seed 246 | -12.09 pp | -12.39 pp | -0.85 | +9.7 |
| `fsrs_fitted_minus_ladder` | 3-seed mean | -7.16 pp | -8.19 pp | +0.93 | -6.5 |
| `fsrs_fitted_minus_ladder` | seed 46 | -6.56 pp | -7.81 pp | +1.14 | -6.3 |
| `fsrs_fitted_minus_ladder` | seed 146 | -8.28 pp | -9.25 pp | +0.52 | -2.1 |
| `fsrs_fitted_minus_ladder` | seed 246 | -6.62 pp | -7.53 pp | +1.14 | -11.2 |
| `guarded_mix_minus_ladder` | 3-seed mean | -7.50 pp | -7.44 pp | -0.74 | -12.0 |
| `guarded_mix_minus_ladder` | seed 46 | -7.02 pp | -7.17 pp | -0.65 | -8.2 |
| `guarded_mix_minus_ladder` | seed 146 | -8.07 pp | -7.71 pp | -0.88 | -11.2 |
| `guarded_mix_minus_ladder` | seed 246 | -7.43 pp | -7.44 pp | -0.68 | -16.8 |
| `one_rung_limit_minus_ladder` | 3-seed mean | -2.65 pp | -2.17 pp | +0.18 | -0.2 |
| `one_rung_limit_minus_ladder` | seed 46 | -2.59 pp | -2.21 pp | +0.22 | +1.7 |
| `one_rung_limit_minus_ladder` | seed 146 | -2.62 pp | -1.93 pp | +0.18 | +0.9 |
| `one_rung_limit_minus_ladder` | seed 246 | -2.75 pp | -2.38 pp | +0.14 | -3.2 |

## Actual Gap Counts Across All Seeds (Simulated Students)

| Source / Arm | 1–7 days | 8–21 days | 22–27 days | >=28 days |
| --- | ---: | ---: | ---: | ---: |
| `calibration` (prescheduled) | 9,504 | 9,504 | 0 | 9,504 |
| `ladder` (scored actual) | 79,444 | 23,043 | 575 | 18,017 |
| `fsrs_default` (scored actual) | 71,007 | 28,177 | 2,026 | 12,147 |
| `fsrs_fitted` (scored actual) | 90,620 | 23,140 | 5,551 | 10,636 |
| `guarded_mix` (scored actual) | 75,374 | 18,478 | 5,180 | 15,035 |
| `one_rung_limit` (scored actual) | 78,926 | 23,902 | 2,000 | 17,954 |

## Personal Scale `s` Fit Distribution (Simulated Students)

- Mean `s`: 0.551, Median: 0.500, IQR: [0.404, 0.623], Range: [0.354, 1.189]
- Fraction at grid endpoints (`j in {-6, +6}`): 25.00% (min: 25.00%, max: 0.00%)

| j | s = 2^(j/4) | Count |
| ---: | ---: | ---: |
| -6 | 0.3536 | 99 |
| -5 | 0.4204 | 59 |
| -4 | 0.5000 | 66 |
| -3 | 0.5946 | 73 |
| -2 | 0.7071 | 44 |
| -1 | 0.8409 | 35 |
| 0 | 1.0000 | 12 |
| 1 | 1.1892 | 8 |
| 2 | 1.4142 | 0 |
| 3 | 1.6818 | 0 |
| 4 | 2.0000 | 0 |
| 5 | 2.3784 | 0 |
| 6 | 2.8284 | 0 |
