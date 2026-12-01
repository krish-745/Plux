# T046 Review-Timing Results — POST-HOC Sensitivity (revision_share=0.10, grid_j=[-16,6]) (Simulated Students)

> **Simulated students only.** All numbers below come from the T046 two-trace memory simulation (`experiments/t046/SPEC.md`) on the 132 dev profiles. False Proven is not measured here.

> **POST-HOC SENSITIVITY (revision_share=0.10, grid_j=[-16,6]):** POST-HOC sensitivity: Widened personal scale grid to j in [-16, +6] after seeing 25% of fits sit at the frozen grid floor j=-6.

- **Seeds:** 46, 146, 246 (132 simulated students x 3 seeds = 396 jobs, 1980 scored rows, 7,983,360 card-days)
- **Capacity setting:** revision_share = 0.10
- **Runtime:** 3.22 s wall time on 8 worker processes
- **Calibration cost (common pre-day-0 exercise, reported separately):** 72 reviews/student (28,512 total across 396 student-seeds)

## Overall Summary — 3-Seed Mean (Simulated Students)

| Arm | p >= 0.85 | p >= 0.70 | Reviews / student / week | Actual reviews / student | Matched-load: p >= 0.85 per review (cd/rev) | Overdue card-days / student | Capacity util. |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `ladder` | 33.98% | 53.44% | 9.56 | 229.5 | 0.148% (5.97) | 2065.6 | 75.76% |
| `fsrs_default` | 26.93% | 44.31% | 8.91 | 213.8 | 0.126% (5.08) | 1225.6 | 70.55% |
| `fsrs_fitted` | 28.29% | 45.85% | 9.27 | 222.4 | 0.127% (5.13) | 1457.6 | 73.42% |
| `guarded_mix` | 30.07% | 49.12% | 9.25 | 221.9 | 0.136% (5.47) | 1611.5 | 73.25% |
| `one_rung_limit` | 32.15% | 51.67% | 9.51 | 228.3 | 0.141% (5.68) | 1836.2 | 75.34% |

## Per-Seed Breakdown (Simulated Students)

| Seed | Arm | p >= 0.85 | p >= 0.70 | Reviews / student / week | Actual reviews / student | Overdue card-days / student | Capacity util. |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 46 | `ladder` | 32.44% | 52.13% | 9.68 | 232.4 | 2105.5 | 76.97% |
| 46 | `fsrs_default` | 26.23% | 43.69% | 9.15 | 219.5 | 1250.8 | 72.70% |
| 46 | `fsrs_fitted` | 27.53% | 45.31% | 9.48 | 227.6 | 1513.9 | 75.38% |
| 46 | `guarded_mix` | 29.27% | 48.12% | 9.41 | 225.8 | 1632.7 | 74.80% |
| 46 | `one_rung_limit` | 30.91% | 50.51% | 9.68 | 232.2 | 1868.9 | 76.91% |
| 146 | `ladder` | 35.00% | 54.41% | 9.41 | 225.9 | 2054.6 | 74.57% |
| 146 | `fsrs_default` | 27.57% | 45.08% | 8.71 | 209.1 | 1198.3 | 69.00% |
| 146 | `fsrs_fitted` | 28.27% | 45.68% | 8.95 | 214.7 | 1405.7 | 70.87% |
| 146 | `guarded_mix` | 30.66% | 49.87% | 9.03 | 216.6 | 1596.5 | 71.50% |
| 146 | `one_rung_limit` | 33.04% | 52.51% | 9.30 | 223.2 | 1809.8 | 73.67% |
| 246 | `ladder` | 34.50% | 53.79% | 9.60 | 230.3 | 2036.8 | 75.73% |
| 246 | `fsrs_default` | 26.98% | 44.16% | 8.86 | 212.7 | 1227.8 | 69.94% |
| 246 | `fsrs_fitted` | 29.06% | 46.54% | 9.38 | 225.0 | 1453.0 | 74.00% |
| 246 | `guarded_mix` | 30.27% | 49.37% | 9.31 | 223.4 | 1605.1 | 73.45% |
| 246 | `one_rung_limit` | 32.49% | 51.98% | 9.56 | 229.4 | 1830.0 | 75.44% |

## Fast vs Slow Learners — Profile Pace Halves, 3-Seed Mean (Simulated Students)

| Arm | Slow p >= 0.85 | Slow p >= 0.70 | Slow rev/wk | Fast p >= 0.85 | Fast p >= 0.70 | Fast rev/wk |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `ladder` | 32.96% | 50.84% | 8.25 | 35.00% | 56.05% | 10.87 |
| `fsrs_default` | 25.41% | 42.28% | 7.57 | 28.44% | 46.34% | 10.24 |
| `fsrs_fitted` | 26.50% | 43.32% | 7.81 | 30.07% | 48.37% | 10.73 |
| `guarded_mix` | 28.75% | 46.81% | 7.93 | 31.39% | 51.43% | 10.57 |
| `one_rung_limit` | 30.98% | 49.30% | 8.15 | 33.31% | 54.04% | 10.88 |

## Fast vs Slow Forgetting — Within-Seed Half-Life H Halves, 3-Seed Mean (Simulated Students)

| Arm | Fast-forget (low H) p >= 0.85 | Low H p >= 0.70 | Low H rev/wk | Slow-forget (high H) p >= 0.85 | High H p >= 0.70 | High H rev/wk |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `ladder` | 18.22% | 35.76% | 10.55 | 49.74% | 71.12% | 8.58 |
| `fsrs_default` | 17.27% | 32.33% | 10.38 | 36.59% | 56.29% | 7.44 |
| `fsrs_fitted` | 18.46% | 33.78% | 10.93 | 38.12% | 57.91% | 7.61 |
| `guarded_mix` | 17.98% | 34.01% | 10.53 | 42.16% | 64.23% | 7.97 |
| `one_rung_limit` | 18.19% | 35.03% | 10.70 | 46.10% | 68.31% | 8.32 |

## Paired Differences on Same Student/Seed (Simulated Students)

| Comparison | Scope | Delta p >= 0.85 | Delta p >= 0.70 | Delta rev/wk | Delta overdue card-days |
| --- | --- | ---: | ---: | ---: | ---: |
| `one_rung_limit_minus_guarded_mix` | 3-seed mean | +2.08 pp | +2.55 pp | +0.26 | +224.8 |
| `one_rung_limit_minus_guarded_mix` | seed 46 | +1.63 pp | +2.39 pp | +0.27 | +236.1 |
| `one_rung_limit_minus_guarded_mix` | seed 146 | +2.37 pp | +2.64 pp | +0.27 | +213.2 |
| `one_rung_limit_minus_guarded_mix` | seed 246 | +2.23 pp | +2.62 pp | +0.25 | +224.9 |
| `fsrs_default_minus_ladder` | 3-seed mean | -7.05 pp | -9.13 pp | -0.66 | -840.0 |
| `fsrs_default_minus_ladder` | seed 46 | -6.21 pp | -8.44 pp | -0.54 | -854.7 |
| `fsrs_default_minus_ladder` | seed 146 | -7.43 pp | -9.33 pp | -0.70 | -856.3 |
| `fsrs_default_minus_ladder` | seed 246 | -7.52 pp | -9.62 pp | -0.73 | -809.0 |
| `fsrs_fitted_minus_ladder` | 3-seed mean | -5.69 pp | -7.60 pp | -0.30 | -608.1 |
| `fsrs_fitted_minus_ladder` | seed 46 | -4.91 pp | -6.81 pp | -0.20 | -591.5 |
| `fsrs_fitted_minus_ladder` | seed 146 | -6.72 pp | -8.73 pp | -0.47 | -648.9 |
| `fsrs_fitted_minus_ladder` | seed 246 | -5.45 pp | -7.25 pp | -0.22 | -583.8 |
| `guarded_mix_minus_ladder` | 3-seed mean | -3.91 pp | -4.32 pp | -0.32 | -454.2 |
| `guarded_mix_minus_ladder` | seed 46 | -3.17 pp | -4.00 pp | -0.27 | -472.7 |
| `guarded_mix_minus_ladder` | seed 146 | -4.33 pp | -4.54 pp | -0.39 | -458.1 |
| `guarded_mix_minus_ladder` | seed 246 | -4.24 pp | -4.42 pp | -0.29 | -431.7 |
| `one_rung_limit_minus_ladder` | 3-seed mean | -1.83 pp | -1.77 pp | -0.05 | -229.4 |
| `one_rung_limit_minus_ladder` | seed 46 | -1.53 pp | -1.61 pp | -0.01 | -236.6 |
| `one_rung_limit_minus_ladder` | seed 146 | -1.96 pp | -1.90 pp | -0.11 | -244.9 |
| `one_rung_limit_minus_ladder` | seed 246 | -2.01 pp | -1.80 pp | -0.04 | -206.8 |

## Actual Gap Counts Across All Seeds (Simulated Students)

| Source / Arm | 1–7 days | 8–21 days | 22–27 days | >=28 days |
| --- | ---: | ---: | ---: | ---: |
| `calibration` (prescheduled) | 9,504 | 9,504 | 0 | 9,504 |
| `ladder` (scored actual) | 29,144 | 40,130 | 5,470 | 16,155 |
| `fsrs_default` (scored actual) | 36,585 | 29,618 | 5,536 | 12,909 |
| `fsrs_fitted` (scored actual) | 37,405 | 32,489 | 5,416 | 12,780 |
| `guarded_mix` (scored actual) | 34,029 | 32,019 | 5,004 | 16,839 |
| `one_rung_limit` (scored actual) | 31,997 | 36,425 | 5,588 | 16,388 |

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
