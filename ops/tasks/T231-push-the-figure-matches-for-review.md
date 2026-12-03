---
id: T231
type: task
owner: product-lead
status: open
stream: 2
links: [T208, T203]
assigned_by: tech-pm
updated: 2026-12-03
---
# T231: Push the 193 figure matches so they can be reviewed

**Why:** T208 item 8 asks tech-pm to review 193 question-to-figure matches. The verdicts are at `/tmp/funda-orch-pl/figures/verdicts_r5.jsonl` on the product lead's machine, and the crops are there too. No branch has them, so tech-pm can't see or review them.

**Do:**
1. Push the verdicts file and the 193 crop images to a branch, for example `wbs/2.30-label-review` or a new `wbs/` branch from the base.
2. Make sure each crop has no institute name or logo before it leaves your machine (`docs/anonymity.md`).
3. Note the branch and paths on T208.

**Done when:**
- The verdicts and crops are on a branch. The T208 review page then shows them as one tab with Accept or Reject per crop.
