# I-p11-onboarding-v2: grades as the prior and mid-chain questions do not beat v1

Step B2 (Part 8). Same seed 0, 63 students, `python -m evals.onboarding --version 1|2`. Questions max 8 in every run.
v1 was run twice and gave identical numbers.

| run | tested RMSE, check | tested RMSE, no check | subject RMSE, check | subject RMSE, no check |
| --- | --- | --- | --- | --- |
| v1 | 0.2478 | 0.2434 | 0.2348 | 0.2383 |
| v2 (grades + mid-chain) | 0.2648 | 0.2793 (v1 start: 0.2690) | 0.2453 | 0.2472 (v1 start: 0.2389) |
| v2, grades only (no chain; one run, ablation) | 0.2519 | 0.2495 (v1 start: 0.2390) | 0.2491 | 0.2462 |

- Gain of the check over no check, on the asked topics: v1 -1.8% (the check is worse), v2 +5.2% (against its own baseline) or +1.6% (against v1's start). The plan bar is 20%. Neither passes it.
- v2's RMSE is higher than v1's on the asked topics (0.2648 vs 0.2478) and on the subject topics (0.2453 vs 0.2348). v2 does not beat v1, so **v1 stays the default** (`P1_ONBOARDING_V` unset = 1).
- The tested-topic sets differ between versions (mid-chain asks other topics), so the subject RMSE is the fairer column. It also favours v1.
- v2's headline gain over its baseline is mostly a worse baseline: the grade-based starting belief reads the hidden truth worse than the v1 one (0.2793 vs 0.2434, on different topic sets).
- The ablation suggests the grade prior is the weak part (grades only is already worse than v1), and mid-chain adds little on top. One run each, no seeds swept, so treat it as a lead.
- Caveat: the hidden truth is general ability plus noise on most topics (see the eval note), so grade-level priors may be hard to score fairly here.
- The integrator's v1 baseline (0.2529 vs 0.2547) differs from this run's (0.2478 vs 0.2434); both are deterministic, cause not traced.

Left in place, off by default: the v2 code, tests, `--version`, `--out`, `P1_EVAL_DB`. Not done: web page sending grades and CGPA.
