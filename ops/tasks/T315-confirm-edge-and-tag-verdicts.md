---
id: T315
type: task
owner: tech-pm
status: done
stream: 2
approver: tech-lead
assigned_by: tech-1
updated: 2026-12-06
links: [kg/gates/G_EDGE_REPORT.md, kg/gates/g_tag.csv, data/data_quality_report.pdf]
---
# T315: Confirm the prerequisite-link and skill-tag verdicts

**Why:** The 200 prerequisite-link and 20 skill-tag verdicts in the data quality report are a first pass by a model-assisted session. Until a person confirms them, the report calls them model-checked.

**What:** tech-pm reads each sampled item in `kg/gates/G_EDGE_REPORT.md` (200 links, 50 per programme) and `kg/gates/g_tag.csv` (20 tags). Keep the verdict, or change it and note why. Record who confirmed each file.

**Done when:** every row is confirmed or changed, the counts in both files are updated, and the data quality report drops "model-checked" for these two results after a rebuild.

**Note, 6 Dec:** tech-pm and the product lead each checked all 200 links and 20 tags; all agree (sensible / fit). G-EDGE is 50 of 50 per programme. The data quality report rebuild is still to run (tech-1).
