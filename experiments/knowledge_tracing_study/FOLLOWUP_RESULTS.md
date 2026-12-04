# Additional experiment results

These are research comparisons. The provided logs do not establish all first-answer, assistance, chronology or independent mastery semantics. Synthetic worlds remain unvalidated for learning and counterfactual policies.

## ASSISTments composite-score replay

The input scan covered 6,123,270 source rows. The deterministic sample contributed 32 held-out learners; score 1 is predicted against any lower recorded score, including partial credit or assistance. This is a composite operational outcome, not independent mastery.

| Model | Test events | Brier | Log loss |
| --- | ---: | ---: | ---: |
| pfa | 2608 | 0.2044 | 0.5958 |
| lkt | 2608 | 0.2007 | 0.5868 |
| grid_irt | 2608 | 0.2062 | 0.5995 |
| laplace | 2608 | 0.2029 | 0.5920 |
| elo | 2608 | 0.2037 | 0.5940 |
| bkt_fitted | 2608 | 0.2268 | 0.6495 |

## FORGET-SE feature ablation

Item statistics were cross-fitted on training learners, models chosen on development learners, and results evaluated on held-out learners. The source ordering and score semantics remain unverified.

| Model | Test events | Brier | Log loss |
| --- | ---: | ---: | ---: |
| full | 1265 | 0.1895 | 0.5578 |
| no_item | 1265 | 0.2105 | 0.6088 |
| no_learner_history | 1265 | 0.1913 | 0.5620 |
| no_sequence_history | 1265 | 0.1903 | 0.5597 |
| no_recency | 1265 | 0.1918 | 0.5607 |
| intercept_only | 1265 | 0.2355 | 0.6638 |

There were 38 test learners and 322 reserved-item test observations. See the JSON receipt for paired learner-bootstrap intervals and item-stratum outcomes.

## Mastery-gate stress test

The expanded fixed-path proof comparison uses 3 seeds and 500 learners in each world per seed. Its true/false labels use a synthetic fresh-item criterion, not actual mastery. Worlds with no simulated masters have undefined coverage; see the full receipt.

| World | Gate | Proofs | False-proof fraction | Coverage |
| --- | --- | ---: | ---: | ---: |
| continuous | fixed_4_of_5 | 1151 | 0.9583 | 0.9600 |
| continuous | streak_4 | 755 | 0.9457 | 0.8200 |
| continuous | grid | 0 | undefined | 0.0000 |
| continuous | elo | 920 | 0.9500 | 0.9200 |
| continuous | guess_aware_elo | 365 | 0.9205 | 0.5800 |
| continuous | sprt | 0 | undefined | 0.0000 |
| continuous | mixture_e | 0 | undefined | 0.0000 |
| continuous | beta_binomial | 76 | 0.9342 | 0.1000 |
| continuous | wilson | 82 | 0.9146 | 0.1400 |
| continuous | hoeffding | 0 | undefined | 0.0000 |
| continuous | bernoulli_e | 2 | 0.5000 | 0.0200 |
| continuous | two_state | 463 | 0.9352 | 0.6000 |
| continuous | glr | 0 | undefined | 0.0000 |
| continuous | uncertain_grid | 0 | undefined | 0.0000 |
| continuous | parallel_elo | 205 | 0.9366 | 0.2600 |
| continuous | conservative_elo | 15 | 0.7333 | 0.0800 |
| continuous | dina | 147 | 0.9184 | 0.2400 |
| competency | fixed_4_of_5 | 504 | 0.9782 | 1.0000 |
| competency | streak_4 | 286 | 0.9650 | 0.9091 |
| competency | grid | 0 | undefined | 0.0000 |
| competency | elo | 341 | 0.9677 | 1.0000 |
| competency | guess_aware_elo | 105 | 0.9429 | 0.5455 |
| competency | sprt | 0 | undefined | 0.0000 |
| competency | mixture_e | 0 | undefined | 0.0000 |
| competency | beta_binomial | 26 | 0.8846 | 0.2727 |
| competency | wilson | 27 | 0.8889 | 0.2727 |
| competency | hoeffding | 0 | undefined | 0.0000 |
| competency | bernoulli_e | 2 | 1.0000 | 0.0000 |
| competency | two_state | 171 | 0.9649 | 0.5455 |
| competency | glr | 0 | undefined | 0.0000 |
| competency | uncertain_grid | 0 | undefined | 0.0000 |
| competency | parallel_elo | 76 | 0.9605 | 0.2727 |
| competency | conservative_elo | 8 | 0.7500 | 0.1818 |
| competency | dina | 43 | 0.9302 | 0.2727 |
| memorizer | fixed_4_of_5 | 171 | 1.0000 | undefined |
| memorizer | streak_4 | 67 | 1.0000 | undefined |
| memorizer | grid | 0 | undefined | undefined |
| memorizer | elo | 56 | 1.0000 | undefined |
| memorizer | guess_aware_elo | 7 | 1.0000 | undefined |
| memorizer | sprt | 0 | undefined | undefined |
| memorizer | mixture_e | 0 | undefined | undefined |
| memorizer | beta_binomial | 0 | undefined | undefined |
| memorizer | wilson | 0 | undefined | undefined |
| memorizer | hoeffding | 0 | undefined | undefined |
| memorizer | bernoulli_e | 0 | undefined | undefined |
| memorizer | two_state | 24 | 1.0000 | undefined |
| memorizer | glr | 0 | undefined | undefined |
| memorizer | uncertain_grid | 0 | undefined | undefined |
| memorizer | parallel_elo | 3 | 1.0000 | undefined |
| memorizer | conservative_elo | 0 | undefined | undefined |
| memorizer | dina | 0 | undefined | undefined |
| no_learning | fixed_4_of_5 | 1149 | 0.9617 | 0.9167 |
| no_learning | streak_4 | 745 | 0.9517 | 0.7500 |
| no_learning | grid | 0 | undefined | 0.0000 |
| no_learning | elo | 885 | 0.9537 | 0.8542 |
| no_learning | guess_aware_elo | 337 | 0.9199 | 0.5625 |
| no_learning | sprt | 0 | undefined | 0.0000 |
| no_learning | mixture_e | 0 | undefined | 0.0000 |
| no_learning | beta_binomial | 74 | 0.9054 | 0.1458 |
| no_learning | wilson | 80 | 0.9125 | 0.1458 |
| no_learning | hoeffding | 0 | undefined | 0.0000 |
| no_learning | bernoulli_e | 2 | 1.0000 | 0.0000 |
| no_learning | two_state | 457 | 0.9365 | 0.6042 |
| no_learning | glr | 0 | undefined | 0.0000 |
| no_learning | uncertain_grid | 0 | undefined | 0.0000 |
| no_learning | parallel_elo | 221 | 0.9231 | 0.3542 |
| no_learning | conservative_elo | 21 | 0.9048 | 0.0417 |
| no_learning | dina | 154 | 0.9221 | 0.2500 |

False-proof fraction is the proportion of issued proofs below the chosen synthetic reference threshold; coverage is the proportion of simulated reference masters issued proof. See the JSON for counts and intervals; these controls are not a verified M00–M17 mapping.

## Review-policy follow-up

FSRS scale was selected from 5 values on separate training seeds; the selected scale was 0.25. Only scale was fitted, not the full FSRS weights. The historical D017 transition is approximated with simplified eligibility and remediation. Test results use separate seeds; due-only and matched-spend conditions are reported separately in the JSON receipt.

| Mode | World | Memory | Policy | Fresh accuracy | 95% paired difference vs D017 |
| --- | --- | --- | --- | ---: | ---: |
| due_only | continuous | power | d017 | 0.5542 | +0.0000 to +0.0000 |
| due_only | continuous | power | fsrs_stock | 0.5278 | -0.0431 to -0.0111 |
| due_only | continuous | power | fsrs_fitted | 0.5486 | -0.0194 to +0.0083 |
| due_only | continuous | power | round_robin | 0.5556 | -0.0097 to +0.0111 |
| due_only | continuous | mixture | d017 | 0.5236 | +0.0000 to +0.0000 |
| due_only | continuous | mixture | fsrs_stock | 0.5000 | -0.0403 to -0.0069 |
| due_only | continuous | mixture | fsrs_fitted | 0.5278 | -0.0056 to +0.0139 |
| due_only | continuous | mixture | round_robin | 0.5278 | -0.0056 to +0.0153 |
| due_only | competency | power | d017 | 0.4264 | +0.0000 to +0.0000 |
| due_only | competency | power | fsrs_stock | 0.4000 | -0.0500 to -0.0028 |
| due_only | competency | power | fsrs_fitted | 0.4250 | -0.0139 to +0.0111 |
| due_only | competency | power | round_robin | 0.4361 | -0.0014 to +0.0222 |
| due_only | competency | mixture | d017 | 0.3764 | +0.0000 to +0.0000 |
| due_only | competency | mixture | fsrs_stock | 0.3569 | -0.0389 to -0.0014 |
| due_only | competency | mixture | fsrs_fitted | 0.3778 | -0.0139 to +0.0139 |
| due_only | competency | mixture | round_robin | 0.3889 | +0.0000 to +0.0278 |
| due_only | memorizer | power | d017 | 0.2194 | +0.0000 to +0.0000 |
| due_only | memorizer | power | fsrs_stock | 0.2181 | -0.0042 to +0.0000 |
| due_only | memorizer | power | fsrs_fitted | 0.2167 | -0.0069 to +0.0000 |
| due_only | memorizer | power | round_robin | 0.2181 | -0.0042 to +0.0000 |
| due_only | memorizer | mixture | d017 | 0.2153 | +0.0000 to +0.0000 |
| due_only | memorizer | mixture | fsrs_stock | 0.2097 | -0.0125 to +0.0000 |
| due_only | memorizer | mixture | fsrs_fitted | 0.2139 | -0.0042 to +0.0000 |
| due_only | memorizer | mixture | round_robin | 0.2153 | +0.0000 to +0.0000 |
| due_only | no_learning | power | d017 | 0.4306 | +0.0000 to +0.0000 |
| due_only | no_learning | power | fsrs_stock | 0.4306 | +0.0000 to +0.0000 |
| due_only | no_learning | power | fsrs_fitted | 0.4306 | +0.0000 to +0.0000 |
| due_only | no_learning | power | round_robin | 0.4306 | +0.0000 to +0.0000 |
| due_only | no_learning | mixture | d017 | 0.4208 | +0.0000 to +0.0000 |
| due_only | no_learning | mixture | fsrs_stock | 0.4208 | +0.0000 to +0.0000 |
| due_only | no_learning | mixture | fsrs_fitted | 0.4208 | +0.0000 to +0.0000 |
| due_only | no_learning | mixture | round_robin | 0.4208 | +0.0000 to +0.0000 |
| matched_spend | continuous | power | d017 | 0.5542 | +0.0000 to +0.0000 |
| matched_spend | continuous | power | fsrs_stock | 0.5389 | -0.0292 to -0.0014 |
| matched_spend | continuous | power | fsrs_fitted | 0.5514 | -0.0181 to +0.0139 |
| matched_spend | continuous | power | round_robin | 0.5556 | -0.0097 to +0.0111 |
| matched_spend | continuous | mixture | d017 | 0.5236 | +0.0000 to +0.0000 |
| matched_spend | continuous | mixture | fsrs_stock | 0.5139 | -0.0222 to +0.0014 |
| matched_spend | continuous | mixture | fsrs_fitted | 0.5333 | -0.0014 to +0.0208 |
| matched_spend | continuous | mixture | round_robin | 0.5278 | -0.0056 to +0.0153 |
| matched_spend | competency | power | d017 | 0.4264 | +0.0000 to +0.0000 |
| matched_spend | competency | power | fsrs_stock | 0.4028 | -0.0472 to +0.0000 |
| matched_spend | competency | power | fsrs_fitted | 0.4250 | -0.0139 to +0.0111 |
| matched_spend | competency | power | round_robin | 0.4361 | -0.0014 to +0.0222 |
| matched_spend | competency | mixture | d017 | 0.3764 | +0.0000 to +0.0000 |
| matched_spend | competency | mixture | fsrs_stock | 0.3639 | -0.0319 to +0.0042 |
| matched_spend | competency | mixture | fsrs_fitted | 0.3778 | -0.0139 to +0.0139 |
| matched_spend | competency | mixture | round_robin | 0.3889 | +0.0000 to +0.0278 |
| matched_spend | memorizer | power | d017 | 0.2194 | +0.0000 to +0.0000 |
| matched_spend | memorizer | power | fsrs_stock | 0.2194 | +0.0000 to +0.0000 |
| matched_spend | memorizer | power | fsrs_fitted | 0.2181 | -0.0056 to +0.0028 |
| matched_spend | memorizer | power | round_robin | 0.2181 | -0.0042 to +0.0000 |
| matched_spend | memorizer | mixture | d017 | 0.2167 | +0.0000 to +0.0000 |
| matched_spend | memorizer | mixture | fsrs_stock | 0.2153 | -0.0042 to +0.0000 |
| matched_spend | memorizer | mixture | fsrs_fitted | 0.2139 | -0.0069 to +0.0000 |
| matched_spend | memorizer | mixture | round_robin | 0.2153 | -0.0042 to +0.0000 |
| matched_spend | no_learning | power | d017 | 0.4306 | +0.0000 to +0.0000 |
| matched_spend | no_learning | power | fsrs_stock | 0.4306 | +0.0000 to +0.0000 |
| matched_spend | no_learning | power | fsrs_fitted | 0.4306 | +0.0000 to +0.0000 |
| matched_spend | no_learning | power | round_robin | 0.4306 | +0.0000 to +0.0000 |
| matched_spend | no_learning | mixture | d017 | 0.4208 | +0.0000 to +0.0000 |
| matched_spend | no_learning | mixture | fsrs_stock | 0.4208 | +0.0000 to +0.0000 |
| matched_spend | no_learning | mixture | fsrs_fitted | 0.4208 | +0.0000 to +0.0000 |
| matched_spend | no_learning | mixture | round_robin | 0.4208 | +0.0000 to +0.0000 |

## Synthetic fidelity

The development-only comparison selected the **independent** empirical bag generator. This is selection among available approximations, not proof of temporal, intervention or causal fidelity. Held-out observations and the comparison criteria are in the JSON receipt.

The remaining work and external evidence limitations are tracked in `COVERAGE.md`. No production winner or completed real-student validation is claimed.
