---
id: T232
type: task
owner: tech-3
status: open
stream: 6
approver: tech-lead
links: [T227, LOOP-10, KNW-25]
assigned_by: tech-3
updated: 2026-12-04
---
# T232: Move the habit line into the weekly reckoning

**Why:** T227 shows the KNW-25 habit line as a card on the Today page, because no weekly reckoning screen (LOOP-10) exists on the base yet. PRD v2 `03f` §4.2 says the pattern is offered at the weekly reckoning, never elsewhere.

**Do:** once the reckoning screen exists, show `GET /api/students/{sid}/habits` there and remove `HabitLine` from `prototype/web/app/s/[sid]/page.tsx`. Also move "Not now" from localStorage to `p1_shown` (once per sim-week).

**Done when:** the line renders only on the reckoning screen, and a test shows it at most once per week.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
