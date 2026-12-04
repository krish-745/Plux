---
id: T113
type: task
owner: product-lead
status: open
stream: 1
approver: tech-pm
replaces: [T022]
assigned_by: product-lead
updated: 2026-12-02
---
# T113: Land the `/mvp` frontend on main

**Why:** `/mvp` lives on a local branch. It merged clean in the rehearsal (618 paths, no backend change) with 3 Vitest failures.

**Do:**
1. Fix the three failures: the exact-frame motion lock, and two persistence cases (one where `localStorage.getItem` is unavailable).
2. Fold `wbs/1.13-frontend-all` (onboarding round three) into it, or retire it.
3. Push `wbs/1.11-prd-v2-build`. Tech-pm checks the route contracts and one real plan edit with a reload.
4. Merge to main with the tech lead's yes (E18).

**Done when:**
- `/mvp` is on main and its Vitest suite is green.

**Frontend:** built by the product lead with Claude. Codex may research and inventory; it never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/1.11-prd-v2-build`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T022 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
