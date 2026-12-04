---
type: handoff
from: tech-2
to: [tech-lead, tech-pm]
date: 2026-12-04
links: []
---

# FSRS versus fixed ladder: real-log replay

## Decision requested

Review whether to retain the checked-in prototype's FSRS-6 as the provisional review control. In this observational replay, calibrated FSRS-state predictions have slightly lower error than calibrated fixed-ladder-state predictions. **This does not establish that FSRS causes better retention or lower review burden**, so this handoff does not request a production promotion on that basis.

## Data and design

- Source: user-supplied ASSISTments archive `archive (1).zip`, SHA-256 `79430da163205d78a2041e2c77217b0fa2c73b246babd241815f657eba7698c9`. The raw archive is local in `~/Downloads` and is not included in the repository.
- Scanned **6,123,270** source rows; deterministic hash sampling selected approximately **1 in 20 learners**, containing **321,802** rows. Metadata filtering excluded 185,138 rows; 28 rows had invalid times/scores. Replay recorded 102,911 first-card initializations, excluded 29,604 overlapping events and 507 later same-day item events.
- A review observation means the same learner returned to the same problem on a later day. The target is **recorded score equal to 1 versus lower scores**, a composite outcome that can include help and scoring policy; it is not verified unaided first-answer recall.
- FSRS is the checked-in Prototype 2 FSRS-6 implementation with stock weights, target retention **0.9**, and assumed binary AGAIN/GOOD grades. The ladder is an **illustrative** `(1, 3, 7, 14, 30)`-day schedule, up one rung on success and down one on failure; it is not verified as the exact historical D017 implementation. A successful first card initialization advances from the first to the second rung in this comparator.
- Both methods replay the same observed events and update only after each response. Separate two-parameter logistic mappings convert each method's pre-answer state to a score probability. Each mapping was fitted on the same **723** repeat events from **63** development learners. Evaluation uses **631** repeat events from **69** disjoint test learners. The 95% interval resamples entire test learners 2,000 times with paired predictions.

## Held-out results

| Metric | FSRS | Fixed ladder |
| --- | ---: | ---: |
| Brier score; lower is better | 0.1974905518 | 0.2004903698 |
| Log loss; lower is better | 0.5866471406 | 0.5915434284 |
| Observed events classified as due | 608 / 631 (96.35%) | 612 / 631 (96.99%) |
| Mean previously suggested interval for observed events | 2.6387 days | 2.4453 days |

FSRS minus ladder Brier is **-0.0029998179**; paired learner-bootstrap 95% interval **[-0.0059033214, -0.0001948073]**. Due/not-due status differs for **12 / 631 events (1.90%)**. These intervals are conditional on the fitted mappings and the observed learner sample; they do not include model-selection, calibration or shared-item uncertainty. Average suggested interval among observed returns is not the number of reviews a learner would receive under either schedule.

## Limits and next check

Observed return times were not randomized by these schedulers, and neither unobserved counterfactual response is available. The source's timezone/daylight-saving handling and timing semantics are unverified. Repeated items are only a proxy for skill review; stock FSRS weights and binary grading are assumptions. The sample and available repeats may not represent Funda learners. Verify the actual D017 intervals and production state before treating this ladder or the checked-in FSRS as a deployed control.

For a decision on learning rather than forecasting, compare the two actual schedules under matched budgets and common independent delayed assessments, ideally by randomized assignment with consenting students. Record review workload, backlog, elapsed time and delayed performance as well as prediction error.

## Reproduce and inspect

- Results and assumptions: `experiments/knowledge_tracing_study/review_real/RESULTS.md`.
- Machine-readable receipt: `experiments/knowledge_tracing_study/review_real/results.json`.
- Implementation and instructions: `experiments/knowledge_tracing_study/review_real/README.md` and `benchmark.py`.
- Re-running the benchmark with the supplied archive and `--modulus 20` produced byte-identical JSON. The knowledge-tracing experiment suite passed **211 tests and 58 subtests**; Ruff passed for that folder. The separate repository health test timed out in the earlier broader run.

The handoff, replay and its supporting code are on the `wbs/5.1-research` branch. The source archive is not in the repository and must be made available separately through the team's normal sharing workflow to reproduce the replay on another machine.
