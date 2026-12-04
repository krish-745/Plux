---
id: T231
type: task
owner: product-lead
status: done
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

**Pushed 3 Dec (product lead):** 170 of the 193 are on `wbs/2.31-figure-review` (`67349ea2`) at `evals/labels/figures_r5/`: `matches.jsonl` (question text, evidence, blank verdict fields) and `crops/<question_id>.jpg`. No PDF names or paths. A text check found no institute term in any crop's own text, but logos need eyes. 123 carry `institute_text_on_same_page` (check the crop edges). 23 stay held: 6 with an institute term, 11 without a source path, 6 without a crop file. See the README there.
