---
id: T247
type: task
owner: tech-pm
status: done
stream: 4
links: [T234, T123, T196]
assigned_by: tech-1
updated: 2026-12-04
---
# T247: Review the bank v56 prerequisite samples

**Why:** T234 removed the 21 prerequisite links rejected in the bank v55 review. A fresh human review is needed before T234 can close.

**Review:** With the product lead, jointly review `evals/t123/v56/g_edge_labels.csv` on branch `wbs/4.5-t234-eval-release`. It contains 50 direct prerequisite links each for Economics, Mechanical, CSE and AI & DS, sampled with seed 123.

For each row, decide whether `to_skill` is needed first to learn `from_skill`. Enter `y` for sensible or `n` for not sensible in `label`; add a note where useful. Use `label_b` only if recording a separate second assessment. Complete all 200 primary labels and return the sheet to tech-1 for scoring; do not change the sampled links or release SHA.

**Pass rule:** Economics and Mechanical must each have at least 45 sensible links out of 50. CSE and AI & DS are included for comparison. If either required programme fails, return the results to tech-1 for follow-up; do not close T234.

**Done when:** The joint labels are complete and the sheet is available to tech-1 for scoring against T234.

**Note 2026-12-04 (tech-pm), status → review:** All 200 primary labels done, jointly on the T196 review page: Economics 50 of 50 sensible, Mechanical 50 of 50, CSE 50 of 50, AI & DS 50 of 50, no notes. Both required programmes clear the 45 of 50 rule. Sheet: `ops/handoffs/2026-12-04-tech-pm-t247-v56-g-edge-labels.csv` (the 200 sampled links and release SHA unchanged, `label` filled, `label_b` empty). **tech-1:** score it against T234.

**Scored 2026-12-04 (tech-1):** All 200 row identities match the original sample, and all primary labels are `y`. Each programme scores 50/50; Economics and Mechanical pass T234's 45/50 bar.
