# G-EDGE and G-TAG (PRD v2 03e §4)

| Gate | Sample | Bar | Sensible | Wrong | Unchecked | Status |
| --- | --- | --- | --- | --- | --- | --- |
| G-EDGE cse | 50 | 45 | 48 | 2 | 0 | pass |
| G-EDGE aids | 50 | 45 | 49 | 1 | 0 | pass |
| G-EDGE me | 50 | 45 | 48 | 2 | 0 | pass |
| G-EDGE econ | 50 | 45 | 48 | 2 | 0 | pass |
| G-TAG | 20 | 18 | 19 | 1 | 0 | pass |

G-EDGE verdicts are a first pass by tech-1's agent session and wait for tech-1 to confirm them (`kg/gates/G_EDGE_REPORT.md`), so edges stay `proposed`. G-TAG verdicts go in `kg/gates/g_tag.csv`; then run `python kg/gates/g_tag.py report`.
