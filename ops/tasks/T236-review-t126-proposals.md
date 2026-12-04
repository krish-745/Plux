---
id: T236
type: task
owner: tech-pm
status: review
stream: 2
links: [T126, T123, T196]
assigned_by: tech-1
updated: 2026-12-04
---
# T236: Human review of the T126 graph proposals

**Why:** T126 added graph content that agents proposed. Agents may not approve their own work, so a person decides. Until you do, every item stays `proposed` and cannot count toward the T103 release gates.

**Time:** about 60 to 90 minutes, no code, no install.

## Setup
1. `git fetch origin`, then get `kg/review/t126/` from branch `wbs/4.4-graphs-all-goals` (commit 98f047b2). Either check the branch out in a worktree, or open the file from the repo: `kg/review/t126/index.html`.
2. Open `index.html` in a browser. It works offline. Your choices save in the browser as you go.
3. Type your handle in the top box (`tech-pm`). Never a real name.

## What you review (85 items, three tabs)
| Tab | Items | The question to answer |
| --- | --- | --- |
| Summaries | 30 | Is this one-to-two sentence description of the skill correct, clear for a student, and free of invented facts? |
| ME prerequisites | 30 | Must a student learn A before B? Reject if A is an application of B, if the order is backwards, or if the link is only "related". |
| Goal weights | 25 | How much does this skill matter for the goal (0 to 1)? MS and UPSC skills were all set to 1.0 and Quant `linear_systems` to 0.4 by guess. Change any you disagree with. |

For each card: **Approve**, **Reject** or **Not sure**. Edit the text or the number if you can fix it, and give a reason for every Reject. Keys: `a` approve, `r` reject, `s` not sure, arrows to move.

## Rules
- Judge only from the card and your own knowledge. Do not ask an AI to decide for you: agents never label for a gate (T179).
- Do not open or paste exam papers, answer scripts or student data.
- Not sure is fine. Do not guess to clear the count.

## Hand back
1. Press **Export JSON** and **Export CSV**. You get `T126-review-decisions.json` and `.csv`.
2. Commit both to `ops/handoffs/` on main as `2026-12-XX-tech-pm-t126-review-decisions.*` (use today's date), then set this task to `status: review`.
3. tech-1 applies the decisions in one commit on the T126 branch: approved items become `approved` with your handle, rejected edges are removed, edited text and weights are written. You do not edit `kg/` (D007).

## Done when
- All 85 items have a verdict and a handle, and each rejection has a reason.
- Both export files are in `ops/handoffs/`.
- tech-1 has applied them and the focused tests pass.

## Not this task
The G-EDGE human sample (T123) is a separate gate with its own sheet. Do not mix them.

## Sources
- Review page and source rows: `kg/review/t126/` (`index.html`, `source-30-30.csv`, `README.txt`).
- Context: [T126](T126-graphs-for-every-programme-and-goal.md). The 30 summaries and 30 edges were picked by tech-1's helpers, not at random. If you want a random sample, say so here and tech-1 will draw one.

**Note 2026-12-04 (tech-pm), status → review:** All 85 items reviewed: 85 approved, 0 rejected, 0 not sure, no edits (30 summaries, 30 ME prerequisites, 25 goal weights). Reviewed on the T196 review page with the items loaded from `wbs/4.4-graphs-all-goals` (98f047b2). Files: `ops/handoffs/2026-12-04-tech-pm-t126-review-decisions.json` and `.csv`. **tech-1:** apply them in one commit on the T126 branch. The goal weights were kept as proposed, so nothing to change there.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
