# Independent student simulator: accumulating item calibration

This is a controlled synthetic experiment, not verified evidence about real student learning. The student environment has no imports from any tested routing algorithm. It creates item demands, student responses, and changes in learner state independently of the routing arm.

The only real-data input is the FORGET-SE training score-one rate, 0.5905 from 5316 eligible events. It is used to parameterize the simulator, not to establish fidelity.

## How data accumulate

An independent background population answers randomly selected questions. After each milestone, an anchored 1PL calibration is refitted on all background responses available so far and a frozen item snapshot is published. Test learners never enter this calibration. Each test learner completes 24 practice actions; every four actions the next snapshot becomes available. IRT replays prior answers against the current snapshot. Twelve separate fresh questions assess the resulting learner.

Background learners per snapshot: 0, 8, 24, 64, 160, 320. Test: 3 seeds, 60 learners per seed and world. The memorizer family is held out from both LKT training and handoff-rule selection.

## Does item calibration improve?

Centered item-difficulty RMSE compares the estimates with simulator-only hidden item demands; lower is better. These demands are not visible to the routing policies. Means are over three test seeds.

| Background learners | Approx. responses per item | Rasch world RMSE | Nonlinear world RMSE | Memorizer world RMSE |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 0.0 | 0.8390 | 0.8390 | 0.8390 |
| 8 | 2.0 | 0.7534 | 0.7863 | 0.8740 |
| 24 | 6.0 | 0.6104 | 0.6375 | 0.8181 |
| 64 | 16.0 | 0.4573 | 0.5156 | 0.7191 |
| 160 | 40.0 | 0.3301 | 0.4180 | 0.6269 |
| 320 | 80.0 | 0.2805 | 0.2842 | 0.6314 |

## Prediction as both learner and item evidence accumulate

Each row below uses the same held-out questions for LKT and IRT. Brier score is lower-is-better. Later stages also have more learner answers, so these rows do not isolate the effect of item calibration alone.

| World | Background learners | Test events | LKT Brier | IRT Brier |
| --- | ---: | ---: | ---: | ---: |
| rasch | 0 | 720 | 0.2377 | 0.2428 |
| rasch | 8 | 720 | 0.2225 | 0.2245 |
| rasch | 24 | 720 | 0.2120 | 0.2141 |
| rasch | 64 | 720 | 0.2089 | 0.2074 |
| rasch | 160 | 720 | 0.1894 | 0.1922 |
| rasch | 320 | 720 | 0.1818 | 0.1805 |
| nonlinear | 0 | 720 | 0.2519 | 0.2472 |
| nonlinear | 8 | 720 | 0.2447 | 0.2437 |
| nonlinear | 24 | 720 | 0.2208 | 0.2217 |
| nonlinear | 64 | 720 | 0.2101 | 0.2119 |
| nonlinear | 160 | 720 | 0.2018 | 0.2025 |
| nonlinear | 320 | 720 | 0.2014 | 0.2000 |
| memorizer | 0 | 720 | 0.2710 | 0.2443 |
| memorizer | 8 | 720 | 0.2457 | 0.2347 |
| memorizer | 24 | 720 | 0.2401 | 0.2365 |
| memorizer | 64 | 720 | 0.2200 | 0.2239 |
| memorizer | 160 | 720 | 0.2279 | 0.2334 |
| memorizer | 320 | 720 | 0.2170 | 0.2211 |

## Do the routing policies improve fresh assessment?

All arms have the same initial simulated learners, bank, 24 practice opportunities and fresh probes. Worlds are summarized separately; the final average weights the three worlds equally.

| World | Policy | Learners | Fresh accuracy | Expected fresh accuracy | Online Brier | Switched | Paired difference vs LKT, 95% interval |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| rasch | LKT throughout | 180 | 0.6949 | 0.6789 | 0.2143 | 0.0% | +0.0000 to +0.0000 |
| rasch | IRT throughout | 180 | 0.6958 | 0.6793 | 0.2162 | 0.0% | -0.0019 to +0.0037 |
| rasch | Development-selected hybrid | 180 | 0.6949 | 0.6789 | 0.2143 | 0.0% | +0.0000 to +0.0000 |
| rasch | LKT → IRT sensitivity | 180 | 0.6963 | 0.6784 | 0.2181 | 100.0% | -0.0009 to +0.0046 |
| nonlinear | LKT throughout | 180 | 0.6579 | 0.6386 | 0.2250 | 0.0% | +0.0000 to +0.0000 |
| nonlinear | IRT throughout | 180 | 0.6556 | 0.6393 | 0.2261 | 0.0% | -0.0046 to -0.0005 |
| nonlinear | Development-selected hybrid | 180 | 0.6579 | 0.6386 | 0.2250 | 0.0% | +0.0000 to +0.0000 |
| nonlinear | LKT → IRT sensitivity | 180 | 0.6583 | 0.6388 | 0.2258 | 100.0% | -0.0019 to +0.0028 |
| memorizer | LKT throughout | 180 | 0.3319 | 0.3235 | 0.2476 | 0.0% | +0.0000 to +0.0000 |
| memorizer | IRT throughout | 180 | 0.3319 | 0.3235 | 0.2366 | 0.0% | +0.0000 to +0.0000 |
| memorizer | Development-selected hybrid | 180 | 0.3319 | 0.3235 | 0.2476 | 0.0% | +0.0000 to +0.0000 |
| memorizer | LKT → IRT sensitivity | 180 | 0.3319 | 0.3235 | 0.2493 | 100.0% | +0.0000 to +0.0000 |
| equal_world_average | LKT throughout | 540 | 0.5616 | 0.5470 | 0.2289 | 0.0% | +0.0000 to +0.0000 |
| equal_world_average | IRT throughout | 540 | 0.5611 | 0.5474 | 0.2263 | 0.0% | -0.0015 to +0.0006 |
| equal_world_average | Development-selected hybrid | 540 | 0.5616 | 0.5470 | 0.2289 | 0.0% | +0.0000 to +0.0000 |
| equal_world_average | LKT → IRT sensitivity | 540 | 0.5622 | 0.5469 | 0.2311 | 100.0% | -0.0006 to +0.0019 |

Development-selected handoff rule: **None** (`None` means do not switch). The separate sensitivity arm uses the best non-null development rule **[10, 2, 0.8]**, whose numbers mean minimum background exposures per item, minimum previously answered items meeting that exposure level, and maximum IRT variance. The sensitivity rule is exploratory.

## Limited real-data fidelity check

Held-out FORGET-SE learners with at least six eligible events: 33; mean score for their first six events: 0.5859. The synthetic background means below use the first six answers of each background learner; this single marginal check does not validate sequence, time, intervention or transfer behavior.

| Synthetic world | Mean first-six score across seeds |
| --- | ---: |
| rasch | 0.5828 |
| nonlinear | 0.5535 |
| memorizer | 0.3340 |

## Limits

- The simulator is independent of candidate code but its response and learning mechanisms are hand-specified.
- Only the FORGET-SE training response rate informs synthetic parameters; no temporal, transfer, causal or joint-distribution fidelity is established.
- Background calibration learners follow random exposure; test learner events do not update the background calibration.
- Joint 1PL item calibration is potentially misspecified for nonlinear and memorizer worlds; IRT-matched world favors IRT assumptions.
- Handoff thresholds and candidate score weights are exploratory; selected on synthetic development prediction, not validated real learning.
- Matched opportunity count is not measured study time; proof and FSRS are not simulated.
- Learner bootstrap is conditional on three seeds and fixed world families and ignores generator uncertainty.
- FORGET-SE score and numeric ordering semantics are not independently verified.

The [machine-readable receipt](results.json) retains calibration snapshots, generated background events, fixed-log predictions, policy event traces and final simulated outcomes. The learner bootstrap intervals condition on the sampled generators and seeds; they are not real-world guarantees.
