---
id: T251
type: task
owner: tech-lead
status: done
stream: 6
links: [T207, T248, T249, T250]
assigned_by: tech-1 (at user request)
updated: 2026-12-05
---
# T251: Review and land the academic calendar

**Why:** T207's backend and planner are on `wbs/1.22-t207-calendar` at `228d2aca`, pending the other calendar work and reviews.

**Do:** Review the branch and coordinate a merge window with the frontend work. Check T207's full done-when list, including calendar loading, cohort swaps, holiday opt-in, personal exam plans, stress and revision, admin edits, reset, and the simulation. Take account of tech-3's seed review and the product lead's decision on the proposed rules. The repo-wide anonymity check has pre-existing unrelated failures; verify the calendar changes separately and resolve the submission gate before claiming a full pass.

**Done when:** The required changes and reviews are integrated through the agreed merge window, the applicable T207 checks pass on the integration base, and the merge commit and results are recorded here. Leave any unresolved T207 acceptance item open with an owner.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note 2026-12-05 (tech-1, at user request):** Marked done. The calendar branch was merged into `wbs/6.4-unified-backend` in `07968aa5`. Follow-up `1aad4645` corrects the last class day to 20 November, keeps classes on tentative holidays until confirmed, and migrates the unchanged original date in existing calendars. The focused `tests/test_calendar_days.py` run passed 18 tests. Frontend labels and the admin screen remain open under T248; this does not mark T207 itself done. The repo-wide anonymity gate still has previously reported unrelated failures, and the full T207 integration checklist has not been re-run on the current base.
