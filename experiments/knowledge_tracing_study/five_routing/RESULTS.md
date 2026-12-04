# Five practice-routing arms

A research comparison, not a production selection. IRT is a prototype-style Laplace belief and target-probability picker, not a reproduction of every decision in the full deployed engine. The recently implemented pooled PFA is used; LKT is the existing recency-count model.

## Shared real-data question sequence

FORGET-SE: 1488 responses from 33 test learners. All arms predict the same observed question before the answer; this evaluates forecasts, not what would have happened had another question been selected. Source order and response semantics are unverified.

| Arm | Brier ↓ | Log loss ↓ | IRT-selected events | Paired Brier difference vs IRT: 95% interval |
| --- | ---: | ---: | ---: | ---: |
| IRT | 0.2005 | 0.5851 | — | +0.0000 to +0.0000 |
| PFA | 0.1984 | 0.5790 | — | -0.0056 to +0.0033 |
| LKT | 0.1985 | 0.5789 | — | -0.0061 to +0.0036 |
| PFA → IRT | 0.1989 | 0.5798 | 534 | -0.0039 to +0.0011 |
| LKT → IRT | 0.1985 | 0.5786 | 534 | -0.0046 to +0.0011 |

Development-selected real-data handoff rules: PFA [4, 0.65]; LKT [4, 0.65]. A rule requires the given number of prior provisionally eligible, item-seen observations and a maximum IRT variance. Item-seen status is only a calibration proxy; the thresholds are exploratory.

## Closed-loop synthetic comparison

Every arm starts from the same learner state and bank, selects the question closest to an illustrative 0.70 predicted success target, and gets 24 practice actions. Each has 1,440 paired learner-scenarios across four learner families, two memory models, two gain mechanisms, three seeds and 30 learners. Fresh assessments are separate six-question probes. The table weights all scenarios equally.

In this first run, simulation development selected **never switch** for both handoff arms. Therefore their outcomes are exactly those of their respective starter arms; this is a finding of the selection procedure, not a test of what switching would achieve.

| Arm | Fresh accuracy ↑ | Expected fresh accuracy ↑ | Online Brier ↓ | Learners switched | Paired fresh difference vs IRT: 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| IRT | 0.4793 | 0.4614 | 0.2567 | 0.0% | +0.0000 to +0.0000 |
| PFA | 0.4796 | 0.4655 | 0.2380 | 0.0% | -0.0038 to +0.0045 |
| LKT | 0.4796 | 0.4655 | 0.2383 | 0.0% | -0.0038 to +0.0045 |
| PFA → IRT | 0.4796 | 0.4655 | 0.2380 | 0.0% | -0.0038 to +0.0045 |
| LKT → IRT | 0.4796 | 0.4655 | 0.2383 | 0.0% | -0.0038 to +0.0045 |

## Sensitivity: handoff rule transferred from real development data

This separately reruns the same worlds with the real-development rule transferred to both handoff arms. It is a sensitivity experiment, not a claim that the rule is calibrated to these worlds.

| Arm | Fresh accuracy ↑ | Expected fresh accuracy ↑ | Online Brier ↓ | Learners switched | Paired fresh difference vs IRT: 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| IRT | 0.4793 | 0.4614 | 0.2567 | 0.0% | +0.0000 to +0.0000 |
| PFA | 0.4796 | 0.4655 | 0.2380 | 0.0% | -0.0038 to +0.0045 |
| LKT | 0.4796 | 0.4655 | 0.2383 | 0.0% | -0.0038 to +0.0045 |
| PFA → IRT | 0.4819 | 0.4652 | 0.2612 | 100.0% | -0.0020 to +0.0071 |
| LKT → IRT | 0.4819 | 0.4652 | 0.2613 | 100.0% | -0.0020 to +0.0071 |

## Interpretation and remaining work

- PFA and LKT predict observed answers slightly better in this split, but paired intervals are needed to judge the difference; a predictive win does not establish better learning.
- Synthetic learners and gains are unvalidated. In fixed-gain worlds question difficulty cannot change learning; difficulty-sensitive worlds use an assumed gain mechanism.
- The practice-only simulation contains no mastery or FSRS actions; they are excluded equally, not reproduced as a held-fixed full loop. Costs are matched action counts rather than measured minutes.
- Intervals resample learner-scenarios conditional on these worlds and seeds; they do not quantify uncertainty about the generators, shared seeds, item calibration or development selection.
- Per-world outcomes, configurations, event choices and denominators are in the JSON receipts. Thresholds, predictive selection, and example item-calibration proxies need independent validation.
