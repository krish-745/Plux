# PRD v2 data quality gate

Release status: **INCOMPLETE**

| Check | Status | What the check establishes or needs | Owner |
| --- | --- | --- | --- |
| DQ-01 | BLOCKED | Formal course/rule/minor schema and typed policy input required. | tech-pm / tech-3 |
| DQ-02 | PARTIAL | Packaged key, slot and edge checks ran. Sourced academic prerequisites required. | tech-1 / tech-3 |
| DQ-03 | PARTIAL | Skill prerequisite graphs checked for cycles. Academic prerequisite rows required. | tech-1 / tech-3 |
| DQ-04 | BLOCKED | Reconciled curriculum PDF, course-page and graph evidence required. | tech-3 |
| DQ-05 | BLOCKED | Verified academic prerequisites and term offerings required. | tech-3 |
| DQ-06 | BLOCKED | Human rule census against quoted clauses required. | product lead |
| DQ-07 | BLOCKED | Human stratified accuracy, frozen-skill validation and Wilson interval required. | product lead / tech-pm |
| DQ-08 | BLOCKED | Human and tagger labels with agreement, abstentions and confusion matrix required. | product lead / tech-pm |
| DQ-09 | PARTIAL | G3 receipts and packaged G4 keys checked. The blind-solver release bar still needs a complete receipt. | tech-1 |
| DQ-10 | FAIL | Core catalogue field coverage measured against the 95% bar. Types reported separately. | tech-1 / tech-3 |
| DQ-11 | PASS | Two-item coverage measured on goal and shared graphs, with denominators validated against the bank manifest. | tech-1 |
| DQ-12 | BLOCKED | Typed policy rows or documented not-published statuses required for all four rule kinds. | tech-3 |
| DQ-13 | FAIL | Document effective dates checked. Current-term cross-source evidence required. | tech-3 |
| DQ-14 | FAIL | Document joins, note page locators and question numbers checked. Source snapshots and sources.csv required. | tech-3 |
| DQ-15 | PARTIAL | Figure flags and exact prompt matches audited. Question vectors are needed for the release duplicate rate at the PRD threshold. | tech-1 |
| DQ-16 | BLOCKED | Full profile release receipt required for runtime plannability, PS cases, privacy and survey marginals. | tech-pm / product lead |

## DQ-11 practice coverage

| Goal | ≥2 items | ≥3 items | Units | Priority units with ≥3 items |
| --- | ---: | ---: | ---: | ---: |
| goal_ai_engineer | 316 | 316 | 316 | 58 / 58 |
| goal_designer | 79 | 79 | 83 | 70 / 74 |
| goal_founder | 69 | 69 | 72 | 55 / 58 |
| goal_gate_cs | 737 | 737 | 738 | 534 / 534 |
| goal_quant | 240 | 240 | 240 | 146 / 146 |
| goal_software_engineer | 253 | 253 | 253 | 61 / 61 |

## PYQ review queues

- Key is the only structural failure — 304
- Missing figure or other required context — 670
- Objective item with an unverified stored key — 39

## Human audit

- 150 sampled items, including 0 ratified journey cards.
- 37 journey card candidates.
- 0 primary labels and 0 paired reviewer labels.

See `data_quality.json` for exact IDs, the per-course inventory, source verification and bank SHA.
