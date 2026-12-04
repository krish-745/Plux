---
id: T163
type: task
owner: product-lead
status: open
stream: 1
links: [D022]
assigned_by: product-lead
updated: 2026-12-02
---
# T163: Freeze the frontend when its gate is green

**Why:** Freeze by readiness (D022, agreed with the tech lead).

**Do:**
1. Gate: wires frozen (T160), every screen on routes (T162), Vitest green, a fresh-eyes pass, `/humanizer` on copy.

**Done when:**
- The gate is green and the freeze is recorded in `ops/status.md`.

**Frontend:** built by the product lead with Claude. Codex may research and inventory; it never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
