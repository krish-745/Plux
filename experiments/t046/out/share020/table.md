# T046 Review-Timing Results — POST-HOC Sensitivity (revision_share=0.20) (Simulated Students)

> **Simulated students only.** All numbers below come from the T046 two-trace memory simulation (`experiments/t046/SPEC.md`) on the 132 dev profiles. False Proven is not measured here.

> **POST-HOC SENSITIVITY (revision_share=0.20):** POST-HOC sensitivity added after seeing the frozen main table, because all arms were budget-bound (1,200-2,100 overdue card-days out of 4,032). Daily attendance misses (0.15) and 14-day holiday still apply.

- **Seeds:** 46, 146, 246 (132 simulated students x 3 seeds = 396 jobs, 1980 scored rows, 7,983,360 card-days)
- **Capacity setting:** revision_share = 0.20
- **Runtime:** 3.91 s wall time on 8 worker processes
- **Calibration cost (common pre-day-0 exercise, reported separately):** 72 reviews/student (28,512 total across 396 student-seeds)

## Overall Summary — 3-Seed Mean (Simulated Students)

| Arm | p >= 0.85 | p >= 0.70 | Reviews / student / week | Actual reviews / student | Matched-load: p >= 0.85 per review (cd/rev) | Overdue card-days / student | Capacity util. |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `ladder` | 45.73% | 65.32% | 11.96 | 287.1 | 0.159% (6.42) | 919.4 | 46.62% |
| `fsrs_default` | 35.38% | 53.64% | 11.22 | 269.2 | 0.131% (5.30) | 539.0 | 43.73% |
| `fsrs_fitted` | 37.93% | 55.61% | 11.95 | 286.8 | 0.132% (5.33) | 648.0 | 46.59% |
| `guarded_mix` | 39.43% | 58.95% | 11.41 | 273.7 | 0.144% (5.81) | 665.8 | 44.46% |
| `one_rung_limit` | 43.13% | 62.95% | 11.94 | 286.6 | 0.151% (6.07) | 800.4 | 46.55% |

## Per-Seed Breakdown (Simulated Students)

| Seed | Arm | p >= 0.85 | p >= 0.70 | Reviews / student / week | Actual reviews / student | Overdue card-days / student | Capacity util. |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 46 | `ladder` | 45.03% | 64.92% | 12.16 | 291.8 | 925.4 | 47.57% |
| 46 | `fsrs_default` | 35.18% | 53.56% | 11.52 | 276.6 | 540.0 | 45.09% |
| 46 | `fsrs_fitted` | 37.41% | 54.95% | 12.24 | 293.8 | 637.3 | 47.89% |
| 46 | `guarded_mix` | 38.88% | 58.34% | 11.65 | 279.6 | 652.4 | 45.57% |
| 46 | `one_rung_limit` | 42.57% | 62.42% | 12.16 | 291.9 | 796.6 | 47.59% |
| 146 | `ladder` | 46.53% | 65.94% | 11.77 | 282.4 | 905.4 | 45.89% |
| 146 | `fsrs_default` | 35.70% | 54.04% | 11.03 | 264.8 | 541.0 | 43.02% |
| 146 | `fsrs_fitted` | 38.66% | 56.51% | 11.76 | 282.2 | 657.8 | 45.86% |
| 146 | `guarded_mix` | 40.03% | 59.64% | 11.20 | 268.8 | 668.5 | 43.68% |
| 146 | `one_rung_limit` | 43.85% | 63.69% | 11.75 | 282.1 | 805.5 | 45.84% |
| 246 | `ladder` | 45.62% | 65.09% | 11.95 | 286.9 | 927.3 | 46.42% |
| 246 | `fsrs_default` | 35.28% | 53.32% | 11.09 | 266.2 | 536.1 | 43.08% |
| 246 | `fsrs_fitted` | 37.71% | 55.38% | 11.85 | 284.4 | 648.8 | 46.02% |
| 246 | `guarded_mix` | 39.37% | 58.87% | 11.37 | 272.8 | 676.4 | 44.13% |
| 246 | `one_rung_limit` | 42.98% | 62.74% | 11.91 | 285.7 | 799.1 | 46.23% |

## Fast vs Slow Learners — Profile Pace Halves, 3-Seed Mean (Simulated Students)

| Arm | Slow p >= 0.85 | Slow p >= 0.70 | Slow rev/wk | Fast p >= 0.85 | Fast p >= 0.70 | Fast rev/wk |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `ladder` | 46.12% | 65.70% | 11.15 | 45.33% | 64.93% | 12.78 |
| `fsrs_default` | 35.19% | 53.55% | 10.14 | 35.58% | 53.73% | 12.29 |
| `fsrs_fitted` | 37.33% | 55.42% | 10.70 | 38.53% | 55.80% | 13.20 |
| `guarded_mix` | 39.99% | 59.88% | 10.59 | 38.87% | 58.01% | 12.22 |
| `one_rung_limit` | 43.21% | 63.24% | 10.99 | 43.06% | 62.66% | 12.89 |

## Fast vs Slow Forgetting — Within-Seed Half-Life H Halves, 3-Seed Mean (Simulated Students)

| Arm | Fast-forget (low H) p >= 0.85 | Low H p >= 0.70 | Low H rev/wk | Slow-forget (high H) p >= 0.85 | High H p >= 0.70 | High H rev/wk |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `ladder` | 30.73% | 51.20% | 14.04 | 60.73% | 79.43% | 9.88 |
| `fsrs_default` | 27.93% | 45.24% | 14.11 | 42.84% | 62.04% | 8.32 |
| `fsrs_fitted` | 30.83% | 47.61% | 15.27 | 45.02% | 63.61% | 8.63 |
| `guarded_mix` | 28.89% | 47.00% | 13.84 | 49.97% | 70.89% | 8.97 |
| `one_rung_limit` | 30.46% | 49.86% | 14.33 | 55.81% | 76.04% | 9.55 |

## Paired Differences on Same Student/Seed (Simulated Students)

| Comparison | Scope | Delta p >= 0.85 | Delta p >= 0.70 | Delta rev/wk | Delta overdue card-days |
| --- | --- | ---: | ---: | ---: | ---: |
| `one_rung_limit_minus_guarded_mix` | 3-seed mean | +3.70 pp | +4.00 pp | +0.54 | +134.6 |
| `one_rung_limit_minus_guarded_mix` | seed 46 | +3.69 pp | +4.08 pp | +0.52 | +144.1 |
| `one_rung_limit_minus_guarded_mix` | seed 146 | +3.82 pp | +4.06 pp | +0.55 | +137.0 |
| `one_rung_limit_minus_guarded_mix` | seed 246 | +3.61 pp | +3.87 pp | +0.54 | +122.8 |
| `fsrs_default_minus_ladder` | 3-seed mean | -10.34 pp | -11.68 pp | -0.74 | -380.3 |
| `fsrs_default_minus_ladder` | seed 46 | -9.85 pp | -11.36 pp | -0.63 | -385.4 |
| `fsrs_default_minus_ladder` | seed 146 | -10.83 pp | -11.90 pp | -0.74 | -364.4 |
| `fsrs_default_minus_ladder` | seed 246 | -10.34 pp | -11.77 pp | -0.86 | -391.2 |
| `fsrs_fitted_minus_ladder` | 3-seed mean | -7.80 pp | -9.71 pp | -0.01 | -271.4 |
| `fsrs_fitted_minus_ladder` | seed 46 | -7.62 pp | -9.97 pp | +0.08 | -288.1 |
| `fsrs_fitted_minus_ladder` | seed 146 | -7.87 pp | -9.43 pp | -0.01 | -247.6 |
| `fsrs_fitted_minus_ladder` | seed 246 | -7.91 pp | -9.71 pp | -0.10 | -278.6 |
| `guarded_mix_minus_ladder` | 3-seed mean | -6.30 pp | -6.37 pp | -0.56 | -253.6 |
| `guarded_mix_minus_ladder` | seed 46 | -6.14 pp | -6.58 pp | -0.51 | -273.0 |
| `guarded_mix_minus_ladder` | seed 146 | -6.50 pp | -6.31 pp | -0.57 | -236.9 |
| `guarded_mix_minus_ladder` | seed 246 | -6.25 pp | -6.23 pp | -0.59 | -250.9 |
| `one_rung_limit_minus_ladder` | 3-seed mean | -2.59 pp | -2.37 pp | -0.02 | -119.0 |
| `one_rung_limit_minus_ladder` | seed 46 | -2.46 pp | -2.50 pp | +0.00 | -128.8 |
| `one_rung_limit_minus_ladder` | seed 146 | -2.68 pp | -2.25 pp | -0.01 | -99.9 |
| `one_rung_limit_minus_ladder` | seed 246 | -2.64 pp | -2.35 pp | -0.05 | -128.2 |

## Actual Gap Counts Across All Seeds (Simulated Students)

| Source / Arm | 1–7 days | 8–21 days | 22–27 days | >=28 days |
| --- | ---: | ---: | ---: | ---: |
| `calibration` (prescheduled) | 9,504 | 9,504 | 0 | 9,504 |
| `ladder` (scored actual) | 58,921 | 36,717 | 2,199 | 15,839 |
| `fsrs_default` (scored actual) | 61,131 | 29,927 | 4,232 | 11,320 |
| `fsrs_fitted` (scored actual) | 67,766 | 30,129 | 4,141 | 11,549 |
| `guarded_mix` (scored actual) | 59,910 | 28,534 | 3,366 | 16,585 |
| `one_rung_limit` (scored actual) | 59,923 | 34,661 | 3,051 | 15,857 |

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
