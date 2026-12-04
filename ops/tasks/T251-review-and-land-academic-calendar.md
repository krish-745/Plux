---
id: T251
type: task
owner: tech-lead
status: open
stream: 6
links: [T207, T248, T249, T250]
assigned_by: tech-1 (at user request)
updated: 2026-12-04
---
# T251: Review and land the academic calendar

**Why:** T207's backend and planner are on `wbs/1.22-t207-calendar` at `228d2aca`, pending the other calendar work and reviews.

**Do:** Review the branch and coordinate a merge window with the frontend work. Check T207's full done-when list, including calendar loading, cohort swaps, holiday opt-in, personal exam plans, stress and revision, admin edits, reset, and the simulation. Take account of tech-3's seed review and the product lead's decision on the proposed rules. The repo-wide anonymity check has pre-existing unrelated failures; verify the calendar changes separately and resolve the submission gate before claiming a full pass.

**Done when:** The required changes and reviews are integrated through the agreed merge window, the applicable T207 checks pass on the integration base, and the merge commit and results are recorded here. Leave any unresolved T207 acceptance item open with an owner.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
