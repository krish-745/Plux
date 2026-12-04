---
id: T248
type: task
owner: product-lead
status: open
stream: 1
links: [T207, T249, T250, T251]
assigned_by: tech-1 (at user request)
updated: 2026-12-04
---
# T248: Finish the calendar screens

**Why:** T207's calendar backend is on `wbs/1.22-t207-calendar` at `228d2aca`. Students need to see the day, and admins need a way to edit calendar entries.

**Do:** Own the UI, UX and frontend implementation for the calendar. Coordinate the frontend owner to display the labels supplied and reviewed by tech-pm (T250) in the week and Today views. Provide an admin screen to view and edit calendar entries using the calendar routes. Make tentative dates clear and show the result of a change on the next request. Coordinate integration with the tech lead's merge window.

**Done when:** The week and Today display the labels reviewed in T250; an admin can view and edit a calendar entry; a change is reflected on the next request and reset restores the seed. Record the UI, UX and frontend checks and branch or commit in this task.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
