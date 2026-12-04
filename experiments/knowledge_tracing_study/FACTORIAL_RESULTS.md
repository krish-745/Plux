# Factorial experiment results

**Exploratory screening only.** The empirical-bag generator failed the provisional observational fidelity gate; the separate closed-loop worlds have not established chronological or causal fidelity. These results must not be used to select a production winner.

## Real learner forecast matrix

48 combinations: three item initializations × two assumed guessing floors × eight predictors. Each arm used 33 held-out learners; the scores concern next-answer prediction on observed paths, with source ordering and help status unverified.

| Calibration / assumed guess floor | Predictor | Responses | Brier | Log loss |
| --- | --- | ---: | ---: | ---: |
| joint_1pl/guess_0 | bkt_default | 1488 | 0.3070 | 0.8823 |
| joint_1pl/guess_0 | bkt_fitted | 1488 | 0.2354 | 0.6636 |
| joint_1pl/guess_0 | fast_elo | 1488 | 0.2024 | 0.5880 |
| joint_1pl/guess_0 | grid_irt | 1488 | 0.2019 | 0.5867 |
| joint_1pl/guess_0 | laplace_v055 | 1488 | 0.2010 | 0.5847 |
| joint_1pl/guess_0 | laplace_v1 | 1488 | 0.2018 | 0.5866 |
| joint_1pl/guess_0 | lkt | 1488 | 0.1976 | 0.5766 |
| joint_1pl/guess_0 | pfa | 1488 | 0.1982 | 0.5781 |
| joint_1pl/guess_0.25 | bkt_default | 1488 | 0.2544 | 0.7170 |
| joint_1pl/guess_0.25 | bkt_fitted | 1488 | 0.2335 | 0.6598 |
| joint_1pl/guess_0.25 | fast_elo | 1488 | 0.2002 | 0.5832 |
| joint_1pl/guess_0.25 | grid_irt | 1488 | 0.2004 | 0.5833 |
| joint_1pl/guess_0.25 | laplace_v055 | 1488 | 0.2000 | 0.5824 |
| joint_1pl/guess_0.25 | laplace_v1 | 1488 | 0.2006 | 0.5838 |
| joint_1pl/guess_0.25 | lkt | 1488 | 0.1985 | 0.5790 |
| joint_1pl/guess_0.25 | pfa | 1488 | 0.1988 | 0.5800 |
| neutral/guess_0 | bkt_default | 1488 | 0.3070 | 0.8823 |
| neutral/guess_0 | bkt_fitted | 1488 | 0.2354 | 0.6636 |
| neutral/guess_0 | fast_elo | 1488 | 0.2457 | 0.6854 |
| neutral/guess_0 | grid_irt | 1488 | 0.2444 | 0.6825 |
| neutral/guess_0 | laplace_v055 | 1488 | 0.2437 | 0.6807 |
| neutral/guess_0 | laplace_v1 | 1488 | 0.2442 | 0.6820 |
| neutral/guess_0 | lkt | 1488 | 0.2330 | 0.6588 |
| neutral/guess_0 | pfa | 1488 | 0.2338 | 0.6604 |
| neutral/guess_0.25 | bkt_default | 1488 | 0.2544 | 0.7170 |
| neutral/guess_0.25 | bkt_fitted | 1488 | 0.2335 | 0.6598 |
| neutral/guess_0.25 | fast_elo | 1488 | 0.2353 | 0.6644 |
| neutral/guess_0.25 | grid_irt | 1488 | 0.2339 | 0.6614 |
| neutral/guess_0.25 | laplace_v055 | 1488 | 0.2333 | 0.6597 |
| neutral/guess_0.25 | laplace_v1 | 1488 | 0.2339 | 0.6613 |
| neutral/guess_0.25 | lkt | 1488 | 0.2333 | 0.6595 |
| neutral/guess_0.25 | pfa | 1488 | 0.2339 | 0.6607 |
| raw_shrunk/guess_0 | bkt_default | 1488 | 0.3070 | 0.8823 |
| raw_shrunk/guess_0 | bkt_fitted | 1488 | 0.2354 | 0.6636 |
| raw_shrunk/guess_0 | fast_elo | 1488 | 0.2016 | 0.5865 |
| raw_shrunk/guess_0 | grid_irt | 1488 | 0.2024 | 0.5891 |
| raw_shrunk/guess_0 | laplace_v055 | 1488 | 0.2005 | 0.5851 |
| raw_shrunk/guess_0 | laplace_v1 | 1488 | 0.2021 | 0.5886 |
| raw_shrunk/guess_0 | lkt | 1488 | 0.1978 | 0.5774 |
| raw_shrunk/guess_0 | pfa | 1488 | 0.1984 | 0.5789 |
| raw_shrunk/guess_0.25 | bkt_default | 1488 | 0.2544 | 0.7170 |
| raw_shrunk/guess_0.25 | bkt_fitted | 1488 | 0.2335 | 0.6598 |
| raw_shrunk/guess_0.25 | fast_elo | 1488 | 0.2038 | 0.5915 |
| raw_shrunk/guess_0.25 | grid_irt | 1488 | 0.2047 | 0.5935 |
| raw_shrunk/guess_0.25 | laplace_v055 | 1488 | 0.2041 | 0.5919 |
| raw_shrunk/guess_0.25 | laplace_v1 | 1488 | 0.2048 | 0.5938 |
| raw_shrunk/guess_0.25 | lkt | 1488 | 0.1985 | 0.5792 |
| raw_shrunk/guess_0.25 | pfa | 1488 | 0.1988 | 0.5803 |

### Held-out learner and item scenarios

The held-out-item scenario uses distinct learner and item partitions. The source does not establish course identifiers, so a cold-course result is unavailable. Both scenarios inherit the ordering and assistance limitations above.

| Predictor | Cold learner Brier | Held-out item Brier | Held-out item events |
| --- | ---: | ---: | ---: |
| bkt_default | 0.3070 | 0.3067 | 203 |
| bkt_fitted | 0.2363 | 0.2442 | 203 |
| fast_elo | 0.2024 | 0.2558 | 203 |
| grid_irt | 0.2019 | 0.2541 | 203 |
| laplace_v055 | 0.2010 | 0.2524 | 203 |
| laplace_v1 | 0.2018 | 0.2540 | 203 |
| lkt | 0.1985 | 0.2492 | 203 |
| pfa | 0.1990 | 0.2491 | 203 |
| time_lkt | 0.1985 | 0.2493 | 203 |

## Empirical synthetic fixed-log sensitivity

The same 48 forecast combinations were run on three independently seeded draws from the real-training-fitted empirical bag generator. Item order is invented and the generator fails the provisional fidelity gate. These scores measure prediction of that generator’s responses, not real learning. The same matrix also ran on three draws from the structured empirical generator; both generators remain unvalidated for temporal or causal use.

| Calibration / assumed guess floor | Predictor | Empirical bag Brier | Structured bag Brier |
| --- | --- | ---: | ---: |
| joint_1pl/guess_0 | bkt_default | 0.3393 | 0.3249 |
| joint_1pl/guess_0 | bkt_fitted | 0.2437 | 0.2436 |
| joint_1pl/guess_0 | fast_elo | 0.2137 | 0.2028 |
| joint_1pl/guess_0 | grid_irt | 0.2122 | 0.2020 |
| joint_1pl/guess_0 | laplace_v055 | 0.2093 | 0.2013 |
| joint_1pl/guess_0 | laplace_v1 | 0.2122 | 0.2021 |
| joint_1pl/guess_0 | lkt | 0.2052 | 0.2015 |
| joint_1pl/guess_0 | pfa | 0.2052 | 0.2014 |
| joint_1pl/guess_0.25 | bkt_default | 0.2781 | 0.2588 |
| joint_1pl/guess_0.25 | bkt_fitted | 0.2437 | 0.2422 |
| joint_1pl/guess_0.25 | fast_elo | 0.2164 | 0.2089 |
| joint_1pl/guess_0.25 | grid_irt | 0.2157 | 0.2097 |
| joint_1pl/guess_0.25 | laplace_v055 | 0.2150 | 0.2106 |
| joint_1pl/guess_0.25 | laplace_v1 | 0.2164 | 0.2102 |
| joint_1pl/guess_0.25 | lkt | 0.2065 | 0.2027 |
| joint_1pl/guess_0.25 | pfa | 0.2065 | 0.2028 |
| neutral/guess_0 | bkt_default | 0.3393 | 0.3249 |
| neutral/guess_0 | bkt_fitted | 0.2437 | 0.2436 |
| neutral/guess_0 | fast_elo | 0.2587 | 0.2462 |
| neutral/guess_0 | grid_irt | 0.2560 | 0.2451 |
| neutral/guess_0 | laplace_v055 | 0.2530 | 0.2442 |
| neutral/guess_0 | laplace_v1 | 0.2559 | 0.2450 |
| neutral/guess_0 | lkt | 0.2437 | 0.2410 |
| neutral/guess_0 | pfa | 0.2436 | 0.2409 |
| neutral/guess_0.25 | bkt_default | 0.2781 | 0.2588 |
| neutral/guess_0.25 | bkt_fitted | 0.2437 | 0.2422 |
| neutral/guess_0.25 | fast_elo | 0.2513 | 0.2428 |
| neutral/guess_0.25 | grid_irt | 0.2483 | 0.2421 |
| neutral/guess_0.25 | laplace_v055 | 0.2471 | 0.2426 |
| neutral/guess_0.25 | laplace_v1 | 0.2489 | 0.2426 |
| neutral/guess_0.25 | lkt | 0.2437 | 0.2410 |
| neutral/guess_0.25 | pfa | 0.2436 | 0.2410 |
| raw_shrunk/guess_0 | bkt_default | 0.3393 | 0.3249 |
| raw_shrunk/guess_0 | bkt_fitted | 0.2437 | 0.2436 |
| raw_shrunk/guess_0 | fast_elo | 0.2140 | 0.2035 |
| raw_shrunk/guess_0 | grid_irt | 0.2129 | 0.2035 |
| raw_shrunk/guess_0 | laplace_v055 | 0.2097 | 0.2023 |
| raw_shrunk/guess_0 | laplace_v1 | 0.2129 | 0.2035 |
| raw_shrunk/guess_0 | lkt | 0.2054 | 0.2016 |
| raw_shrunk/guess_0 | pfa | 0.2054 | 0.2016 |
| raw_shrunk/guess_0.25 | bkt_default | 0.2781 | 0.2588 |
| raw_shrunk/guess_0.25 | bkt_fitted | 0.2437 | 0.2422 |
| raw_shrunk/guess_0.25 | fast_elo | 0.2191 | 0.2123 |
| raw_shrunk/guess_0.25 | grid_irt | 0.2186 | 0.2135 |
| raw_shrunk/guess_0.25 | laplace_v055 | 0.2180 | 0.2144 |
| raw_shrunk/guess_0.25 | laplace_v1 | 0.2193 | 0.2140 |
| raw_shrunk/guess_0.25 | lkt | 0.2066 | 0.2027 |
| raw_shrunk/guess_0.25 | pfa | 0.2066 | 0.2029 |

## Integrated synthetic screen

128 combinations, each evaluated in 24 scenarios (three seeds × four world families × two memory models). Each scenario has one synthetic learner with three skills; the 3,072 arm-scenario runs are paired, not 3,072 independent learners. Each arm receives 30 unit-cost action slots and the same nine sealed final probes.

The axes are routing (fixed/target), belief (Elo/grid/PFA/LKT), item initialization (neutral/illustrative authored), proof (fixed/grid), and review (round-robin/ladder/Leitner/FSRS). This is the complete Cartesian product **of these implemented choices only**, not of every candidate in the plan. Fixed proof and review slots and equal unit costs are simplifications.

| Factor | Choice | Mean fresh accuracy | Range across configurations | Mean first proofs / scenario |
| --- | --- | ---: | ---: | ---: |
| routing | fixed | 0.465 | 0.458–0.468 | 0.729 |
| routing | target | 0.460 | 0.454–0.468 | 0.614 |
| belief | elo | 0.463 | 0.454–0.468 | 0.618 |
| belief | grid | 0.462 | 0.454–0.468 | 0.620 |
| belief | lkt | 0.463 | 0.454–0.468 | 0.724 |
| belief | pfa | 0.463 | 0.454–0.468 | 0.724 |
| calibration | authored | 0.460 | 0.454–0.468 | 0.614 |
| calibration | neutral | 0.465 | 0.458–0.468 | 0.729 |
| proof | fixed | 0.463 | 0.454–0.468 | 0.105 |
| proof | grid | 0.463 | 0.454–0.468 | 1.238 |
| review | fsrs | 0.461 | 0.454–0.468 | 0.672 |
| review | ladder | 0.465 | 0.454–0.468 | 0.672 |
| review | leitner | 0.463 | 0.454–0.468 | 0.671 |
| review | round_robin | 0.463 | 0.454–0.468 | 0.672 |

These marginal numbers average correlated configurations and scenarios; they are descriptive, not independent estimates or evidence of statistical superiority. Full per-configuration and per-run records are in `results_integrated_matrix.json`. The per-arm paired bootstrap resamples only three seed clusters and cannot establish precision.

## Review and proof stress tests

The separate due-only review matrix uses equal **available** budget; actual spending can differ. Numbers below are expected success on fresh delayed toy probes, not learner outcomes.

| Review policy | Mean expected fresh score | Mean time units spent |
| --- | ---: | ---: |
| round_robin | 0.3865 | 60.00 |
| ladder | 0.3853 | 58.83 |
| reset_ladder | 0.3866 | 59.42 |
| leitner | 0.3858 | 60.00 |
| sm2 | 0.3827 | 59.29 |
| fsrs | 0.3863 | 58.50 |
| hlr_assumed | 0.3865 | 60.00 |

### Expanded integrated proof combinations

The extended screen includes 2940 combinations and 70560 arm-scenario runs: 15 proof settings × seven beliefs × two routing modes × two item initializations × seven review policies. Each configuration shares 24 paired scenarios, not independent real learners. Not every planned candidate is in this matrix.

| Proof setting | Mean final fresh accuracy | Mean first proofs per scenario |
| --- | ---: | ---: |
| bernoulli_e | 0.4633 | 0.000 |
| beta_binomial | 0.4633 | 0.000 |
| conservative_elo | 0.4633 | 0.000 |
| elo | 0.4636 | 0.037 |
| fixed | 0.4632 | 0.074 |
| glr | 0.4633 | 0.000 |
| grid | 0.4640 | 1.258 |
| guess_aware_elo | 0.4636 | 0.037 |
| hoeffding | 0.4633 | 0.000 |
| mixture_e | 0.4633 | 0.000 |
| parallel_elo | 0.4633 | 0.000 |
| sprt | 0.4633 | 0.000 |
| streak | 0.4633 | 0.000 |
| two_state | 0.4632 | 0.068 |
| wilson | 0.4633 | 0.000 |

The separate proof matrix compares 17 gate configurations across four synthetic worlds and three seeds. False-proof and nonmaster false-positive denominators are reported separately in `results_proof_matrix.json`. Some worlds lack mastered reference cases, so their coverage is undefined.

## Real-data retention proxy

On a deterministic learner sample spanning 6,123,270 source rows, 301 held-out repeated-item events from 55 learners were scored. HLR Brier was 0.2391 and time-logistic Brier was 0.2043. The target is whether the recorded score equals one, which mixes correctness and assistance; time-zone and selection issues remain. These numbers do not compare actual review schedules.

## Fidelity and interpretation

The observational empirical-bag generator passed all four provisional distribution checks on 0 of 3 seeds. Thresholds were derived from train/development variation with explicit sensitivity floors; prior pilots had already examined the data. They are not expert-approved fidelity criteria, and the generator has no validated time, learning, intervention, or transfer process.
The structured empirical generator passed all four on 0 of 3 seeds; repeat-item behavior missed the provisional threshold on every seed.

Real logs cannot reveal outcomes for questions or review times learners did not receive. Additional plan candidates, calibrated simulated learning dynamics, and confirmatory held-out integrated evaluations remain outstanding; see `COVERAGE.md`.
