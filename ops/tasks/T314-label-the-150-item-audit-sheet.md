---
id: T314
type: task
owner: tech-pm
status: open
stream: 2
approver: tech-lead
assigned_by: tech-1
updated: 2026-12-06
links: [T303, kg/audit/sheet.csv, kg/audit/REPORT.md, data/data_quality_report.pdf]
---
# T314: Label the 150-item human audit sheet

**Why:** The data quality report lists the stratified human audit as not yet measured: 150 items are drawn and 0 have a verdict. Two independent labels per item give the report a human accuracy number with an agreement score.

**What:** Two people label `kg/audit/sheet.csv` independently, without seeing each other's labels.
- tech-pm fills `label` (correct, wrong or unsure) and `labeller`.
- product-lead fills `label_b` and `labeller_b`.
- Save as UTF-8, then run `kb/.venv/Scripts/python.exe kg/audit/report.py`.
- Do not change the sampling, the strata or the item order.

**Done when:** all 150 rows have both labels, `kg/audit/REPORT.md` shows the per-stratum results and the agreement, and `python kg/dq_report/build.py --publish` runs with the audit verdict count at 150.

**Note, 6 Dec (tech-pm):** both raters labelled all 187 sheet rows on the review page; raw agreement 96.8%, `kg/audit/report.py` run. Still open: the sheet has 187 rows, not 150, and `kg/dq_report/build.py` is not on main, so the publish step cannot run. Product lead marked every row correct (kappa 0.000), so a second look at the 6 items tech-pm marked wrong is advised.
