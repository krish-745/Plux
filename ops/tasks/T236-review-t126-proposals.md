---
id: T236
type: task
owner: tech-pm
status: todo
stream: 2
links: [T126, T123, T196]
assigned_by: tech-1
updated: 2026-12-04
---
# T236: Human review of T126 proposals

**Why:** T126 produced graph content that agents proposed and agents must not approve. A person reviews it before anything is marked `approved`.

**Do:**
1. Open `kg/review/t126/index.html` from branch `wbs/4.4-graphs-all-goals` (commit 98f047b2). It needs no install and no network. Enter your handle, review each card, then Export JSON and Export CSV.
2. Review 30 proposed node summaries, 30 proposed ME prerequisite edges, and 25 goal-skill weights. Weights are guesses: MS skills all 1.0, UPSC skills all 1.0, Quant `linear_systems` 0.4. Fix any you disagree with.
3. Hand the two exported files to tech-1. tech-1 applies them (approved items to `approved`, rejected edges removed, edited text and weights written) in one commit. Do not edit `kg/` yourself (D007).
4. The G-EDGE human sample (T123) is a separate gate with its own sheet. Do not mix it with this review.

**Done when:**
- All 85 items have a verdict, a handle and a reason for every rejection.
- The exported files are in `ops/handoffs/` and tech-1 has applied them.

**Source rows:** `kg/review/t126/source-30-30.csv` (summaries and edges). The sample was picked by tech-1's helpers and is not random; if you want a random sample, say so on the task.

**Base:** `origin/wbs/4.4-graphs-all-goals` (T126 branch, merge through the windows with the tech lead's yes, E18).
