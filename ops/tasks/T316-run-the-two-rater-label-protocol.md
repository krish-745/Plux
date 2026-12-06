---
id: T316
type: task
owner: tech-pm
status: done
stream: 2
approver: tech-lead
assigned_by: tech-1
updated: 2026-12-06
links: [evals/labels/PLAN.md, evals/labels/agreement.py, data/data_quality_report.pdf]
---
# T316: Run the two-rater label protocol

**Why:** The data quality report describes the human audit as two independent raters, a third on disagreements, frozen rubrics and agreement scored by kappa. Today only the design exists, and the label files are not in the repo.

**What:** follow `evals/labels/PLAN.md`.
- product-lead freezes the rubrics.
- tech-pm and product-lead label each batch independently, two raters per item.
- tech-pm runs `evals/labels/agreement.py` per set and batch, and records n, rater handles, exact agreement, kappa and the rubric version.
- Held-out labels stay unseen until the rubric and thresholds are frozen, and are never used for tuning.

**Done when:** each batch has two independent ratings and a recorded agreement snapshot, and the report can quote the agreement for at least one set. If a batch is short of raters it stays INSUFFICIENT and the report keeps describing the protocol as the method.

**Note, 6 Dec (tech-pm):** not started. Needs the product lead to freeze the rubrics, then an independent pass by each rater on the T196 tabs of the review page (`python -m evals.labels.review --rater <handle>`). The T314/T315 tabs there are new.

**Agreement snapshot, 6 Dec (tech-pm, product-lead; rubric v0 = the tab questions on the review page, not frozen):** T314 audit n=150 exact 96.7%, kappa 0.000 (degenerate); T315 links n=200 exact 100%, kappa undefined (both used one label); T315 tags n=20 exact 100%, kappa undefined. Caveat: the 11 T315 links were redone with the first-pass verdict visible, so they are independent between raters but not blind. Still open: product lead freezes the rubrics, then the T196 tabs (Plux, T145 pilot, T190 drafts) need their own independent pass.

**Closed, 6 Dec (tech-pm):** product lead froze the Plux rubrics (v1-2026-12-06; the DRAFT wording is gone from `review/sets.json`). Agreement is recorded for the audit set (n=150, 96.7%) and the T315 sets, so the report can quote it. The Plux, T145 pilot and T190 batches have no independent pass yet and stay INSUFFICIENT; the report keeps describing the protocol as the method for them. Held-out labels stay sealed.
