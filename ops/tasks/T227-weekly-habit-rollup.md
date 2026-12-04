---
id: T227
type: task
owner: tech-3
status: doing
stream: 6
approver: tech-lead
links: [T155, G-5]
assigned_by: product-lead
updated: 2026-12-04
---
# T227: Weekly habit rollup (G-5)

**Why:** PLAN G-5 (`docs/backend/PLAN.md`, line 177) specifies habits from product events and an opt-in weekly pattern readout. The backend audit (3 Dec, §D) found the rollup missing, and no ticket for it. T155 covers continuity, follow-ups and the arc, not this. PRD v2 `03f` (lines 125-182) shows the habit lines students see.

**Do:** roll product events up into weekly habit facts (when the student studies, session length, what they skip), shown only after opt-in. Distress stays on its separate path. Let Plux read the rollup as context, never as proof.

**Check first:** a test on a seeded event log asserts the weekly rollup, the opt-in gate and that nothing reaches mastery.

**Done when:** the test passes on the base and the `03f` habit line renders from real rollup data.

**4 Dec (tech-3):** built on `wbs/6.29-habit-rollup` (d82fbc8e). 6/6 habit tests and 263 context/Plux tests pass. Calls: a skip is a planned session never started or under 25% done; opt-in is `p1_instructions.habits_on`; the line is a Today card for now (T232 moves it). The `context.py` habits block touches shared code, so the tech lead should check it.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
