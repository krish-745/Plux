---
id: T153
type: task
owner: tech-lead
status: done
stream: 6
plan: [B-1.5]
replaces: [T062]
assigned_by: product-lead
updated: 2026-12-03
---
# T153: One reset covers everything

**Why:** PLAN B-1.5, F10. The organisers' answers (2 Dec, `docs/organiser-answers.md`) say a reset returns the system to its initial state and clears admin changes, user history and conversations, so judges can run independent cases. F10 keeps `p1_course_changes` across a reset on purpose, which conflicts.

**Do:**
1. Reset restores `engine`, `llm`, `p1_*`, `p2_*`, the Plux tables and the memory seed.
2. The judge-facing reset command clears admin edits too, `p1_course_changes` included. The tech lead records the change to F10 as a §6 row. If the admin lab keeps a replay of course changes, it's a separate lab action, not the reset.
3. This ticket owns the reset code, engine2's `p2_*` tables included; [T107](T107-port-engine2-onto-the-base-in-shadow-off-by-default.md) only supplies its flag-off and flag-on receipts.

**Done when:**
- A test resets after admin edits, a course change and a chat, then shows row counts and a plan hash equal to a fresh seed.

**Added 2 Dec (product lead, PRD `10b`):** the PRD now says the same (P7, R-005, R-384). The F10 §6 row is still the tech lead's.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T062 (kept for history, marked superseded).

## Status note (3 Dec)
- Reset returns everything to the seed (course changes, uploads, admin edit log, bank history, model log, caches) in one transaction. Merged 0af24366 on wbs/6.4-unified-backend. Left: nothing.
