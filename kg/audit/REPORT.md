# Audit report

Label each row correct, wrong, or unsure in `label`; enter the reviewer in `labeller` and notes in `note`. A second reviewer independently fills `label_b` and `labeller_b` for agreement. Leave labels blank when not reviewed. Save the CSV as UTF-8, then run `kb/.venv/Scripts/python.exe kg/audit/report.py`.

Sampling: seed 41; proportional allocation with a minimum of three per non-empty stratum, capped at its population. Course-skill items are paths via a topic, not direct seed edges. The CSV and strata metadata must remain together.

| Stratum | Population | Sample | Correct / assessed | Accuracy (Wilson 95%) | Unlabelled | Unsure |
|---|---:|---:|---:|---|---:|---:|
| course_skill / common / internal | 424 | 4 | 4 / 4 | 100.0% (51.0%, 100.0%) | 0 | 0 |
| course_skill / cs / external | 527 | 7 | 7 / 7 | 100.0% (64.6%, 100.0%) | 0 | 0 |
| course_skill / cs / internal | 1434 | 27 | 27 / 27 | 100.0% (87.5%, 100.0%) | 0 | 0 |
| course_skill / design / external | 83 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| course_skill / econ / internal | 1217 | 22 | 21 / 22 | 95.5% (78.2%, 99.2%) | 0 | 0 |
| course_skill / founder / external | 73 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| course_skill / me / internal | 1088 | 20 | 20 / 20 | 100.0% (83.9%, 100.0%) | 0 | 0 |
| goal_skill / cs / goal_ai_engineer / 0.4 | 258 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| goal_skill / cs / goal_ai_engineer / 0.7 | 47 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| goal_skill / cs / goal_ai_engineer / 1.0 | 11 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| goal_skill / cs / goal_gate_cs / 0.2 | 94 | 3 | 2 / 3 | 66.7% (20.8%, 93.9%) | 0 | 0 |
| goal_skill / cs / goal_gate_cs / 0.4 | 110 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| goal_skill / cs / goal_gate_cs / 0.7 | 107 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| goal_skill / cs / goal_gate_cs / 1.0 | 427 | 4 | 4 / 4 | 100.0% (51.0%, 100.0%) | 0 | 0 |
| goal_skill / cs / goal_quant / 0.2 | 33 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| goal_skill / cs / goal_quant / 0.4 | 61 | 3 | 1 / 3 | 33.3% (6.1%, 79.2%) | 0 | 0 |
| goal_skill / cs / goal_quant / 0.7 | 85 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| goal_skill / cs / goal_quant / 1.0 | 61 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| goal_skill / cs / goal_software_engineer / 0.2 | 4 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| goal_skill / cs / goal_software_engineer / 0.4 | 188 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| goal_skill / cs / goal_software_engineer / 0.7 | 55 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| goal_skill / cs / goal_software_engineer / 1.0 | 6 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| goal_skill / design / goal_designer / 0.4 | 9 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| goal_skill / design / goal_designer / 0.7 | 27 | 3 | 2 / 3 | 66.7% (20.8%, 93.9%) | 0 | 0 |
| goal_skill / design / goal_designer / 1.0 | 47 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| goal_skill / founder / goal_founder / 0.4 | 14 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| goal_skill / founder / goal_founder / 0.7 | 20 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |
| goal_skill / founder / goal_founder / 1.0 | 38 | 3 | 3 / 3 | 100.0% (43.8%, 100.0%) | 0 | 0 |

## Results

- DQ-07 population-weighted accuracy: 97.9%; approximate Wilson 95% interval 93.2%–99.4% (effective sample size 109.8). Assessed labels only; missing and unsure labels can bias this estimate. The interval uses a weight-based effective sample size and is approximate.
- Frozen skills verified: 0 / 0.
- 37 journey cards are listed for review from [PRD Appendix A](../../docs/product/journeys.md#appendix-a-journeys-and-cards). The selection of 35 cards is pending.
- DQ-06 in the measures document is a separate census of rule values against quoted clauses; this sheet does not establish its verification status.
- Reviewer Cohen’s kappa: 0.000 across 150 paired labels.
- DQ-08 requires a separate comparison between the model tagger and human review.
- Unlabelled: 0 primary and 0 second-review labels; unsure: 0 primary labels.
