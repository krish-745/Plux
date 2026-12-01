# Audit report

Label each row correct, wrong, or unsure in `label`; enter the reviewer in `labeller` and notes in `note`. A second reviewer independently fills `label_b` and `labeller_b` for agreement. Leave labels blank when not reviewed. Save the CSV as UTF-8, then run `kb/.venv/Scripts/python.exe kg/audit/report.py`.

Sampling: seed 41; proportional allocation with a minimum of three per non-empty stratum, capped at its population. Course-skill items are paths via a topic, not direct seed edges. The CSV and strata metadata must remain together.

| Stratum | Population | Sample | Correct / assessed | Accuracy (Wilson 95%) | Unlabelled | Unsure |
|---|---:|---:|---:|---|---:|---:|
| course_skill / common / internal | 424 | 4 | 0 / 0 | not available | 4 | 0 |
| course_skill / cs / external | 527 | 6 | 0 / 0 | not available | 6 | 0 |
| course_skill / cs / internal | 1434 | 21 | 0 / 0 | not available | 21 | 0 |
| course_skill / design / external | 83 | 3 | 0 / 0 | not available | 3 | 0 |
| course_skill / econ / internal | 1217 | 18 | 0 / 0 | not available | 18 | 0 |
| course_skill / founder / external | 73 | 3 | 0 / 0 | not available | 3 | 0 |
| course_skill / me / internal | 1088 | 16 | 0 / 0 | not available | 16 | 0 |
| goal_skill / cs / goal_ai_engineer / 0.2 | 527 | 6 | 0 / 0 | not available | 6 | 0 |
| goal_skill / cs / goal_ai_engineer / 0.4 | 621 | 7 | 0 / 0 | not available | 7 | 0 |
| goal_skill / cs / goal_ai_engineer / 0.7 | 202 | 3 | 0 / 0 | not available | 3 | 0 |
| goal_skill / cs / goal_ai_engineer / 1.0 | 50 | 3 | 0 / 0 | not available | 3 | 0 |
| goal_skill / cs / goal_gate_cs / 0.2 | 94 | 3 | 0 / 0 | not available | 3 | 0 |
| goal_skill / cs / goal_gate_cs / 0.4 | 110 | 3 | 0 / 0 | not available | 3 | 0 |
| goal_skill / cs / goal_gate_cs / 0.7 | 107 | 3 | 0 / 0 | not available | 3 | 0 |
| goal_skill / cs / goal_gate_cs / 1.0 | 427 | 4 | 0 / 0 | not available | 4 | 0 |
| goal_skill / cs / goal_quant / 0.2 | 33 | 3 | 0 / 0 | not available | 3 | 0 |
| goal_skill / cs / goal_quant / 0.4 | 61 | 3 | 0 / 0 | not available | 3 | 0 |
| goal_skill / cs / goal_quant / 0.7 | 85 | 3 | 0 / 0 | not available | 3 | 0 |
| goal_skill / cs / goal_quant / 1.0 | 61 | 3 | 0 / 0 | not available | 3 | 0 |
| goal_skill / cs / goal_software_engineer / 0.2 | 552 | 6 | 0 / 0 | not available | 6 | 0 |
| goal_skill / cs / goal_software_engineer / 0.4 | 500 | 5 | 0 / 0 | not available | 5 | 0 |
| goal_skill / cs / goal_software_engineer / 0.7 | 233 | 3 | 0 / 0 | not available | 3 | 0 |
| goal_skill / cs / goal_software_engineer / 1.0 | 43 | 3 | 0 / 0 | not available | 3 | 0 |
| goal_skill / design / goal_designer / 0.4 | 9 | 3 | 0 / 0 | not available | 3 | 0 |
| goal_skill / design / goal_designer / 0.7 | 27 | 3 | 0 / 0 | not available | 3 | 0 |
| goal_skill / design / goal_designer / 1.0 | 47 | 3 | 0 / 0 | not available | 3 | 0 |
| goal_skill / founder / goal_founder / 0.4 | 14 | 3 | 0 / 0 | not available | 3 | 0 |
| goal_skill / founder / goal_founder / 0.7 | 20 | 3 | 0 / 0 | not available | 3 | 0 |
| goal_skill / founder / goal_founder / 1.0 | 38 | 3 | 0 / 0 | not available | 3 | 0 |

## Results

- DQ-07 weighted accuracy and interval: unavailable until every stratum has at least one assessed label.
- Frozen skills verified: 0 / 0; the frozen cards (`evals/students/cards.yaml`) have no graph ids, so no frozen_skill rows are sampled.
- DQ-06 in the measures document is a separate census of rule values against quoted clauses; this sheet does not establish its verification status.
- DQ-08 Cohen’s kappa: unavailable across 0 paired labels (no pairs or no variation).
- Unlabelled: 150 primary and 150 second-review labels; unsure: 0 primary labels.

## Verification

Test: `kb/.venv/Scripts/python.exe -m pytest -q kg/audit bank/test_common.py -p no:cacheprovider --basetemp=kg/audit/.test-tmp` ? 8 passed in 0.88s. Commit: `kg: add stratified audit sampler (tech-1)`.
