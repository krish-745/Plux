# T046 Review-Timing Results (Simulated Students)

> **Simulated students only.** All numbers below come from the T046 two-trace memory simulation (`experiments/t046/SPEC.md`) on the 132 dev profiles. False Proven is not measured here.

- **Seeds:** 46, 146, 246 (132 simulated students x 3 seeds = 396 jobs, 1980 scored rows, 7,983,360 card-days)
- **Capacity setting:** revision_share = 0.10
- **Runtime:** 3.29 s wall time on 8 worker processes
- **Calibration cost (common pre-day-0 exercise, reported separately):** 72 reviews/student (28,512 total across 396 student-seeds)

## Overall Summary — 3-Seed Mean (Simulated Students)

| Arm | p >= 0.85 | p >= 0.70 | Reviews / student / week | Actual reviews / student | Matched-load: p >= 0.85 per review (cd/rev) | Overdue card-days / student | Capacity util. |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `ladder` | 33.98% | 53.44% | 9.56 | 229.5 | 0.148% (5.97) | 2065.6 | 75.76% |
| `fsrs_default` | 26.93% | 44.31% | 8.91 | 213.8 | 0.126% (5.08) | 1225.6 | 70.55% |
| `fsrs_fitted` | 28.28% | 45.84% | 9.26 | 222.2 | 0.127% (5.14) | 1441.5 | 73.33% |
| `guarded_mix` | 30.02% | 49.07% | 9.23 | 221.5 | 0.136% (5.47) | 1603.9 | 73.11% |
| `one_rung_limit` | 32.13% | 51.66% | 9.51 | 228.2 | 0.141% (5.68) | 1833.8 | 75.32% |

## Per-Seed Breakdown (Simulated Students)

| Seed | Arm | p >= 0.85 | p >= 0.70 | Reviews / student / week | Actual reviews / student | Overdue card-days / student | Capacity util. |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 46 | `ladder` | 32.44% | 52.13% | 9.68 | 232.4 | 2105.5 | 76.97% |
| 46 | `fsrs_default` | 26.23% | 43.69% | 9.15 | 219.5 | 1250.8 | 72.70% |
| 46 | `fsrs_fitted` | 27.60% | 45.34% | 9.48 | 227.6 | 1497.5 | 75.37% |
| 46 | `guarded_mix` | 29.26% | 48.09% | 9.42 | 226.0 | 1623.2 | 74.84% |
| 46 | `one_rung_limit` | 30.90% | 50.52% | 9.68 | 232.2 | 1870.5 | 76.91% |
| 146 | `ladder` | 35.00% | 54.41% | 9.41 | 225.9 | 2054.6 | 74.57% |
| 146 | `fsrs_default` | 27.57% | 45.08% | 8.71 | 209.1 | 1198.3 | 69.00% |
| 146 | `fsrs_fitted` | 28.32% | 45.75% | 8.95 | 214.7 | 1383.6 | 70.85% |
| 146 | `guarded_mix` | 30.62% | 49.84% | 9.01 | 216.3 | 1586.7 | 71.38% |
| 146 | `one_rung_limit` | 32.99% | 52.46% | 9.29 | 223.0 | 1807.7 | 73.61% |
| 246 | `ladder` | 34.50% | 53.79% | 9.60 | 230.3 | 2036.8 | 75.73% |
| 246 | `fsrs_default` | 26.98% | 44.16% | 8.86 | 212.7 | 1227.8 | 69.94% |
| 246 | `fsrs_fitted` | 28.92% | 46.42% | 9.35 | 224.3 | 1443.5 | 73.76% |
| 246 | `guarded_mix` | 30.19% | 49.28% | 9.26 | 222.3 | 1602.0 | 73.10% |
| 246 | `one_rung_limit` | 32.50% | 52.02% | 9.56 | 229.4 | 1823.3 | 75.44% |

## Fast vs Slow Learners — Profile Pace Halves, 3-Seed Mean (Simulated Students)

| Arm | Slow p >= 0.85 | Slow p >= 0.70 | Slow rev/wk | Fast p >= 0.85 | Fast p >= 0.70 | Fast rev/wk |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `ladder` | 32.96% | 50.84% | 8.25 | 35.00% | 56.05% | 10.87 |
| `fsrs_default` | 25.41% | 42.28% | 7.57 | 28.44% | 46.34% | 10.24 |
| `fsrs_fitted` | 26.48% | 43.28% | 7.80 | 30.08% | 48.40% | 10.71 |
| `guarded_mix` | 28.69% | 46.76% | 7.91 | 31.36% | 51.39% | 10.55 |
| `one_rung_limit` | 31.00% | 49.32% | 8.15 | 33.26% | 54.01% | 10.87 |

## Fast vs Slow Forgetting — Within-Seed Half-Life H Halves, 3-Seed Mean (Simulated Students)

| Arm | Fast-forget (low H) p >= 0.85 | Low H p >= 0.70 | Low H rev/wk | Slow-forget (high H) p >= 0.85 | High H p >= 0.70 | High H rev/wk |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `ladder` | 18.22% | 35.76% | 10.55 | 49.74% | 71.12% | 8.58 |
| `fsrs_default` | 17.27% | 32.33% | 10.38 | 36.59% | 56.29% | 7.44 |
| `fsrs_fitted` | 18.42% | 33.74% | 10.90 | 38.14% | 57.94% | 7.62 |
| `guarded_mix` | 17.88% | 33.91% | 10.49 | 42.17% | 64.23% | 7.97 |
| `one_rung_limit` | 18.16% | 35.02% | 10.70 | 46.10% | 68.31% | 8.32 |

## Paired Differences on Same Student/Seed (Simulated Students)

| Comparison | Scope | Delta p >= 0.85 | Delta p >= 0.70 | Delta rev/wk | Delta overdue card-days |
| --- | --- | ---: | ---: | ---: | ---: |
| `one_rung_limit_minus_guarded_mix` | 3-seed mean | +2.11 pp | +2.59 pp | +0.28 | +229.9 |
| `one_rung_limit_minus_guarded_mix` | seed 46 | +1.65 pp | +2.42 pp | +0.26 | +247.4 |
| `one_rung_limit_minus_guarded_mix` | seed 146 | +2.37 pp | +2.62 pp | +0.28 | +221.1 |
| `one_rung_limit_minus_guarded_mix` | seed 246 | +2.30 pp | +2.73 pp | +0.30 | +221.2 |
| `fsrs_default_minus_ladder` | 3-seed mean | -7.05 pp | -9.13 pp | -0.66 | -840.0 |
| `fsrs_default_minus_ladder` | seed 46 | -6.21 pp | -8.44 pp | -0.54 | -854.7 |
| `fsrs_default_minus_ladder` | seed 146 | -7.43 pp | -9.33 pp | -0.70 | -856.3 |
| `fsrs_default_minus_ladder` | seed 246 | -7.52 pp | -9.62 pp | -0.73 | -809.0 |
| `fsrs_fitted_minus_ladder` | 3-seed mean | -5.70 pp | -7.60 pp | -0.31 | -624.1 |
| `fsrs_fitted_minus_ladder` | seed 46 | -4.84 pp | -6.78 pp | -0.20 | -608.0 |
| `fsrs_fitted_minus_ladder` | seed 146 | -6.68 pp | -8.66 pp | -0.47 | -671.1 |
| `fsrs_fitted_minus_ladder` | seed 246 | -5.58 pp | -7.37 pp | -0.25 | -593.2 |
| `guarded_mix_minus_ladder` | 3-seed mean | -3.95 pp | -4.37 pp | -0.33 | -461.7 |
| `guarded_mix_minus_ladder` | seed 46 | -3.18 pp | -4.03 pp | -0.27 | -482.3 |
| `guarded_mix_minus_ladder` | seed 146 | -4.37 pp | -4.57 pp | -0.40 | -468.0 |
| `guarded_mix_minus_ladder` | seed 246 | -4.31 pp | -4.51 pp | -0.33 | -434.8 |
| `one_rung_limit_minus_ladder` | 3-seed mean | -1.85 pp | -1.78 pp | -0.06 | -231.8 |
| `one_rung_limit_minus_ladder` | seed 46 | -1.53 pp | -1.61 pp | -0.01 | -234.9 |
| `one_rung_limit_minus_ladder` | seed 146 | -2.01 pp | -1.95 pp | -0.12 | -246.9 |
| `one_rung_limit_minus_ladder` | seed 246 | -2.00 pp | -1.77 pp | -0.04 | -213.5 |

## Actual Gap Counts Across All Seeds (Simulated Students)

| Source / Arm | 1–7 days | 8–21 days | 22–27 days | >=28 days |
| --- | ---: | ---: | ---: | ---: |
| `calibration` (prescheduled) | 9,504 | 9,504 | 0 | 9,504 |
| `ladder` (scored actual) | 29,144 | 40,130 | 5,470 | 16,155 |
| `fsrs_default` (scored actual) | 36,585 | 29,618 | 5,536 | 12,909 |
| `fsrs_fitted` (scored actual) | 37,334 | 32,438 | 5,466 | 12,746 |
| `guarded_mix` (scored actual) | 34,031 | 31,840 | 5,008 | 16,839 |
| `one_rung_limit` (scored actual) | 31,944 | 36,469 | 5,592 | 16,371 |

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
