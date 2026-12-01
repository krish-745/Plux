# T046 Review-Timing Results — POST-HOC Sensitivity (unlimited, grid_j=[-16,6]) (Simulated Students)

> **Simulated students only.** All numbers below come from the T046 two-trace memory simulation (`experiments/t046/SPEC.md`) on the 132 dev profiles. False Proven is not measured here.

> **POST-HOC SENSITIVITY (unlimited, grid_j=[-16,6]):** POST-HOC sensitivity: Widened personal scale grid to j in [-16, +6] after seeing 25% of fits sit at the frozen grid floor j=-6. Relaxed per-day capacity after seeing all arms budget-bound in the frozen main table (1,200-2,100 overdue card-days out of 4,032); daily attendance misses (0.15) and 14-day holiday still apply.

- **Seeds:** 46, 146, 246 (132 simulated students x 3 seeds = 396 jobs, 1980 scored rows, 7,983,360 card-days)
- **Capacity setting:** unlimited on active days (attendance misses & holiday still apply)
- **Runtime:** 3.49 s wall time on 8 worker processes
- **Calibration cost (common pre-day-0 exercise, reported separately):** 72 reviews/student (28,512 total across 396 student-seeds)

## Overall Summary — 3-Seed Mean (Simulated Students)

| Arm | p >= 0.85 | p >= 0.70 | Reviews / student / week | Actual reviews / student | Matched-load: p >= 0.85 per review (cd/rev) | Overdue card-days / student | Capacity util. |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `ladder` | 49.75% | 67.54% | 12.74 | 305.8 | 0.163% (6.56) | 150.2 | N/A (unlimited) |
| `fsrs_default` | 38.12% | 55.52% | 11.93 | 286.3 | 0.133% (5.37) | 168.9 | N/A (unlimited) |
| `fsrs_fitted` | 42.63% | 59.29% | 13.64 | 327.4 | 0.130% (5.25) | 144.4 | N/A (unlimited) |
| `guarded_mix` | 42.22% | 60.00% | 11.93 | 286.2 | 0.148% (5.95) | 137.3 | N/A (unlimited) |
| `one_rung_limit` | 47.02% | 65.25% | 12.88 | 309.0 | 0.152% (6.14) | 150.5 | N/A (unlimited) |

## Per-Seed Breakdown (Simulated Students)

| Seed | Arm | p >= 0.85 | p >= 0.70 | Reviews / student / week | Actual reviews / student | Overdue card-days / student | Capacity util. |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 46 | `ladder` | 48.87% | 66.66% | 12.83 | 307.8 | 152.6 | N/A (unlimited) |
| 46 | `fsrs_default` | 37.86% | 55.16% | 12.12 | 290.9 | 173.1 | N/A (unlimited) |
| 46 | `fsrs_fitted` | 42.60% | 59.13% | 14.05 | 337.3 | 149.1 | N/A (unlimited) |
| 46 | `guarded_mix` | 41.83% | 59.45% | 12.13 | 291.2 | 143.7 | N/A (unlimited) |
| 46 | `one_rung_limit` | 46.18% | 64.31% | 12.98 | 311.6 | 154.7 | N/A (unlimited) |
| 146 | `ladder` | 50.45% | 68.32% | 12.60 | 302.4 | 145.4 | N/A (unlimited) |
| 146 | `fsrs_default` | 38.65% | 56.14% | 11.71 | 281.2 | 171.3 | N/A (unlimited) |
| 146 | `fsrs_fitted` | 42.17% | 59.00% | 13.06 | 313.5 | 142.8 | N/A (unlimited) |
| 146 | `guarded_mix` | 42.48% | 60.65% | 11.67 | 280.1 | 134.2 | N/A (unlimited) |
| 146 | `one_rung_limit` | 47.83% | 66.36% | 12.76 | 306.3 | 147.4 | N/A (unlimited) |
| 246 | `ladder` | 49.93% | 67.65% | 12.79 | 307.0 | 152.7 | N/A (unlimited) |
| 246 | `fsrs_default` | 37.84% | 55.25% | 11.95 | 286.7 | 162.4 | N/A (unlimited) |
| 246 | `fsrs_fitted` | 43.13% | 59.74% | 13.81 | 331.4 | 141.5 | N/A (unlimited) |
| 246 | `guarded_mix` | 42.34% | 59.90% | 11.98 | 287.5 | 134.0 | N/A (unlimited) |
| 246 | `one_rung_limit` | 47.06% | 65.08% | 12.88 | 309.1 | 149.5 | N/A (unlimited) |

## Fast vs Slow Learners — Profile Pace Halves, 3-Seed Mean (Simulated Students)

| Arm | Slow p >= 0.85 | Slow p >= 0.70 | Slow rev/wk | Fast p >= 0.85 | Fast p >= 0.70 | Fast rev/wk |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `ladder` | 52.06% | 69.53% | 12.35 | 47.45% | 65.56% | 13.13 |
| `fsrs_default` | 39.42% | 56.97% | 11.45 | 36.82% | 54.06% | 12.41 |
| `fsrs_fitted` | 43.36% | 60.13% | 12.98 | 41.91% | 58.45% | 14.31 |
| `guarded_mix` | 43.82% | 61.73% | 11.47 | 40.61% | 58.26% | 12.38 |
| `one_rung_limit` | 49.22% | 67.35% | 12.50 | 44.83% | 63.14% | 13.25 |

## Fast vs Slow Forgetting — Within-Seed Half-Life H Halves, 3-Seed Mean (Simulated Students)

| Arm | Fast-forget (low H) p >= 0.85 | Low H p >= 0.70 | Low H rev/wk | Slow-forget (high H) p >= 0.85 | High H p >= 0.70 | High H rev/wk |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `ladder` | 37.92% | 56.62% | 15.49 | 61.59% | 78.46% | 9.99 |
| `fsrs_default` | 33.36% | 50.05% | 16.00 | 42.87% | 60.99% | 7.85 |
| `fsrs_fitted` | 39.65% | 55.30% | 18.66 | 45.62% | 63.28% | 8.62 |
| `guarded_mix` | 33.89% | 50.46% | 14.93 | 50.55% | 69.53% | 8.93 |
| `one_rung_limit` | 37.20% | 55.11% | 16.04 | 56.85% | 75.39% | 9.71 |

## Paired Differences on Same Student/Seed (Simulated Students)

| Comparison | Scope | Delta p >= 0.85 | Delta p >= 0.70 | Delta rev/wk | Delta overdue card-days |
| --- | --- | ---: | ---: | ---: | ---: |
| `one_rung_limit_minus_guarded_mix` | 3-seed mean | +4.81 pp | +5.25 pp | +0.95 | +13.2 |
| `one_rung_limit_minus_guarded_mix` | seed 46 | +4.35 pp | +4.86 pp | +0.85 | +11.0 |
| `one_rung_limit_minus_guarded_mix` | seed 146 | +5.35 pp | +5.72 pp | +1.09 | +13.1 |
| `one_rung_limit_minus_guarded_mix` | seed 246 | +4.72 pp | +5.18 pp | +0.90 | +15.5 |
| `fsrs_default_minus_ladder` | 3-seed mean | -11.63 pp | -12.02 pp | -0.81 | +18.7 |
| `fsrs_default_minus_ladder` | seed 46 | -11.02 pp | -11.50 pp | -0.70 | +20.4 |
| `fsrs_default_minus_ladder` | seed 146 | -11.80 pp | -12.19 pp | -0.89 | +25.9 |
| `fsrs_default_minus_ladder` | seed 246 | -12.09 pp | -12.39 pp | -0.85 | +9.7 |
| `fsrs_fitted_minus_ladder` | 3-seed mean | -7.12 pp | -8.25 pp | +0.90 | -5.8 |
| `fsrs_fitted_minus_ladder` | seed 46 | -6.28 pp | -7.53 pp | +1.23 | -3.6 |
| `fsrs_fitted_minus_ladder` | seed 146 | -8.28 pp | -9.32 pp | +0.46 | -2.6 |
| `fsrs_fitted_minus_ladder` | seed 246 | -6.80 pp | -7.91 pp | +1.02 | -11.3 |
| `guarded_mix_minus_ladder` | 3-seed mean | -7.53 pp | -7.54 pp | -0.81 | -12.9 |
| `guarded_mix_minus_ladder` | seed 46 | -7.04 pp | -7.21 pp | -0.69 | -8.9 |
| `guarded_mix_minus_ladder` | seed 146 | -7.97 pp | -7.68 pp | -0.93 | -11.1 |
| `guarded_mix_minus_ladder` | seed 246 | -7.59 pp | -7.74 pp | -0.81 | -18.7 |
| `one_rung_limit_minus_ladder` | 3-seed mean | -2.73 pp | -2.29 pp | +0.14 | +0.3 |
| `one_rung_limit_minus_ladder` | seed 46 | -2.70 pp | -2.35 pp | +0.16 | +2.1 |
| `one_rung_limit_minus_ladder` | seed 146 | -2.62 pp | -1.96 pp | +0.16 | +2.0 |
| `one_rung_limit_minus_ladder` | seed 246 | -2.87 pp | -2.57 pp | +0.09 | -3.2 |

## Actual Gap Counts Across All Seeds (Simulated Students)

| Source / Arm | 1–7 days | 8–21 days | 22–27 days | >=28 days |
| --- | ---: | ---: | ---: | ---: |
| `calibration` (prescheduled) | 9,504 | 9,504 | 0 | 9,504 |
| `ladder` (scored actual) | 79,444 | 23,043 | 575 | 18,017 |
| `fsrs_default` (scored actual) | 71,007 | 28,177 | 2,026 | 12,147 |
| `fsrs_fitted` (scored actual) | 90,266 | 23,244 | 5,394 | 10,737 |
| `guarded_mix` (scored actual) | 74,758 | 18,458 | 5,053 | 15,082 |
| `one_rung_limit` (scored actual) | 78,563 | 23,764 | 2,029 | 18,011 |

## Personal Scale `s` Fit Distribution (Simulated Students)

- Mean `s`: 0.540, Median: 0.500, IQR: [0.404, 0.623], Range: [0.177, 1.189]
- Fraction at grid endpoints (`j in {-16, +6}`): 0.00% (floor `j=-16`: 0.00%, ceiling `j=+6`: 0.00%)

| j | s = 2^(j/4) | Count |
| ---: | ---: | ---: |
| -16 | 0.0625 | 0 |
| -15 | 0.0743 | 0 |
| -14 | 0.0884 | 0 |
| -13 | 0.1051 | 0 |
| -12 | 0.1250 | 0 |
| -11 | 0.1487 | 0 |
| -10 | 0.1768 | 2 |
| -9 | 0.2102 | 4 |
| -8 | 0.2500 | 19 |
| -7 | 0.2973 | 29 |
| -6 | 0.3536 | 45 |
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
