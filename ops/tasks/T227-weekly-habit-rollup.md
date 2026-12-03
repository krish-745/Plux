---
id: T227
type: task
owner: tech-3
status: open
stream: 6
approver: tech-lead
links: [T155, G-5]
assigned_by: product-lead
updated: 2026-12-03
---
# T227: Weekly habit rollup (G-5)

**Why:** PLAN G-5 (`docs/backend/PLAN.md`, line 177) specifies habits from product events and an opt-in weekly pattern readout. The backend audit (3 Dec, §D) found the rollup missing, and no ticket for it. T155 covers continuity, follow-ups and the arc, not this. PRD v2 `03f` (lines 125-182) shows the habit lines students see.

**Do:** roll product events up into weekly habit facts (when the student studies, session length, what they skip), shown only after opt-in. Distress stays on its separate path. Let Plux read the rollup as context, never as proof.

**Check first:** a test on a seeded event log asserts the weekly rollup, the opt-in gate and that nothing reaches mastery.

**Done when:** the test passes on the base and the `03f` habit line renders from real rollup data.
