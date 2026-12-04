# Fitted memory-policy follow-up

These comparisons use simulated learners only. The generators have not been validated for real learning or counterfactual scheduling. The D017 arm is an approximation.

Models were fitted on 5,142 fixed-schedule repeat events; regularization was chosen on 2,596 repeat events from different seeds. The test has 20 separate seeds per world and memory form.

The HLR-style model uses Bernoulli loss and the logistic model uses elapsed time and past item outcomes. A policy schedules the first integer day predicted at or below 0.7 recall, with a bounded horizon. The threshold is illustrative. Due-only uses the same available budget; matched-spend forces early reviews when necessary. The controls assume equal activity costs and simplified remediation.

| Mode | World | Memory | Policy | Fresh accuracy | Difference vs D017 (95% paired interval) | Spend |
| --- | --- | --- | --- | ---: | ---: | ---: |
| due_only | continuous | power | d017 | 0.5542 | +0.0000 to +0.0000 | 60.0 |
| due_only | continuous | power | hlr | 0.5583 | -0.0056 to +0.0139 | 60.0 |
| due_only | continuous | power | time_logistic | 0.5556 | -0.0097 to +0.0111 | 60.0 |
| due_only | continuous | mixture | d017 | 0.5236 | +0.0000 to +0.0000 | 60.0 |
| due_only | continuous | mixture | hlr | 0.5236 | -0.0083 to +0.0083 | 60.0 |
| due_only | continuous | mixture | time_logistic | 0.5278 | -0.0056 to +0.0153 | 60.0 |
| due_only | competency | power | d017 | 0.4264 | +0.0000 to +0.0000 | 60.0 |
| due_only | competency | power | hlr | 0.4278 | -0.0028 to +0.0056 | 60.0 |
| due_only | competency | power | time_logistic | 0.4361 | -0.0014 to +0.0222 | 60.0 |
| due_only | competency | mixture | d017 | 0.3764 | +0.0000 to +0.0000 | 60.0 |
| due_only | competency | mixture | hlr | 0.3764 | -0.0069 to +0.0083 | 60.0 |
| due_only | competency | mixture | time_logistic | 0.3889 | +0.0000 to +0.0278 | 60.0 |
| due_only | memorizer | power | d017 | 0.2194 | +0.0000 to +0.0000 | 59.7 |
| due_only | memorizer | power | hlr | 0.2208 | +0.0000 to +0.0042 | 60.0 |
| due_only | memorizer | power | time_logistic | 0.2181 | -0.0042 to +0.0000 | 60.0 |
| due_only | memorizer | mixture | d017 | 0.2153 | +0.0000 to +0.0000 | 59.9 |
| due_only | memorizer | mixture | hlr | 0.2153 | +0.0000 to +0.0000 | 60.0 |
| due_only | memorizer | mixture | time_logistic | 0.2153 | +0.0000 to +0.0000 | 60.0 |
| due_only | no_learning | power | d017 | 0.4306 | +0.0000 to +0.0000 | 60.0 |
| due_only | no_learning | power | hlr | 0.4306 | +0.0000 to +0.0000 | 60.0 |
| due_only | no_learning | power | time_logistic | 0.4306 | +0.0000 to +0.0000 | 60.0 |
| due_only | no_learning | mixture | d017 | 0.4208 | +0.0000 to +0.0000 | 60.0 |
| due_only | no_learning | mixture | hlr | 0.4208 | +0.0000 to +0.0000 | 60.0 |
| due_only | no_learning | mixture | time_logistic | 0.4208 | +0.0000 to +0.0000 | 60.0 |
| matched_spend | continuous | power | d017 | 0.5542 | +0.0000 to +0.0000 | 60.0 |
| matched_spend | continuous | power | hlr | 0.5583 | -0.0056 to +0.0139 | 60.0 |
| matched_spend | continuous | power | time_logistic | 0.5556 | -0.0097 to +0.0111 | 60.0 |
| matched_spend | continuous | mixture | d017 | 0.5236 | +0.0000 to +0.0000 | 60.0 |
| matched_spend | continuous | mixture | hlr | 0.5236 | -0.0083 to +0.0083 | 60.0 |
| matched_spend | continuous | mixture | time_logistic | 0.5278 | -0.0056 to +0.0153 | 60.0 |
| matched_spend | competency | power | d017 | 0.4264 | +0.0000 to +0.0000 | 60.0 |
| matched_spend | competency | power | hlr | 0.4278 | -0.0028 to +0.0056 | 60.0 |
| matched_spend | competency | power | time_logistic | 0.4361 | -0.0014 to +0.0222 | 60.0 |
| matched_spend | competency | mixture | d017 | 0.3764 | +0.0000 to +0.0000 | 60.0 |
| matched_spend | competency | mixture | hlr | 0.3764 | -0.0069 to +0.0083 | 60.0 |
| matched_spend | competency | mixture | time_logistic | 0.3889 | +0.0000 to +0.0278 | 60.0 |
| matched_spend | memorizer | power | d017 | 0.2194 | +0.0000 to +0.0000 | 60.0 |
| matched_spend | memorizer | power | hlr | 0.2208 | +0.0000 to +0.0042 | 60.0 |
| matched_spend | memorizer | power | time_logistic | 0.2181 | -0.0042 to +0.0000 | 60.0 |
| matched_spend | memorizer | mixture | d017 | 0.2167 | +0.0000 to +0.0000 | 60.0 |
| matched_spend | memorizer | mixture | hlr | 0.2153 | -0.0042 to +0.0000 | 60.0 |
| matched_spend | memorizer | mixture | time_logistic | 0.2153 | -0.0042 to +0.0000 | 60.0 |
| matched_spend | no_learning | power | d017 | 0.4306 | +0.0000 to +0.0000 | 60.0 |
| matched_spend | no_learning | power | hlr | 0.4306 | +0.0000 to +0.0000 | 60.0 |
| matched_spend | no_learning | power | time_logistic | 0.4306 | +0.0000 to +0.0000 | 60.0 |
| matched_spend | no_learning | mixture | d017 | 0.4208 | +0.0000 to +0.0000 | 60.0 |
| matched_spend | no_learning | mixture | hlr | 0.4208 | +0.0000 to +0.0000 | 60.0 |
| matched_spend | no_learning | mixture | time_logistic | 0.4208 | +0.0000 to +0.0000 | 60.0 |

Intervals resample paired test seeds within each world; they do not account for uncertainty about the simulator. Full parameters, burden and backlog metrics are in `results_review_memory_followup.json`.

## Real-data repeat-score forecasting

A deterministic 1-in-50 learner sample of the ASSISTments archive produced 497 held-out repeat events from 32 learners. The target is a recorded score of one, not verified unassisted first-answer recall. Train, development and test learners are disjoint; regularization is chosen on development. The multiscale model uses DAS3H-inspired skill time-window counts, not full DAS3H.

| Model | Test events | Brier | Log loss |
| --- | ---: | ---: | ---: |
| hlr | 497 | 0.2626 | 1.1650 |
| time_logistic | 497 | 0.1973 | 0.5817 |
| multiscale | 497 | 0.1765 | 0.5280 |

Timestamps have unknown timezone and may be inaccurate; score semantics, selection into repeat practice, missing histories and a small learner sample limit interpretation. The model comparison is observational and cannot show scheduling or learning effects. See `results_temporal_real_followup.json` for learner-bootstrap intervals, selections and counts.
